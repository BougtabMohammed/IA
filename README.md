# HydroSim-Orchestrator: AI Agent for School Water Consumption Simulation

This project is an end-to-end AI water consumption simulation application for Moroccan school buildings:

- FastAPI backend running a LangChain/LangGraph-powered HydroSim-Orchestrator agent
- Next.js + Tailwind + shadcn-style frontend chat UI
- Multi-thread chat support using LangGraph SQLite checkpointing
- Markdown-rendered simulation reports in the UI

## Overview

The system accepts building characteristics (occupants, surface area, sanitary facilities, etc.) and returns a comprehensive water consumption simulation with normative justifications and ML predictions.

## High-Level Architecture

```mermaid
flowchart LR
		U[User Browser] --> F[Next.js Chat UI :3000]
		F -->|POST /brief| B[FastAPI Backend :8000]
		B --> A[LangChain Agent]
		A --> T1[SQL Building DB]
		A --> T2[FAISS Normatives]
		A --> T3[ML Water Prediction]
		A --> C[(SQLite checkpoint\nfinance_agent.db)]
		A --> L[Groq LLM]
		B --> F
		F --> U
```

## Request Flow

```mermaid
sequenceDiagram
		participant User
		participant UI as Next.js UI
		participant API as FastAPI
		participant Agent as HydroSim-Orchestrator
		participant LLM as Groq
		participant Tools as Water Simulation Tools

		User->>UI: Send building query
		UI->>API: OPTIONS /brief (CORS preflight)
		API-->>UI: 200 OK
		UI->>API: POST /brief {query, thread_id}
		API->>Agent: run_agent(query, thread_id)
		Agent->>LLM: Reasoning + tool orchestration
		LLM->>Tools: Call SQL, RAG, ML tools
		Tools-->>LLM: Tool results
		LLM-->>Agent: Structured simulation report
		Agent-->>API: result string
		API-->>UI: {result}
		UI-->>User: Render markdown response
```

## Project Structure

```text
agentic-ai-lanchain/
├── app/
│   ├── agent.py          # Agent initialization + run_agent
│   ├── config.py         # Pydantic settings from .env
│   ├── main.py           # FastAPI app (/health, /brief)
│   ├── models.py         # SQLAlchemy models
│   ├── schema.py         # Request/response models
│   ├── tools.py          # Water simulation tools (SQL, RAG, ML)
│   └── automl_eau_maroc (1).pkl  # FLAML trained model
├── frontend/
│   ├── app/              # Next.js app router pages
│   ├── components/       # Chat UI + shadcn-style components
│   ├── lib/              # API client + shared types
│   └── package.json
├── scripts/
│   └── bootstrap_langsmith.py  # Evaluation dataset creation
├── run.py                # Backend entry point
└── pyproject.toml
```

## Tech Stack

- Backend: FastAPI, LangChain, LangGraph, ChatGroq, Pydantic Settings
- Agent memory: SQLite checkpoint via LangGraph
- Tools: SQL queries, FAISS vector search for normatives, FLAML ML prediction
- ML: FLAML AutoML with scikit-learn for water consumption prediction
- Database: SQLite with SQLAlchemy and Alembic migrations
- Frontend: Next.js 14, React, Tailwind CSS, shadcn-style components, react-markdown

## Prerequisites

- Python 3.13+
- Node.js 18+
- uv package manager
- npm
- API keys:
	- GROQ_API_KEY
	- LANGSMITH_API_KEY (optional, for evaluation)

## Environment Variables

Create a root .env file:

```env
GROQ_API_KEY=your_real_groq_key
LANGSMITH_API_KEY=your_langsmith_api_key
LANGSMITH_PROJECT=hydrosim-evals
LANGSMITH_TRACING=true
USER_AGENT=hydrosim-agent/1.0
```

Notes:

- GROQ_API_KEY must be a valid Groq key or requests will fail with 401 invalid_api_key.
- LANGSMITH_API_KEY is required if you want to create datasets or publish evaluation runs to LangSmith.
- LANGSMITH_PROJECT controls where traces and evaluation runs appear in LangSmith.
- USER_AGENT helps avoid warnings from web-related tooling.

For frontend, create frontend/.env.local:

```env
NEXT_PUBLIC_API_URL=http://localhost:8000
```

## Run The Backend

From project root:

```bash
uv sync
uv run run.py
```

Backend will run at:

