# api.py
from dotenv import load_dotenv
# load_dotenv()
import os

# Explicit path — works regardless of what directory the server is launched from
load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), ".env"))
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from datetime import datetime
import uvicorn

from run_agent import run_agent

app = FastAPI(
    title="Research Agent API",
    description="LangGraph-based research agent with tool use, memory, and failure recovery",
    version="1.0.0"
)

# Allow cross-origin requests — needed if you build a frontend later
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"]
)


class TaskRequest(BaseModel):
    task: str


class TaskResponse(BaseModel):
    task: str
    answer: str
    timestamp: str


class HealthResponse(BaseModel):
    status: str
    timestamp: str


@app.get("/health", response_model=HealthResponse)
def health_check():
    """Health check endpoint — confirms the API is running."""
    return HealthResponse(
        status="healthy",
        timestamp=datetime.now().isoformat()
    )


@app.post("/run", response_model=TaskResponse)
def run_task(request: TaskRequest):
    """
    Runs the research agent on a given task.
    
    - Accepts a task string
    - Returns the agent's final answer
    - Memory is preserved across calls (ChromaDB persistent)
    """
    if not request.task.strip():
        raise HTTPException(status_code=400, detail="Task cannot be empty")

    if len(request.task) > 1000:
        raise HTTPException(status_code=400, detail="Task too long (max 1000 characters)")

    try:
        answer = run_agent(request.task)
        return TaskResponse(
            task=request.task,
            answer=answer,
            timestamp=datetime.now().isoformat()
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Agent error: {str(e)[:200]}")


if __name__ == "__main__":
    uvicorn.run("api:app", host="0.0.0.0", port=8000, reload=False)