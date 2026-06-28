# src/graph.py

from typing import TypedDict, Annotated, List
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage, SystemMessage, ToolMessage
from langchain_groq import ChatGroq
from langchain_core.messages import SystemMessage
from langgraph.graph import StateGraph, END
from langchain_core.messages import ToolMessage
from dotenv import load_dotenv
from datetime import datetime
from src.tools import web_search, execute_python
from src.memory import save_memory, retrieve_relevant_memories, generate_episode_summary
import operator
import os

class AgentState(TypedDict):
    """
    The shared state that flows through every node in our graph.
    Every field here is accessible to every node.
    """
    # The full conversation history
    # operator.add means: when updating, APPEND to existing list (don't replace)
    messages: Annotated[List[BaseMessage], operator.add]

    # The original user task
    task: str

    # Current plan the agent is following
    plan: str

    # Results collected from tool calls
    tool_results: List[str]

    # How many steps the agent has taken (loop guard)
    step_count: int

    # Final answer when agent is done
    final_answer: str

    last_tool_error: str # holds the most recent tool error, empty string if none
    search_history: Annotated[List[str], operator.add]   # every query ever searched

load_dotenv()


def get_llm(model_size="small"):
    """
    model_size: "small" (openai/gpt-oss-20b) or "large" (openai/gpt-oss-120b)
    Parameterized because Phase 6 will compare both sizes formally.
    """
    model_name = "openai/gpt-oss-20b" if model_size == "small" else "openai/gpt-oss-120b"

    llm = ChatGroq(
        model=model_name,
        temperature=0,
        api_key=os.getenv("GROQ_API_KEY"),
        max_tokens=1024
    )
    return llm.bind_tools([web_search, execute_python])

def get_llm_no_tools(model_size="small"):
    """Plain LLM with no tools bound — used when we explicitly want text-only output."""
    model_name = "openai/gpt-oss-20b" if model_size == "small" else "openai/gpt-oss-120b"
    return ChatGroq(
        model=model_name,
        temperature=0,
        api_key=os.getenv("GROQ_API_KEY"),
        max_tokens=1024
    )

def planner_node(state: AgentState) -> dict:
    llm = get_llm(model_size="large")

    current_date_str = datetime.now().strftime("%Y-%m-%d")

    system_prompt = SystemMessage(content=f"""
    You are a research assistant with access to tools:
    - web_search: for current information, facts, or data you don't know
    - execute_python: for calculations or data processing

    Today's actual date is {current_date_str}. Use this, not any date from your training data.

    Rules:
    - If web_search doesn't return the specific information needed, DO NOT repeat the exact same query. Either rephrase it more specifically or state clearly that the information isn't available.
    - For execute_python, NEVER fabricate API endpoints or URLs you are not certain exist. If you don't know a real API for the data, say so instead of guessing.
    - If after 2 search attempts you cannot find the specific information, clearly tell the user what you could and could not find. Do not silently substitute an easier question.
    - When execute_python returns a number, you MUST state that exact number in your final answer. Do not convert it to a different unit or approximation unless you show the conversion math explicitly.
    - Keep execute_python code SHORT and SIMPLE — a few lines maximum, no comments (lines starting with #), no complex multi-line scraping scripts with many imports. Comments and complex formatting have caused tool-call parsing failures.
    """)

    # NEW — if the previous tool call failed, inject an explicit correction instruction
    # This goes in as an additional system-level message so the LLM cannot miss it
    correction_messages = []
    if state.get("last_tool_error"):
        correction_messages.append(SystemMessage(content=f"""
        IMPORTANT: Your previous tool call FAILED with this exact error:
        {state['last_tool_error']}

        You MUST NOT repeat the exact same code or query that caused this error.
        Identify what specifically caused the failure and fix THAT specific problem.
        If you cannot fix it after this attempt, stop trying this approach and explain
        what went wrong instead of retrying again.
        """))

    # Only retrieve on the FIRST step (step_count == 0) — don't re-query memory on every loop
    past_memories = []
    if state["step_count"] == 0:
        past_memories = retrieve_relevant_memories(state["task"], n_results=2)

    memory_messages = []
    if past_memories:
        memory_context = "\n".join([f"- {m}" for m in past_memories])
        memory_messages.append(SystemMessage(content=f"""
        You have already completed similar tasks before. Here is what you found:
        {memory_context}

        IMPORTANT: If the above memories directly answer the current task, use them immediately
        and do NOT call web_search again. Only search if the memories are insufficient or outdated.
        """))

    messages = [system_prompt] + correction_messages + memory_messages + [HumanMessage(content=state["task"])] + state["messages"]

    try:
        response = llm.invoke(messages)

    except Exception as e:
        error_str = str(e)
        print(f"[PLANNER ERROR] LLM call failed: {error_str[:200]}")

        if "tool_use_failed" in error_str or "Failed to parse tool call" in error_str:
            print("[PLANNER] Detected tool-call JSON error. Retrying with stricter instructions.")
            retry_system = SystemMessage(content="""
            Your previous tool call failed JSON serialization.
            You MUST call execute_python with code that fits on ONE SINGLE LINE only.
            No newlines, no comments, no imports if possible.
            Example of valid one-liner: print(2026 - 1991)
            Write the simplest possible one-line version of the calculation needed.
            """)
            try:
                response = llm.invoke([retry_system, HumanMessage(content=state["task"])] + state["messages"])
            except Exception as e2:
                print(f"[PLANNER] Retry also failed: {str(e2)[:200]}")
                response = AIMessage(content=(
                    f"I encountered a repeated technical error and cannot complete this task. "
                    f"Error: {str(e2)[:200]}"
                ))
        else:
            response = AIMessage(content=(
                f"I encountered a technical error while reasoning about this task "
                f"and cannot continue. Error: {error_str[:200]}"
            ))

    print(f"\n[PLANNER] Step {state['step_count'] + 1}")
    if hasattr(response, "tool_calls") and response.tool_calls:
        print(f"[PLANNER] Decided to call tool(s): {[tc['name'] for tc in response.tool_calls]}")
    else:
        print(f"[PLANNER] Ready to answer directly.")

    return {
        "messages": [response],
        "step_count": state["step_count"] + 1,
        "last_tool_error": ""   # clear the flag — it's been surfaced to the LLM this turn
    }