- http://localhost:8000
- Swagger docs: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## Create LangSmith Dataset

From project root, create a static eval dataset for water consumption simulation:

```bash
uv run python -m scripts.bootstrap_langsmith
```

To also generate live examples by calling the HydroSim-Orchestrator agent:

```bash
uv run python -m scripts.bootstrap_langsmith --include-live
```

Optional custom dataset name:

```bash
uv run python -m scripts.bootstrap_langsmith --dataset-name hydrosim-evals-v2
```

## Run LangSmith Evaluation

The same script can also execute the evaluation suite against the dataset. This will:

- ensure the dataset exists
- run the HydroSim-Orchestrator agent against each building example
- score outputs with rule-based checks and LLM-as-judge evaluators
- publish the experiment to LangSmith

Run the default evaluation:

```bash
uv run python -m scripts.bootstrap_langsmith --evaluate
```

Create or refresh live examples first, then evaluate:

```bash
uv run python -m scripts.bootstrap_langsmith --include-live --evaluate
```

Use a custom dataset name and experiment prefix:

```bash
uv run python -m scripts.bootstrap_langsmith --dataset-name hydrosim-evals-v2 --evaluate --experiment-prefix hydrosim-v2-groq
```

Notes:

- `--evaluate` requires a valid `GROQ_API_KEY` because the script uses Groq as the evaluation judge model.
- `--include-live` invokes the agent and tools to auto-generate examples, so it is slower.
- Successful runs print the LangSmith experiment name so you can open the results in your LangSmith workspace.

## Run The Frontend UI

From frontend folder:

```bash
npm install
npm run dev
```

Frontend will run at:

- http://localhost:3000

## API Endpoints

### GET /health

Response:

```json
{"status": "ok"}
```

### POST /brief

Request:

```json
{
	"query": "Simuler la consommation d'eau pour un bâtiment scolaire avec 200 occupants, 900 m², 8 sanitaires, 50 m² d'espaces verts, état mauvais, cantine oui, climatisation aucune, région Rabat-Salé-Kénitra",
	"thread_id": "thread-1"
}
```

Response:

```json
{
	"result": "Markdown formatted simulation report with metadata, similar buildings, norms, ML prediction, justification, and uncertainty factors"
}
```

## UI Features

- Modern minimal chat layout
- New chat thread creation
- Thread switching and deletion
- Markdown rendering for simulation reports
- Loading states and error fallback messages
- CORS-ready backend integration

## Design Notes

- The frontend uses a clean, card-based chat composition
- Sidebar separates thread management from message flow
- Assistant responses are rendered as markdown blocks for readability
- Backend is intentionally thin: API layer delegates business logic to HydroSim-Orchestrator
- Agent prompt enforces structured water simulation format with mandatory sections

## Quick Validation Checklist

1. Start backend and open /docs.
2. Call GET /health and verify status ok.
3. Start frontend and open http://localhost:3000.
4. Create a new thread and send a building simulation query.
5. Confirm markdown response renders in the chat with sections for metadata, norms, prediction, and justification.

## Troubleshooting

### 401 invalid_api_key from Groq

- Verify GROQ_API_KEY in root .env.
- Ensure there are no quotes or trailing spaces.
- Restart backend after updating .env.

### OPTIONS /brief 405 Method Not Allowed

- Ensure CORS middleware is enabled in app/main.py.
- Confirm frontend origin is allowed (http://localhost:3000).

### ModuleNotFoundError: No module named 'flaml'

- Run `uv sync` to install all dependencies including FLAML.
- Ensure scikit-learn version is 1.6.1 (pinned in pyproject.toml).

### Can't get attribute '_RemainderColsList'

- This indicates a scikit-learn version mismatch with the pickled model.
- The model was trained with sklearn 1.6.1 - ensure this version is installed.
- Run `uv sync` to get the correct dependency versions.

### Frontend cannot connect to backend

- Confirm backend is running on port 8000.
- Confirm frontend/.env.local has NEXT_PUBLIC_API_URL=http://localhost:8000.

## Future Improvements

- Add more Moroccan regions and building types to the ML model
- Implement FAISS vector database for normative documents
- Add SQL database with historical building data
- Add streaming responses in UI
- Add auth and user-specific thread storage
- Add endpoint-level error normalization for cleaner UI messages
- Add PDF report generation for simulation results
- Integrate with Moroccan water authority APIs for real-time norms


this modification qw