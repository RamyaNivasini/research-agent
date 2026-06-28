# src/memory.py

import chromadb
import uuid
from datetime import datetime
import os
from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langchain_core.messages import HumanMessage, SystemMessage, ToolMessage

load_dotenv()

# Persistent client — one shared instance for the whole agent
_client = None
_collection = None

def _get_collection():
    """
    Lazy initialization — creates client and collection on first use.
    This prevents stale object references when the collection is deleted/recreated.
    """
    global _client, _collection
    if _client is None:
        _client = chromadb.PersistentClient(path="./data/chroma_db")
    _collection = _client.get_or_create_collection(name="agent_memory")
    return _collection

def save_memory(summary: str, task: str) -> str:
    """
    Saves a memory entry (an episodic summary) to long-term storage.

    Args:
        summary: The LLM-generated summary of what happened in this task.
        task: The original task text, stored as metadata for reference.

    Returns:
        The unique ID assigned to this memory.
    """
    collection = _get_collection()
    memory_id = str(uuid.uuid4())

    collection.add(
        documents=[summary],
        metadatas=[{
            "task": task,
            "timestamp": datetime.now().isoformat()
        }],
        ids=[memory_id]
    )

    print(f"[MEMORY] Saved new memory: {summary[:100]}...")
    return memory_id


def retrieve_relevant_memories(query: str, n_results: int = 3) -> list[str]:
    """
    Retrieves the most semantically relevant past memories for a given query.

    Args:
        query: The current task/question to find related memories for.
        n_results: How many memories to retrieve.

    Returns:
        A list of memory summary strings. Empty list if no memories exist yet.
    """
    collection = _get_collection()
    # Guard against querying an empty collection — Chroma errors if n_results
    # exceeds the number of stored documents
    count = collection.count()
    if count == 0:
        return []

    actual_n = min(n_results, count)

    results = collection.query(
        query_texts=[query],
        n_results=actual_n
    )

    # results["documents"] is a list of lists (one inner list per query) — we only sent one query
    memories = results["documents"][0] if results["documents"] else []

    if memories:
        print(f"[MEMORY] Retrieved {len(memories)} relevant past memories")

    return memories

def generate_episode_summary(task: str, messages: list) -> str:
    """
    Takes the completed agent run's message history and generates a 
    3-sentence episodic summary the agent can recall in future runs.

    This is intentionally separate from the main graph LLM — it's a
    lightweight, focused call with no tools bound.
    """
    llm = ChatGroq(
        model="openai/gpt-oss-20b",
        temperature=0,
        api_key=os.getenv("GROQ_API_KEY"),
        max_tokens=300   # summaries should be short — enforce this at API level too
    )

    # Extract only the meaningful content from message history
    # Skip raw ToolMessages (noisy) — summarize at a higher level
    content_parts = []
    for msg in messages:
        if isinstance(msg, ToolMessage):
            content_parts.append(f"Tool result: {msg.content[:200]}")
        elif hasattr(msg, "content") and msg.content:
            content_parts.append(msg.content[:300])

    conversation_summary = "\n".join(content_parts[-10:])  # last 10 items max

    system_prompt = SystemMessage(content="""
    You are a memory summarizer for an AI agent.
    Given a completed task and the agent's reasoning history, write a 3-sentence summary.
    Sentence 1: What the task was.
    Sentence 2: What key facts were found or actions taken.
    Sentence 3: What the final answer or outcome was.
    Be specific and factual. No filler phrases. Plain text only, no markdown.
    """)

    human_message = HumanMessage(content=f"""
    Task: {task}

    Agent's work:
    {conversation_summary}

    Write the 3-sentence episodic summary now.
    """)

    try:
        response = llm.invoke([system_prompt, human_message])
        return response.content.strip()
    except Exception as e:
        # Don't let memory failure crash the agent — return a basic fallback
        return f"Task completed: {task[:100]}. Summary generation failed: {str(e)[:100]}"
    
