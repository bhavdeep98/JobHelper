# Low-Level Design

This document drills into how core backend components are wired together, including modules, data flows, and relationships.

## Module Map

- **`backend/main.py`**
  - Bootstraps FastAPI app, configures CORS, creates tables, and defines routes for health, learning logs, companies, chat, applications, personal space, and matching.
  - Pydantic request schemas: `LearningLogCreate`, `ChatRequest`, `ApplicationCreate`, `ApplicationUpdate`, `EmailGenerateRequest`, and profile/company signup payloads.
- **`backend/models.py`**
  - SQLAlchemy models for companies, users, applications, signals, funding snapshots, investments, jobs, insights, apprenticeship scores, learning logs, matches, and join entities.
  - Relationship helpers expose `back_populates` and cascade rules for linked data.
- **`backend/database.py`**
  - Defines `engine`, `SessionLocal`, `Base`, and `get_db()` dependency used by all endpoints.
  - Connection string derived from `DATABASE_URL` env var (defaults to local Postgres instance).
- **`backend/agents/`**
  - `chat_agent.py`: RAG composition of company context + OpenAI call.
  - `*scraper.py` / `run_scrapers.py`: data collection and enrichment utilities for companies and hiring signals.
- **`backend/scrape_utils.py`**
  - Shared scraping helpers (portfolio, careers) used by endpoints and agents.
- **Schema / data maintenance scripts**
  - `update_schema.py`, `update_user_schema.py`: migrations-like helpers for schema evolution.
  - `populate_demo_profiles.py`, `populate_dummy_data.py`: seeding/demo setup.
  - `check_user.py`, `check_demo_user.py`: sanity checks for required users and demo data.

## Data Access Patterns
- **Session lifecycle:** Each route dependency injects a scoped SQLAlchemy session from `get_db()`. Sessions are committed or rolled back via explicit calls inside the endpoint handlers (e.g., create/update operations) and closed by the dependency teardown.
- **CRUD helpers:** Inline logic inside routes builds queries and updates models directly (e.g., `get_companies` assembling derived fields such as latest funding snapshot, apprenticeship score, and hiring signals count).
- **Filtering:** Query parameters are handled through FastAPI `Query` objects to filter by stage, founded-year bounds, and VC firm slug.
- **Sorting:** Sorting logic is implemented in-memory after query execution (`sort_by` parameter) for company listings.

## Data Model Relationships

```mermaid
erDiagram
    PortfolioCompany ||--o{ VCInvestment : has
    VCFirm ||--o{ VCInvestment : invests
    PortfolioCompany ||--o{ CompanyFundingSnapshot : milestones
    PortfolioCompany ||--|| CompanyCareers : has
    CompanyCareers ||--o{ CompanyJobPosting : lists
    PortfolioCompany ||--|| FounderProfile : features
    PortfolioCompany ||--|| CompanyInsight : summarizes
    PortfolioCompany ||--o{ HiringSignal : emits
    PortfolioCompany ||--|| ApprenticeshipScore : scores
    PortfolioCompany ||--o{ CompanyApplication : tracks
    PortfolioCompany ||--o{ CompanyUser : contacts
    User ||--o{ CompanyUser : represents
    User ||--o{ UserLearningLog : writes
    User ||--o{ Match : receives
    PortfolioCompany ||--o{ Match : presents
```

## Endpoint-to-Model Touchpoints

| Endpoint | Primary Models | Notes |
| --- | --- | --- |
| `GET /` | — | Health check. |
| `POST /learning-logs`, `GET /learning-logs` | `UserLearningLog` | Create and list logs with optional tags and company linkage. |
| `GET /companies` | `PortfolioCompany`, `CompanyFundingSnapshot`, `VCInvestment`, `VCFirm`, `ApprenticeshipScore`, `HiringSignal` | Filtering by stage, VC, founded year; computes derived fields. |
| `GET /companies/{id}` | `PortfolioCompany` + related `FounderProfile`, `CompanyInsight`, `HiringSignal`, `ApprenticeshipScore`, `CompanyCareers` | Returns dossier-style details. |
| `POST /chat` | `PortfolioCompany` (context), OpenAI | Delegates to chat agent for RAG answer generation. |
| `POST /companies/{id}/application`, `GET /companies/{id}/application`, `GET /applications` | `CompanyApplication`, `PortfolioCompany` | Upserts application state, notes, and founder email metadata. |
| `POST /companies/{id}/generate-founder-email` | `PortfolioCompany`, OpenAI | Generates personalized outreach using company context and user background. |
| `POST /users/space/update` | `User` | Updates public space settings and theme. |
| `POST /users/upload-resume` | `User` | Persists resume path reference. |
| `POST /users/scrape-portfolio` | `User`, `scrape_utils` | Scrapes portfolio URL, stores extracted content. |
| `GET /users/public/{email}` | `User` | Public-facing profile fetch by email. |
| `POST /users/profile` | `User` | Upserts seeker profile, including preferences. |
| `POST /companies/signup` | `CompanyUser`, `PortfolioCompany`, `User` | Registers recruiting contact and associates with company. |
| `POST /matches/generate`, `GET /matches` | `Match`, `PortfolioCompany`, `User` | Keyword-based scoring and retrieval of matches. |

## Request Flow Details

1. **Learning log creation**
   - Validate payload via `LearningLogCreate`.
   - Create `UserLearningLog` with optional `company_id`, commit, and refresh before returning.
2. **Company listing**
   - Build SQLAlchemy query on `PortfolioCompany`, optionally join `VCInvestment` and `VCFirm` to filter by VC slug.
   - Post-process per company: retrieve latest `CompanyFundingSnapshot`, derive stage/date, optionally filter by stage, and shape response object.
   - Sort list based on `sort_by` parameter (score, founded year, or latest funding date).
3. **Application upsert**
   - Fetch company; raise 404 if missing.
   - Retrieve or create `CompanyApplication` per `company_id`, update mutable fields, and commit.
4. **Founder email generation**
   - Use company context and user-provided background to build prompt; call OpenAI and persist `founder_email_draft` plus optional send timestamp.
5. **Matching generation**
   - Accepts profile filters; performs keyword-based scoring between a user and companies; writes `Match` rows with reasoning payload.

## Observability and Configuration
- **Configuration:** Driven by environment variables (`DATABASE_URL`, `OPENAI_API_KEY`).
- **CORS:** Allows `http://localhost:3000` by default; adjust in `main.py` for production origins.
- **Schema creation:** `Base.metadata.create_all(bind=engine)` ensures tables exist at startup (sufficient for dev/test; consider Alembic for production migrations).
- **Error handling:** Uses `HTTPException` for 404/validation cases; other errors bubble up to FastAPI default handlers.
