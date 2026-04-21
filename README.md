# my-trip

AI-powered trip planner that uses your personal travel history to build personalized itineraries. Built with a LangGraph multi-agent system, RAG over past trip documents, real-time web research, budget estimation, and a React frontend with FastAPI streaming backend.

---

## What it does

You enter a destination and your departure city. The AI team:

1. Searches your **past trip documents** (PDFs, CSVs) to ground recommendations in your personal history
2. **Researches** current weather, top attractions, and travel tips for the destination
3. **Confirms your budget** with you before running cost estimates
4. **Estimates costs** and finds flight options
5. Writes a **friendly, descriptive trip summary** with everything you need

---

## Architecture

```
User → FastAPI (SSE streaming) → LangGraph supervisor
                                      ├── rag_agent        (FAISS + personal docs)
                                      ├── research_agent   (Tavily web search)
                                      ├── budget_confirmation (human-in-the-loop)
                                      ├── budget_agent     (cost + flights)
                                      └── writer_agent     (final summary)
```

- **LangGraph** — multi-agent graph with supervisor routing and human-in-the-loop interrupt/resume
- **RAG** — HuggingFace `all-MiniLM-L6-v2` embeddings + FAISS vector store over your trip history
- **FastAPI** — Server-Sent Events (SSE) streaming so the UI updates in real time
- **React + Vite** — clean product-style UI, no agent internals exposed to the user
- **Agent monitoring** — every LLM call, tool call, and latency logged to `logs/` as JSONL

---

## Project structure

```
trip_planner/
├── agents.py      # All agent nodes (supervisor, RAG, research, budget, writer)
├── config.py      # LLM config (Groq)
├── graph.py       # LangGraph StateGraph definition
├── monitor.py     # LangChain callback-based agent monitor
├── rag.py         # FAISS retriever built from trip-planner/Data/
├── state.py       # AgentState TypedDict
├── tools.py       # 8 tools: search_web, search_flights, check_weather, etc.
└── api/
    ├── app.py     # FastAPI app with CORS
    └── routes.py  # /chat and /chat/{thread_id}/reply SSE endpoints

frontend/
├── src/
│   ├── App.jsx
│   └── components/
│       ├── PlannerForm.jsx     # Origin + destination + style inputs
│       ├── LoadingState.jsx    # Progress steps during planning
│       ├── BudgetConfirm.jsx   # Budget confirmation modal
│       └── TripResult.jsx      # Final trip plan display
└── vite.config.js

trip-planner/
├── Data/          # Your personal trip PDFs and CSVs (not committed)
└── .env           # API keys (not committed)
```

---

## Setup

### 1. Clone and install

```bash
git clone https://github.com/buwaketaki/my-trip.git
cd my-trip
uv sync
```

### 2. Add your API keys

Create `trip-planner/.env`:

```
GROQ_API_KEY=...
TAVILY_API_KEY=...
GOOGLE_API_KEY=...
OPENAI_API_KEY=...
```

### 3. Add your travel documents

Drop PDFs or CSVs into `trip-planner/Data/` — past itineraries, budget sheets, anything about your trips.

### 4. Run the backend

```bash
uv run uvicorn trip_planner.api.app:app --reload --port 8000
```

### 5. Run the frontend

```bash
cd frontend
npm install
npm run dev
```

Open [http://localhost:5173](http://localhost:5173)

---

## API keys needed

| Key | Where to get |
|---|---|
| `GROQ_API_KEY` | [console.groq.com](https://console.groq.com) |
| `TAVILY_API_KEY` | [app.tavily.com](https://app.tavily.com) |
| `GOOGLE_API_KEY` | [aistudio.google.com](https://aistudio.google.com) |
| `OPENAI_API_KEY` | [platform.openai.com](https://platform.openai.com) |