# def responder_node(state: AgentState) -> dict:
#     """
#     Node 2: Takes the plan and produces the final answer.
#     Later we'll add tool calls between planner and responder.
#     """
#     llm = get_llm()

#     system_prompt = SystemMessage(content="""
#     You are a research assistant.
#     You have been given a task and a plan.
#     Provide a thorough answer based on the plan.
#     Be factual and structured in your response.
#     """)

#     human_message = HumanMessage(content=f"""
#     Task: {state['task']}
    
#     Plan created:
#     {state['plan']}
    
#     Now execute this plan and provide the final answer.
#     """)

#     response = llm.invoke([system_prompt, human_message])

#     print(f"\n[RESPONDER] Final answer:\n{response.content}")

#     return {
#         "final_answer": response.content,
#         "messages": [human_message, response],
#         "step_count": state["step_count"] + 1
#     }

def tool_node(state: AgentState) -> dict:
    """
    Executes tool calls. Blocks exact-repeat web searches structurally
    (code-enforced, not just prompted) and detects tool execution errors.
    """
    last_message = state["messages"][-1]
    tool_results = []
    detected_error = ""
    new_searches = []

    available_tools = {
        "web_search": web_search,
        "execute_python": execute_python
    }

    error_markers = ["Code failed with error", "Execution failed:", "timed out", "Unknown tool:"]

    for tool_call in last_message.tool_calls:
        tool_name = tool_call["name"]
        tool_args = tool_call["args"].copy()  # don't mutate the original
        tool_id = tool_call["id"]

        # Sanitize execute_python code BEFORE execution
        # Strips comment lines and inline comments to prevent JSON parsing issues
        if tool_name == "execute_python" and "code" in tool_args:
            raw_code = tool_args["code"]
            clean_lines = []
            for line in raw_code.split("\n"):
                stripped = line.strip()
                if stripped.startswith("#"):
                    continue
                if " #" in line and '"' not in line and "'" not in line:
                    line = line[:line.index(" #")]
                clean_lines.append(line)
            tool_args["code"] = "\n".join(clean_lines).strip()
            if tool_args["code"] != raw_code:
                print(f"[TOOL SANITIZED] Stripped comments from execute_python code")

        # Structural block on exact-repeat searches
        if tool_name == "web_search":
            query = tool_args.get("query", "").strip().lower()
            if query in [q.lower() for q in state.get("search_history", [])]:
                result = (
                    f"BLOCKED: This exact query was already searched. "
                    f"Rephrase significantly or conclude the information is unavailable."
                )
                print(f"[TOOL BLOCKED] Repeat query rejected: {query}")
            else:
                result = available_tools[tool_name].invoke(tool_args)
                new_searches.append(tool_args.get("query", ""))
        elif tool_name in available_tools:
            result = available_tools[tool_name].invoke(tool_args)
        else:
            result = f"Unknown tool: {tool_name}"

        result_str = str(result)
        print(f"[TOOL RESULT: {tool_name}] {result_str[:200]}")

        if any(marker in result_str for marker in error_markers):
            detected_error = f"{tool_name} failed: {result_str[:300]}"
            print(f"[TOOL ERROR DETECTED] {detected_error}")

        tool_results.append(
            ToolMessage(content=result_str, tool_call_id=tool_id)
        )

    return {
        "messages": tool_results,
        "step_count": state["step_count"] + 1,
        "last_tool_error": detected_error,
        "search_history": new_searches
    }

