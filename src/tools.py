# src/tools.py

import os
from dotenv import load_dotenv
from langchain_core.tools import tool
from tavily import TavilyClient
import subprocess
import tempfile
import os as os_module

load_dotenv()

tavily_client = TavilyClient(api_key=os.getenv("TAVILY_API_KEY"))


@tool
def web_search(query: str) -> str:
    """
    Search the web for current information on a topic.
    Use this when you need facts, current events, or data you don't already know.
    
    Args:
        query: The search query string.
    
    Returns:
        A string containing search results.
    """
    print(f"\n[TOOL: web_search] Searching for: {query}")

    try:
        response = tavily_client.search(
            query=query,
            max_results=3,
            search_depth="basic"
        )

        results = response.get("results", [])

        if not results:
            return "No results found."

        # Format results into a readable string for the LLM
        formatted = []
        for i, r in enumerate(results, 1):
            formatted.append(
                f"{i}. {r['title']}\n{r['content'][:300]}\nSource: {r['url']}\n"
            )

        return "\n".join(formatted)

    except Exception as e:
        print(f"[TOOL ERROR] web_search failed: {e}")
        return f"Search failed with error: {str(e)}"
    
@tool
def execute_python(code: str) -> str:
    """
    Execute Python code and return the output.
    Use this for calculations, data processing, or any task that requires running code.
    The code must print() its results to be visible.
    
    Args:
        code: Valid Python code as a string.
    
    Returns:
        The stdout/stderr output of running the code.
    """
    print(f"\n[TOOL: execute_python] Running code:\n{code}")

    try:
         # Strip single-line comments before execution
        # This prevents Groq's tool-call JSON parser from choking on # characters
        clean_lines = []
        for line in code.split("\n"):
            stripped = line.strip()
            if stripped.startswith("#"):
                continue  # skip pure comment lines
            # Remove inline comments (but preserve # inside strings — simple heuristic)
            if " #" in line and not ('"' in line or "'" in line):
                line = line[:line.index(" #")]
            clean_lines.append(line)
        clean_code = "\n".join(clean_lines).strip()

        print(f"[TOOL: execute_python] Cleaned code:\n{clean_code}")

        with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False) as f:
            f.write(clean_code)
            temp_path = f.name

        result = subprocess.run(
            ["python", temp_path],
            capture_output=True, text=True, timeout=10
        )

        # Clean up the temp file
        os_module.unlink(temp_path)

        if result.returncode != 0:
            return f"Code failed with error:\n{result.stderr}"

        output = result.stdout.strip()
        return output if output else "Code ran successfully but produced no output. Did you forget print()?"

    except subprocess.TimeoutExpired:
        return "Code execution timed out (10 second limit). Simplify the code."
    except Exception as e:
        return f"Execution failed: {str(e)}"