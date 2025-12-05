# Use Cases

This document enumerates primary use cases the platform supports and the subsystems they engage.

| Use Case | Actors | Description | Key Endpoints / Components |
| --- | --- | --- | --- |
| Discover promising companies | Job seeker | Browse and filter startup list, inspect dossiers, and identify opportunities. | `GET /companies`, `GET /companies/{id}`, company insights/hiring signals models |
| Log research and learnings | Job seeker | Capture learnings tied to specific companies with tags for recall. | `POST /learning-logs`, `GET /learning-logs`, `UserLearningLog` |
| Ask contextual questions | Job seeker | Chat with RAG agent to summarize company info and answer questions. | `POST /chat`, `agents/chat_agent.py`, OpenAI API |
| Track applications | Job seeker | Record interest, notes, and outreach drafts per company. | `POST /companies/{id}/application`, `GET /companies/{id}/application`, `CompanyApplication` |
| Generate founder outreach | Job seeker | Produce personalized founder email drafts using company context + user background. | `POST /companies/{id}/generate-founder-email`, OpenAI |
| Build public profile | Job seeker | Publish resume, portfolio highlights, and themed personal space. | `POST /users/space/update`, `POST /users/upload-resume`, `POST /users/scrape-portfolio`, `GET /users/public/{email}` |
| Recruiter signup | Recruiter | Register a recruiting contact and connect to a company record. | `POST /companies/signup`, `CompanyUser` |
| Generate matches | Job seeker | Score companies against a seeker profile and store ranked matches. | `POST /matches/generate`, `GET /matches`, `Match` |
| Populate company intelligence | Automation agent | Scrape and enrich company data for dossiers and signals. | `backend/agents/*`, `backend/scrape_utils.py`, DB writes to `PortfolioCompany` and related tables |

## Coverage Map
- The **frontend** orchestrates these flows through pages/components that call the listed endpoints.
- The **backend** (`main.py`) exposes the APIs; **models** persist state; **agents** add enriched insights; **OpenAI** powers chat and email generation.
- See `docs/USER_SCENARIOS.md` for narrative journeys and `docs/LOW_LEVEL_DESIGN.md` for module-level wiring.