def should_continue(state: AgentState) -> str:
    """
    Decision function: checks the last message to see if a tool was requested.
    Returns the name of the next node to run.
    """
    last_message = state["messages"][-1]

    # Loop guard — hard stop after 8 steps no matter what
    if state["step_count"] >= 8:
        print("[ROUTER] Max steps reached. Forcing summary.")
        return "force_summary"

    if hasattr(last_message, "tool_calls") and last_message.tool_calls:
        return "tools"
    else:
        return "end"

def force_summary_node(state: AgentState) -> dict:
    """
    Runs when max steps is reached. Forces the LLM to summarize 
    whatever it has gathered, using a CLEAN message list (not raw history)
    so prior tool-call-shaped messages don't bias it toward calling tools again.
    """
    llm = get_llm_no_tools(model_size="large")

    system_prompt = SystemMessage(content="""
    You have reached the maximum number of reasoning steps for this task.
    Based on everything found so far, provide your best possible answer now.
    Clearly state what you found and what you could not determine.
    Respond in plain text only.
    """)

    # Build a clean summary of tool results as plain text instead of passing
    # raw message history, which biases the model toward tool-call-shaped output
    tool_summary_lines = []
    for msg in state["messages"]:
        if isinstance(msg, ToolMessage):
            tool_summary_lines.append(f"- {msg.content[:300]}")

    tool_summary_text = "\n".join(tool_summary_lines) if tool_summary_lines else "No tool results were gathered."

    human_message = HumanMessage(content=f"""
    Original task: {state['task']}

    Information gathered so far:
    {tool_summary_text}

    Provide your best final answer now.
    """)

    try:
        response = llm.invoke([system_prompt, human_message])
    except Exception as e:
        response = AIMessage(content=f"Unable to generate summary due to error: {str(e)[:200]}")

    print(f"\n[FORCE SUMMARY] {response.content[:200]}")

    return {
        "messages": [response],
        "step_count": state["step_count"] + 1
    }

def build_graph():
    """
    Assembles the nodes into a runnable graph.
    This is where we define the flow: what runs first, what runs next.
    """

    # Initialize the graph with our state schema
    graph = StateGraph(AgentState)

    # Add nodes — first argument is the name, second is the function
    graph.add_node("planner", planner_node)
    graph.add_node("tools", tool_node)
    graph.add_node("force_summary", force_summary_node)   # new node

    # Define the flow
    graph.set_entry_point("planner")          # planner runs first

    # Conditional edge: after planner, branch based on should_continue()
    graph.add_conditional_edges(
        "planner",
        should_continue,
        {
            "tools": "tools",   # if tool needed, go to tool_node
            "force_summary": "force_summary",   # if max steps reached, go to force_summary_node
            "end": END          # if not, end the graph
        }
    )

    # After tools run, ALWAYS go back to planner to reason about the result
    graph.add_edge("tools", "planner")
    graph.add_edge("force_summary", END)   # force_summary always ends after running

    return graph.compile()