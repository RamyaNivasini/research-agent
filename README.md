# Research Agent — LangGraph + Tools + Memory

An end-to-end agentic AI system that reasons over tasks, uses tools to gather 
information, maintains long-term memory across sessions, and recovers 
gracefully from failures.

**Benchmark result: 15/15 tasks (100%) across factual search, 
calculation, and multi-step reasoning.**

---

## Architecture
```
User Task
↓
LangGraph Planner Node
↓ (retrieves relevant past memories from ChromaDB)
↓ (injects error correction if previous tool failed)
↓
[Decision: tool needed?]
├── YES → Tool Node
│ ├── web_search (Tavily)
│ └── execute_python (sandboxed subprocess)
│ ↓ (blocks repeat queries, detects execution errors)
└── NO  → Final Answer
[Max steps reached?] → Force Summary Node → Final Answer
[Task complete] → Episodic Summarizer → ChromaDB (saves memory)
```

---

## Tech Stack

| Component | Technology |
|---|---|
| Agent framework | LangGraph + LangChain |
| LLM | Groq (`openai/gpt-oss-120b`) |
| Web search | Tavily API |
| Code execution | Python subprocess (sandboxed) |
| Long-term memory | ChromaDB (vector database) |
| Memory summarization | Groq (`openai/gpt-oss-20b`) |
| API serving | FastAPI + Uvicorn |
| Deployment | Docker |

---

## Key Features

**Agentic reasoning loop** — LangGraph state machine that plans, 
executes tools, observes results, and loops until task is complete 
or a safety cutoff is reached.

**Tool use** — Web search (Tavily) for current information; 
Python code execution for calculations and data processing.

**Long-term memory** — ChromaDB stores episodic summaries of 
completed tasks. Semantically similar past tasks are retrieved 
and injected into context, eliminating redundant tool calls.

**Failure recovery (5 mechanisms, all evidence-verified):**
1. Error-aware retry on tool-call JSON parsing failures
2. Structural block on repeated identical search queries
3. Tool execution error detection + correction injection
4. Graceful max-step fallback (force summary, never blank output)
5. LLM call crash prevention with specific error routing

---

## Benchmark Results

Evaluated on 15 custom tasks across 3 categories:

| Category | Pass Rate | Avg Time |
|---|---|---|
| Factual search | 5/5 (100%) | 5.7s |
| Calculation | 5/5 (100%) | 4.1s |
| Multi-step (search + code) | 5/5 (100%) | 27.3s |
| **Overall** | **15/15 (100%)** | **12.4s** |

---

## Setup

### Prerequisites
- Python 3.11
- Docker (for containerized deployment)
- [Groq API key](https://console.groq.com) (free)
- [Tavily API key](https://tavily.com) (free, 1000 searches/month)

### Local Setup

```bash
git clone https://github.com/RamyaNivasini/research-agent
cd research-agent
python -m venv venv
venv\Scripts\activate        # Windows
pip install -r requirements.txt
```

Create `.env` file:
```
GROQ_API_KEY=your_groq_key_here
TAVILY_API_KEY=your_tavily_key_here
```
Run the agent directly:
```bash
python run_agent.py
```

Run the benchmark:
```bash
python run_benchmark.py
```

### Streamlit UI

```bash
streamlit run app.py
```

Opens at `http://localhost:8501`. Provides:
- Task input and agent execution
- Live agent thinking log (planner steps, tool calls, memory retrieval)
- Long-term memory browser (right panel)

### API Server

```bash
python api.py
```

API available at `http://localhost:8000`
Interactive docs at `http://localhost:8000/docs`

**Endpoints:**
- `GET /health` — health check
- `POST /run` — run a task

```bash
curl -X POST http://localhost:8000/run \
  -H "Content-Type: application/json" \
  -d '{"task": "What is the capital of Japan?"}'
```

### Docker Deployment

```bash
docker build -t research-agent .
docker run -p 8000:8000 --env-file .env research-agent
```

---

## Project Structure
```
research_agent/

├── src/
│   ├── __init__.py
│   ├── graph.py        # LangGraph state machine, nodes, routing
│   ├── tools.py        # web_search, execute_python tools
│   └── memory.py       # ChromaDB retrieval, episodic summarization
├── benchmark/
│   ├── __init__.py
│   ├── test_cases.py   # 15 evaluation tasks
│   ├── runner.py       # automated benchmark runner
│   └── results.py      # metrics reporting
├── app.py              # Streamlit UI
├── api.py              # FastAPI server
├── run_agent.py        # agent entry point
├── run_benchmark.py    # benchmark entry point
├── Dockerfile
├── .dockerignore
├── requirements.txt
├── PHASE5_TEST_LOG.md  # failure recovery test evidence
└── .gitignore
```

---

## Known Limitations

- `execute_python` uses subprocess — not a fully isolated sandbox. 
  Acceptable for controlled input; production deployments with 
  untrusted user input would require Docker-in-Docker or e2b.dev.
- Groq's tool-call JSON parser is fragile with multi-line code 
  containing comments — mitigated via retry logic and prompt rules, 
  but root cause is a platform limitation not fully within our control.
- Memory retrieval is semantic but not temporal — older memories 
  are not automatically expired or ranked by recency.

---

## Future Improvements

- Add `fetch_url` tool for direct webpage content retrieval
- Replace keyword-based benchmark scoring with LLM-as-judge evaluation
- Add memory expiration/recency weighting
- Extend to GAIA benchmark for standardized comparison
- Add streaming responses to the FastAPI endpoint

