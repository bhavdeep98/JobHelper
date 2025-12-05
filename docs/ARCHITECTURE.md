# JobHelper Architecture Overview

This document provides a concise view of how the platform is composed and how core flows move through it. For detailed module-level notes see `docs/LOW_LEVEL_DESIGN.md` and for user journeys see `docs/USER_SCENARIOS.md` and `docs/USE_CASES.md`.

## System Context (High Level)

```mermaid
flowchart LR
    user([Job Seeker / Recruiter])
    browser([Next.js Frontend])
    api([FastAPI Backend])
    db[(PostgreSQL)]
    openai[(OpenAI API)]
    scrapers([Scrapers & Agents])

    user -->|HTTP/HTTPS| browser
    browser -->|REST / JSON| api
    api -->|SQLAlchemy| db
    api -->|prompt + context| openai
    scrapers -->|ingest/enrich| db
    scrapers -. triggered via CLI/cron .-> api
```

## Deployment / Execution Modes
- **Local development:** Run FastAPI via `uvicorn` and Next.js via `npm run dev`. PostgreSQL can be local or Supabase. Agents and scripts can be invoked manually for enrichment.
- **Automated enrichment:** CLI scripts in `backend/agents` or helper scripts (`populate_*`, `update_*`) connect to the database to ingest companies, insights, and signals. Can be scheduled via cron or CI runners.
- **Interactive UX:** Users access the Next.js frontend, which calls the FastAPI endpoints for CRUD, chat, and matching.

## Backend Responsibilities
- **API surface (FastAPI):** Health, learning logs, companies, chat (RAG), applications, personal space, and matching endpoints defined in `backend/main.py`.
- **Persistence (SQLAlchemy):** Models in `backend/models.py` define companies, investments, users, applications, matches, and supporting artifacts (signals, insights, funding snapshots, resumes, etc.).
- **Agents:** Reusable enrichment and chat agents live in `backend/agents/` (e.g., `chat_agent.py`, scraping utilities, and runner scripts).
- **Utilities and scripts:** Supporting scripts (`populate_*`, `update_*`, `scrape_utils.py`) manage schema updates, demo data, and scraping.

## Reference Data Flow Examples

### RAG Chat Flow
```mermaid
sequenceDiagram
    participant User
    participant Frontend as Next.js Frontend
    participant API as FastAPI /chat
    participant Agent as Chat Agent
    participant DB as PostgreSQL
    participant OpenAI

    User->>Frontend: Ask company question
    Frontend->>API: POST /chat {question, filters}
    API->>DB: Filter companies + fetch context
    API->>Agent: Build prompt with company snippets
    Agent->>OpenAI: Send prompt
    OpenAI-->>Agent: Generated answer
    Agent-->>API: Answer + sources
    API-->>Frontend: JSON response
    Frontend-->>User: Render answer + citations
```

### Company Discovery & Application Tracking
```mermaid
flowchart TD
    subgraph Client
        UI[Company list/details UI]
    end
    subgraph Server
        API[FastAPI endpoints]
        Models[SQLAlchemy models]
    end
    DB[(PostgreSQL)]

    UI -->|GET /companies| API
    API --> Models
    Models --> DB
    UI -->|GET /companies/{id}| API
    UI -->|POST /companies/{id}/application| API
```

## Key Concepts
- **Matching platform:** Keyword-based matching today with planned embeddings. Results persisted as `Match` rows for later review.
- **Personal space:** Users can upload resumes, scrape portfolio content, and configure a public page.
- **Learning logs:** Journal entries linked to companies to capture growth and research.
- **Company dossiers:** Aggregated signals, founder profiles, insights, and funding data enriched by agents and scripts.
- **AI assistance:** RAG chat and founder email generation rely on OpenAI; make sure `OPENAI_API_KEY` is set.

## Operational Notes
- Default database URL lives in `backend/database.py`; override with `DATABASE_URL`.
- Tables are created on FastAPI startup via `Base.metadata.create_all(bind=engine)`.
- CORS currently allows `http://localhost:3000` for the Next.js frontend.
- API docs are available at `http://localhost:8000/docs` when the backend is running.
