# run_agent.py

from src.graph import build_graph, AgentState
from src.memory import generate_episode_summary, save_memory


def run_agent(task: str):
    """
    Entry point to run the agent on a task.
    """
    # Build the compiled graph
    app = build_graph()

    # print("\nGraph structure:")
    # print(app.get_graph().draw_ascii())

    # Define the initial state
    # Every field in AgentState must be initialized
    initial_state: AgentState = {
        "messages": [],
        "task": task,
        "plan": "",
        "tool_results": [],
        "step_count": 0,
        "final_answer": "",
        "last_tool_error": "",
        "search_history": []
    }

    print(f"\n{'='*50}")
    print(f"TASK: {task}")
    print(f"{'='*50}")

    final_state = app.invoke(initial_state)

    # The final answer is the content of the last AI message
    final_answer = final_state["messages"][-1].content

    # Only save memory if the task actually completed successfully
    # Don't pollute memory with failure summaries
    task_failed = (
        "technical error" in final_answer.lower() or
        "cannot complete" in final_answer.lower() or
        "repeated technical error" in final_answer.lower()
    )

    if not task_failed:
        try:
            summary = generate_episode_summary(task, final_state["messages"])
            save_memory(summary, task)
        except Exception as e:
            print(f"[MEMORY] Failed to save memory (non-fatal): {e}")
    else:
        print(f"[MEMORY] Skipping memory save — task did not complete successfully")

    return final_answer

def clear_memory():
    import src.memory as mem_module
    # Close existing client before creating a new one — prevents SQLite lock on Windows
    if mem_module._client is not None:
        try:
            mem_module._client.delete_collection("agent_memory")
        except Exception:
            pass
        mem_module._client = None
        mem_module._collection = None
    # Now let _get_collection() create a fresh client and collection
    mem_module._get_collection()
    print("[MEMORY] Cleared all memories.")

# if __name__ == "__main__":
#     # clear_memory()   # Remove this line after initial clean run

#     # Run 1 — this will save a memory
#     result = run_agent(
#         "Search the web to find what year Python was first released. "
#         "Then calculate how many years ago that was based on today's actual date."
#     )
#     print(f"\nFINAL RESULT:\n{result}")

#     print("\n" + "="*50)
#     print("RUNNING SECOND TASK TO TEST MEMORY RETRIEVAL")
#     print("="*50)

#     # Run 2 — should retrieve the Python memory and use it without re-searching
#     result2 = run_agent(
#         "What was Python's first release year? How many years ago was that?"
#     )
#     print(f"\nFINAL RESULT:\n{result2}")

if __name__ == "__main__":
    result = run_agent("What is the capital of Australia, and what is its population?")
    print(f"\nFINAL RESULT:\n{result}")