# CLAUDE.md - AI Assistant Guide for JobHelper

> **Last Updated**: December 5, 2025
> **Project**: JobHelper - Intelligent Job Seeker & Company Matching Platform

## Table of Contents

1. [Project Overview](#project-overview)
2. [Repository Structure](#repository-structure)
3. [Backend Architecture](#backend-architecture)
4. [Frontend Architecture](#frontend-architecture)
5. [Development Workflows](#development-workflows)
6. [Code Conventions](#code-conventions)
7. [Database Schema](#database-schema)
8. [API Patterns](#api-patterns)
9. [Agent System](#agent-system)
10. [Testing](#testing)
11. [Common Tasks](#common-tasks)
12. [Known Issues & TODOs](#known-issues--todos)
13. [AI Assistant Guidelines](#ai-assistant-guidelines)

---

## Project Overview

**JobHelper** is a comprehensive platform that bridges job seekers and companies through intelligent matching and automated data enrichment. The platform features:

- **Matching Platform**: Skill-based matching between job seekers and companies
- **Personal Space**: Customizable portfolio pages for users
- **Company Intelligence**: Automated scraping and LLM-powered enrichment of company data
- **RAG Chat**: Interactive chatbot for company discovery
- **Learning Logs**: Track learning progress linked to companies
- **Application Tracking**: Manage job applications with email draft generation

### Tech Stack

**Backend**:
- FastAPI (web framework)
- SQLAlchemy (ORM)
- PostgreSQL (Supabase)
- Pydantic (data validation)
- OpenAI GPT-4 (LLM enrichment)
- Playwright (web scraping)

**Frontend** (Planned):
- Next.js 15
- React
- Tailwind CSS
- Framer Motion

**Infrastructure**:
- Docker & Docker Compose
- PostgreSQL 15

---

## Repository Structure

```
JobHelper/
├── README.md                          # Main project documentation
├── TODO_ENRICHMENT.md                 # Enrichment agent TODO list
├── docker-compose.yml                 # Service orchestration
├── .env                               # Environment variables (not in git)
│
├── backend/                           # FastAPI application
│   ├── main.py                        # All API endpoints (557 lines)
│   ├── models.py                      # SQLAlchemy models (13 models)
│   ├── database.py                    # DB connection & session management
│   ├── scrape_utils.py                # Web scraping utilities
│   ├── requirements.txt               # Python dependencies
│   ├── Dockerfile                     # Backend container config
│   │
│   ├── agents/                        # Data enrichment agents
│   │   ├── __init__.py
│   │   ├── chat_agent.py              # RAG chatbot
│   │   ├── yc_scraper.py              # Y Combinator scraper
│   │   ├── sequoia_scraper.py         # Sequoia Capital scraper
│   │   ├── founder_analysis.py        # Extract founder profiles (LLM)
│   │   ├── business_model_agent.py    # Analyze business models (LLM)
│   │   ├── hiring_analysis.py         # Detect hiring signals (LLM)
│   │   ├── apprenticeship_scorer.py   # Score learning opportunities (LLM)
│   │   ├── careers_discovery.py       # Find careers pages (web scraping)
│   │   ├── enrich_dossiers.py         # Batch runner for all agents
│   │   └── run_scrapers.py            # Run all scrapers sequentially
│   │
│   ├── tests/                         # Pytest test suite
│   │   ├── conftest.py                # Test fixtures & configuration
│   │   └── test_main.py               # API endpoint tests
│   │
│   └── (utility scripts)
│       ├── populate_dummy_data.py     # Generate demo applications
│       ├── populate_demo_profiles.py  # Seed demo users
│       ├── check_user.py              # Query user utility
│       └── update_schema.py           # Schema update scripts
│
└── frontend/                          # Next.js app (CURRENTLY EMPTY)
```

---

## Backend Architecture

### Core Design Principles

1. **Monolithic API**: All endpoints in `main.py` for simplicity
2. **Agent-based Enrichment**: Standalone modules in `/agents` for data processing
3. **Dependency Injection**: FastAPI's `Depends(get_db)` for database sessions
4. **Async-first**: AsyncOpenAI and Playwright for concurrent operations
5. **Type Safety**: Pydantic schemas for request/response validation

### Key Files

| File | Lines | Purpose |
|------|-------|---------|
| `main.py` | 557 | All API endpoints, Pydantic schemas, CORS config |
| `models.py` | 231 | 13 SQLAlchemy ORM models |
| `database.py` | 19 | Database URL, engine, session factory |
| `scrape_utils.py` | ~50 | Portfolio scraping utilities |

### Application Lifecycle

```python
# main.py startup sequence
1. Import all models from models.py
2. Create database tables: Base.metadata.create_all(bind=engine)
3. Initialize FastAPI app
4. Configure CORS middleware (allow localhost:3000)
5. Define Pydantic schemas
6. Define API endpoints
```

### Database Connection

**File**: `backend/database.py`

```python
DATABASE_URL = os.getenv("DATABASE_URL",
    "postgresql://user:password@localhost:5432/founder_platform")

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine)

def get_db():
    """FastAPI dependency for database sessions"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
```

**Usage in endpoints**:
```python
@app.get("/companies")
def get_companies(db: Session = Depends(get_db)):
    return db.query(PortfolioCompany).all()
```

---

## Frontend Architecture

**Current Status**: **EMPTY** - Frontend directory exists but contains no files yet.

**Planned Stack** (from README.md):
- Next.js 15 (App Router)
- React components
- Tailwind CSS for styling
- Framer Motion for animations
- API integration with FastAPI backend at `http://localhost:8000`

**CORS Configuration**: Backend already allows `http://localhost:3000` in `main.py:25-31`.

---

## Development Workflows

### Local Development Setup

**Backend**:
```bash
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

**Frontend** (when implemented):
```bash
cd frontend
npm install
npm run dev  # Runs on http://localhost:3000
```

### Docker Development

```bash
# Start all services
docker-compose up -d

# View logs
docker-compose logs -f backend

# Run agents inside container
docker-compose exec backend python agents/yc_scraper.py

# Stop services
docker-compose down
```

### Database Management

**Create tables**:
```python
# Automatic on app startup in main.py
Base.metadata.create_all(bind=engine)
```

**Manual schema updates**:
```bash
python backend/update_schema.py
```

**Note**: Alembic is in requirements.txt but migrations are not configured yet.

### Running Enrichment Agents

**Individual agents**:
```bash
# From backend directory
python agents/yc_scraper.py
python agents/founder_analysis.py
python agents/business_model_agent.py
```

**Batch enrichment**:
```bash
python agents/enrich_dossiers.py --limit 10 --min-year 2020
```

**In Docker**:
```bash
docker-compose exec backend python agents/enrich_dossiers.py
```

### API Documentation

FastAPI auto-generates interactive docs:
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

---

## Code Conventions

### Naming Conventions

**Files**:
- `snake_case.py` for all Python files
- Descriptive names: `yc_scraper.py`, `apprenticeship_scorer.py`
- Agent pattern: `TASK_agent.py` or `TASK_scraper.py`

**Functions**:
- `snake_case` throughout
- Agent entry point: `run_agent()`
- Async functions: `async def function_name()` (no special prefix)
- Descriptive verbs: `build_company_context()`, `query_companies()`

**Classes**:
- `PascalCase` for SQLAlchemy models: `PortfolioCompany`, `UserLearningLog`
- `PascalCase` for Pydantic schemas: `LearningLogCreate`, `ApplicationUpdate`

**Variables**:
- `snake_case` for all variables
- Database query results: `db_log`, `company_data`
- Single letters acceptable in list comprehensions

### Import Order

```python
# 1. Standard library
import os, sys, json, asyncio
from datetime import datetime
from typing import List, Optional, Dict

# 2. Third-party packages
from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session
from playwright.async_api import async_playwright
from openai import AsyncOpenAI

# 3. Local modules
from database import SessionLocal, engine, get_db
from models import PortfolioCompany, User, Match
from agents import chat_agent
```

### Path Management for Agents

Agents running from different working directories need:
```python
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
```

**Note**: Many agents in `/agents` are missing this! See [Known Issues](#known-issues--todos).

### Error Handling Patterns

**API endpoints** (raise HTTPException):
```python
@app.get("/companies/{company_id}")
def get_company(company_id: int, db: Session = Depends(get_db)):
    company = db.query(PortfolioCompany).filter(PortfolioCompany.id == company_id).first()
    if not company:
        raise HTTPException(status_code=404, detail="Company not found")
    return company
```

**Agents** (graceful degradation):
```python
def run_agent():
    companies = db.query(PortfolioCompany).all()
    for company in companies:
        try:
            result = asyncio.run(analyze_company(company))
            if result:
                # Save to database
        except Exception as e:
            print(f"[{company.name}] Error: {e}")
            continue  # Don't crash the batch
```

**LLM calls** (return None on failure):
```python
try:
    response = await client.chat.completions.create(...)
    return json.loads(response.choices[0].message.content)
except Exception as e:
    print(f"Error analyzing {company_name}: {e}")
    return None
```

### Code Style

- **Indentation**: 4 spaces (Python standard)
- **Line length**: Aim for 100 characters, but not strictly enforced
- **Docstrings**: Used sparingly, mostly for agents and complex functions
- **Type hints**: Used in function signatures with Pydantic/typing module
- **Comments**: Minimal inline comments; code should be self-documenting

---

## Database Schema

### Core Models (13 total)

#### 1. PortfolioCompany
**Purpose**: Main company entity

**Key Fields**:
- `name`, `website_url`, `description`
- `hq_city`, `hq_country`, `founded_year`
- `sector_primary`, `sector_secondary`
- `is_us_company`, `is_claimed` (for recruiter signup)
- `embedding` (JSON) - Vector embedding (planned, not implemented)

**Relationships**:
- `investments` → VCInvestment
- `funding_snapshots` → CompanyFundingSnapshot
- `careers` → CompanyCareers (one-to-one)
- `job_postings` → CompanyJobPosting
- `founder_profile` → FounderProfile (one-to-one)
- `company_insight` → CompanyInsight (one-to-one)
- `hiring_signals` → HiringSignal
- `apprenticeship_score` → ApprenticeshipScore (one-to-one)
- `application` → CompanyApplication (one-to-one)
- `company_users` → CompanyUser
- `matches` → Match

**Location**: `models.py:17-47`

#### 2. User
**Purpose**: Job seeker profiles

**Key Fields**:
- `email` (unique), `name`, `bio`
- `skills` (JSON array), `preferences` (JSON object)
- `embedding` (JSON) - Vector embedding (planned)
- `portfolio_url`, `resume_url`, `scraped_data`
- `custom_content` - Personal page markdown
- `theme` - "modern", "cyberpunk", or "minimalist"

**Relationships**:
- `matches` → Match

**Location**: `models.py:49-68`

#### 3. FounderProfile
**Purpose**: Extracted founder information

**Key Fields**:
- `company_id` (foreign key)
- `founder_names`, `founder_count`
- `role`, `background_summary`
- `thinking_patterns` (JSON) - Mental models extracted by LLM
- `social_links` (JSON) - LinkedIn, Twitter, personal site

**LLM-generated**: Created by `agents/founder_analysis.py`

#### 4. CompanyInsight
**Purpose**: AI-generated business analysis

**Key Fields**:
- `company_id` (foreign key)
- `business_model_analysis`
- `strategy_summary`
- `key_risks`, `moats`

**LLM-generated**: Created by `agents/business_model_agent.py`

#### 5. HiringSignal
**Purpose**: Strategic hiring patterns detected from careers pages

**Key Fields**:
- `company_id` (foreign key)
- `signal_type` - "GTM Expansion", "AI Investment", "Platform Build", etc.
- `description`
- `confidence_score` (0.0 to 1.0)

**LLM-generated**: Created by `agents/hiring_analysis.py`

#### 6. ApprenticeshipScore
**Purpose**: Learning opportunity rating

**Key Fields**:
- `company_id` (foreign key)
- `total_score` (0-100)
- `founder_quality_score` (0-25)
- `growth_stage_score` (0-25)
- `talent_density_score` (0-25)
- `strategic_clarity_score` (0-25)
- `reasoning` (text explanation)

**LLM-generated**: Created by `agents/apprenticeship_scorer.py`

#### 7. CompanyApplication
**Purpose**: User application tracking

**Key Fields**:
- `user_email`, `company_id`
- `status` - "interested", "reached_out", "interviewing", "applied", "rejected", "accepted"
- `notes`, `applied_at`
- `founder_email_draft`, `founder_email_sent_at`

**Workflow**:
```
interested → reached_out → interviewing → applied → rejected/accepted
```

#### 8. Match
**Purpose**: Job seeker to company matches

**Key Fields**:
- `user_id`, `company_id`
- `score` (0-100)
- `reasoning` - Transparency report explaining the match
- `status` - "pending", "accepted", "rejected"

**Current Implementation**: Keyword-based skill overlap (vector embeddings planned)

#### 9-13. Supporting Models

- **VCFirm**: Venture capital firms (Y Combinator, Sequoia, etc.)
- **VCInvestment**: Company-to-VC relationships
- **CompanyFundingSnapshot**: Funding history
- **CompanyCareers**: Careers page URLs and status
- **CompanyJobPosting**: Individual job listings (not implemented yet)
- **UserLearningLog**: Learning progress tracking

### Database Relationships

**One-to-Many**:
- PortfolioCompany → HiringSignal
- PortfolioCompany → VCInvestment
- VCFirm → VCInvestment

**One-to-One**:
- PortfolioCompany → FounderProfile
- PortfolioCompany → CompanyInsight
- PortfolioCompany → ApprenticeshipScore
- PortfolioCompany → CompanyCareers
- PortfolioCompany → CompanyApplication (per user)

**Many-to-Many** (through Match):
- User ↔ PortfolioCompany

---

## API Patterns

### Dependency Injection

All endpoints use `Depends(get_db)` for automatic session management:

```python
@app.post("/companies")
def create_company(company: CompanyCreate, db: Session = Depends(get_db)):
    # db is automatically injected
    # db.close() is automatically called after the request
    return db.add(company)
```

### Query Building with Filters

**Pattern**: Start with base query, chain filters conditionally

```python
@app.get("/companies")
def get_companies(
    db: Session = Depends(get_db),
    vc_firm: Optional[str] = Query(None),
    min_founded_year: Optional[int] = Query(None)
):
    query = db.query(PortfolioCompany)

    if vc_firm:
        query = query.join(VCInvestment).join(VCFirm).filter(VCFirm.slug == vc_firm)

    if min_founded_year:
        query = query.filter(PortfolioCompany.founded_year >= min_founded_year)

    return query.all()
```

### Upsert Pattern

**Pattern**: Check if exists, update or create

```python
@app.post("/users/profile")
def create_or_update_profile(profile: UserCreate, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == profile.email).first()

    if user:
        # Update existing
        user.name = profile.name
        user.bio = profile.bio
    else:
        # Create new
        user = User(**profile.dict())
        db.add(user)

    db.commit()
    db.refresh(user)
    return user
```

### LLM Integration Pattern

**Pattern**: Async OpenAI with JSON response format

```python
from openai import AsyncOpenAI
import json

client = AsyncOpenAI(api_key=os.getenv("OPENAI_API_KEY"))

async def analyze_company(company_data: str):
    response = await client.chat.completions.create(
        model="gpt-4o",
        messages=[{"role": "user", "content": f"Analyze: {company_data}"}],
        response_format={"type": "json_object"}
    )
    return json.loads(response.choices[0].message.content)

# In endpoint
@app.post("/analyze/{company_id}")
async def analyze_endpoint(company_id: int, db: Session = Depends(get_db)):
    company = db.query(PortfolioCompany).get(company_id)
    result = await analyze_company(company.description)
    return result
```

### File Upload Pattern

**Pattern**: Save with email prefix for user identification

```python
from fastapi import UploadFile
import shutil

@app.post("/users/upload-resume")
async def upload_resume(email: str, file: UploadFile):
    upload_dir = "uploads"
    os.makedirs(upload_dir, exist_ok=True)

    filename = f"{email}_{file.filename}"
    filepath = os.path.join(upload_dir, filename)

    with open(filepath, "wb") as f:
        shutil.copyfileobj(file.file, f)

    return {"filename": filename, "path": filepath}
```

---

## Agent System

### Agent Architecture

**Purpose**: Standalone Python scripts for data enrichment

**Pattern**:
```python
# agents/example_agent.py
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database import SessionLocal
from models import PortfolioCompany
import asyncio
from openai import AsyncOpenAI

client = AsyncOpenAI(api_key=os.getenv("OPENAI_API_KEY"))

async def process_company(company):
    """Process a single company"""
    # LLM call or web scraping
    result = await client.chat.completions.create(...)
    return result

def run_agent():
    """Main entry point for batch processing"""
    db = SessionLocal()
    companies = db.query(PortfolioCompany).all()

    for company in companies:
        try:
            result = asyncio.run(process_company(company))
            # Save result to database
            db.commit()
        except Exception as e:
            print(f"[{company.name}] Error: {e}")
            continue

    db.close()

if __name__ == "__main__":
    run_agent()
```

### Available Agents

#### Scraper Agents

**1. YC Scraper** (`yc_scraper.py`)
- Scrapes Y Combinator companies using Playwright
- Extracts: name, description, batch (W24 → 2024), sector, website
- Creates VCFirm and VCInvestment records
- **Runtime**: ~5 minutes for all batches

**2. Sequoia Scraper** (`sequoia_scraper.py`)
- Scrapes Sequoia Capital portfolio
- Extracts: name, description, sector, location, website
- **Runtime**: ~3 minutes

#### Enrichment Agents (LLM-powered)

**3. Careers Discovery** (`careers_discovery.py`)
- Finds careers page URLs automatically
- Strategy: Visit Sequoia profile → extract real website → search for "Careers" links
- Fallback: Try `/careers` and `/jobs` paths
- **Runtime**: ~30-60 minutes for 262 companies

**4. Founder Analysis** (`founder_analysis.py`)
- Extracts founder names, backgrounds, thinking patterns
- Searches LinkedIn for founder profiles
- **Cost**: ~$0.15 per company (GPT-4)
- **Runtime**: ~30-60 minutes

**5. Business Model Agent** (`business_model_agent.py`)
- Analyzes business model, strategy, risks, moats
- **Cost**: ~$0.10 per company
- **Runtime**: ~30-60 minutes

**6. Hiring Analysis** (`hiring_analysis.py`)
- Detects hiring signals from careers pages
- Signal types: GTM Expansion, AI Investment, Platform Build, etc.
- **Cost**: ~$0.10 per company
- **Runtime**: ~20-40 minutes

**7. Apprenticeship Scorer** (`apprenticeship_scorer.py`)
- Calculates learning opportunity score (0-100)
- Criteria: founder quality, growth stage, talent density, strategic clarity
- **Cost**: ~$0.08 per company
- **Runtime**: ~10-20 minutes

### Batch Runner

**File**: `agents/enrich_dossiers.py`

**Usage**:
```bash
python agents/enrich_dossiers.py --limit 10 --min-year 2020 --max-year 2024
```

**Features**:
- Argument parsing for filtering
- User confirmation before running (API cost warning)
- Sequential execution of 5 agents
- Error handling per agent (one failure doesn't stop others)
- Progress printing

**Total Cost**: ~$50-100 for 262 companies

---

## Testing

### Test Framework

**Pytest** with FastAPI `TestClient`

**Configuration**: `tests/conftest.py`

**Pattern**: In-memory SQLite database for test isolation

```python
import pytest
from sqlalchemy import create_engine
from fastapi.testclient import TestClient
from main import app, get_db

SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"

@pytest.fixture(scope="function")
def db():
    """Fresh database for each test"""
    engine = create_engine(SQLALCHEMY_DATABASE_URL)
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)

@pytest.fixture(scope="function")
def client(db):
    """TestClient with dependency override"""
    app.dependency_overrides[get_db] = lambda: db
    yield TestClient(app)
    del app.dependency_overrides[get_db]
```

### Running Tests

```bash
cd backend
pytest                    # Run all tests
pytest -v                 # Verbose output
pytest tests/test_main.py # Specific file
```

### Test Examples

**File**: `tests/test_main.py`

```python
def test_create_user_profile(client):
    """Test user profile creation"""
    response = client.post("/users/profile", json={
        "email": "test@example.com",
        "name": "Test User",
        "bio": "Software engineer",
        "skills": ["Python", "React"],
        "preferences": {"remote": True}
    })
    assert response.status_code == 200
    assert response.json()["email"] == "test@example.com"

def test_generate_matches(client, db):
    """Test match generation"""
    # Setup: Create user and company
    user = User(email="test@example.com", skills=["Python"])
    company = PortfolioCompany(name="Test Co", description="Python shop")
    db.add_all([user, company])
    db.commit()

    # Generate matches
    response = client.post("/matches/generate?user_email=test@example.com")
    assert response.status_code == 200

    # Verify match created
    matches = client.get("/matches?user_email=test@example.com")
    assert len(matches.json()) > 0
```

**Coverage**:
- 8 test functions covering main endpoints
- User profile creation
- Company signup
- Personal space updates
- Match generation with transparency
- Application tracking

---

## Common Tasks

### Adding a New API Endpoint

**File**: `backend/main.py`

1. **Define Pydantic schema** (if needed):
```python
class NewFeatureCreate(BaseModel):
    field1: str
    field2: Optional[int] = None
```

2. **Add endpoint**:
```python
@app.post("/new-feature")
def create_feature(data: NewFeatureCreate, db: Session = Depends(get_db)):
    # Implementation
    return {"status": "success"}
```

3. **Test in Swagger**: Visit `http://localhost:8000/docs`

### Adding a New Database Model

**File**: `backend/models.py`

1. **Define model**:
```python
class NewModel(Base):
    __tablename__ = "new_model"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, index=True)
    company_id = Column(Integer, ForeignKey("portfolio_company.id"))
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    company = relationship("PortfolioCompany", back_populates="new_models")
```

2. **Add relationship to PortfolioCompany**:
```python
class PortfolioCompany(Base):
    # ... existing fields ...
    new_models = relationship("NewModel", back_populates="company")
```

3. **Restart app** (tables auto-created):
```bash
uvicorn main:app --reload
```

### Creating a New Enrichment Agent

**File**: `backend/agents/new_agent.py`

```python
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database import SessionLocal
from models import PortfolioCompany
import asyncio
from openai import AsyncOpenAI

client = AsyncOpenAI(api_key=os.getenv("OPENAI_API_KEY"))

async def analyze_company(company):
    """Your LLM analysis logic"""
    prompt = f"Analyze {company.name}: {company.description}"

    response = await client.chat.completions.create(
        model="gpt-4o",
        messages=[{"role": "user", "content": prompt}],
        response_format={"type": "json_object"}
    )

    return json.loads(response.choices[0].message.content)

def run_agent():
    """Main entry point"""
    db = SessionLocal()
    companies = db.query(PortfolioCompany).all()

    print(f"Processing {len(companies)} companies...")

    for i, company in enumerate(companies, 1):
        try:
            print(f"[{i}/{len(companies)}] {company.name}")
            result = asyncio.run(analyze_company(company))

            # Save result to database
            # db.add(YourModel(**result))
            db.commit()

        except Exception as e:
            print(f"  ERROR: {e}")
            continue

    db.close()
    print("Done!")

if __name__ == "__main__":
    run_agent()
```

### Adding Environment Variables

**File**: `.env` (not in git)

```bash
# Add new variable
NEW_API_KEY=your_key_here
```

**Usage in code**:
```python
import os
api_key = os.getenv("NEW_API_KEY")
```

**Docker Compose**: Update `docker-compose.yml`
```yaml
services:
  backend:
    environment:
      NEW_API_KEY: ${NEW_API_KEY}
```

---

## Known Issues & TODOs

### Critical Issues

1. **Import Path Fixes Needed** ⚠️
   - **Files affected**: All agents in `backend/agents/` except `chat_agent.py`
   - **Problem**: Missing `sys.path.insert()` causes imports to fail when running from Docker
   - **Fix**: Add to top of each agent file:
     ```python
     import sys, os
     sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
     ```
   - **Affected files**: `careers_discovery.py`, `founder_analysis.py`, `hiring_analysis.py`, `business_model_agent.py`, `apprenticeship_scorer.py`

2. **Frontend Not Implemented** 📋
   - `/frontend` directory is empty
   - Backend CORS already configured for localhost:3000
   - Next.js 15 + React + Tailwind planned

3. **Vector Embeddings Planned But Not Implemented** 🔮
   - `User.embedding` and `PortfolioCompany.embedding` fields exist (JSON type)
   - Currently unused
   - Matching is keyword-based, not semantic
   - TODO: Implement OpenAI embeddings + cosine similarity

4. **Database Migrations Not Configured** 🗂️
   - Alembic in requirements.txt but no `alembic/` directory
   - Schema changes require manual `update_schema.py` scripts
   - TODO: Set up Alembic properly

### Feature TODOs

**From TODO_ENRICHMENT.md**:
- [ ] Enrich company dossiers (262 companies pending)
  - [ ] Run careers discovery agent
  - [ ] Run founder analysis agent
  - [ ] Run hiring analysis agent
  - [ ] Run business model agent
  - [ ] Run apprenticeship scorer
- [ ] Estimated cost: $50-100 (GPT-4 API calls)
- [ ] Estimated time: 2-4 hours

**Other TODOs**:
- [ ] Implement vector embeddings for semantic matching
- [ ] Add job posting scraper
- [ ] Build Next.js frontend
- [ ] Add user authentication (currently email-based identification only)
- [ ] Add email sending functionality (drafts generated but not sent)
- [ ] Implement pagination for large result sets
- [ ] Add rate limiting for API endpoints
- [ ] Set up CI/CD pipeline

---

## AI Assistant Guidelines

### General Principles

1. **Read Before Modifying**: Always read files before making changes
2. **Maintain Patterns**: Follow existing code conventions and patterns
3. **Test After Changes**: Run tests or test in Swagger UI after modifications
4. **Use Type Hints**: Add type hints to new functions
5. **Handle Errors Gracefully**: Use try-except in agents, HTTPException in endpoints

### When Working on Backend

**Adding Endpoints**:
- Add to `main.py` (monolithic design)
- Define Pydantic schemas inline
- Use `Depends(get_db)` for database access
- Raise `HTTPException` for errors
- Test in `/docs` before committing

**Modifying Models**:
- Update `models.py`
- Consider relationships (add back_populates to both sides)
- Restart app to auto-create tables
- Consider data migration if production

**Creating Agents**:
- Follow the agent pattern (see [Agent System](#agent-system))
- Add path fix at top of file
- Use AsyncOpenAI for LLM calls
- Print progress for long-running operations
- Return `None` on errors, don't crash

### When Working on Frontend (Future)

**Not yet implemented** - Follow these guidelines when building:

1. Use Next.js 15 App Router (not Pages Router)
2. API base URL: `http://localhost:8000`
3. Use Tailwind CSS for styling (no custom CSS files)
4. Framer Motion for animations (use sparingly)
5. TypeScript recommended for type safety
6. Match API response types with Pydantic schemas

### Common Pitfalls

❌ **Don't**:
- Modify multiple files for simple changes (backend is monolithic)
- Skip reading files before editing
- Add excessive error handling (trust internal code)
- Create new files when editing existing ones works
- Use `grep` or `find` in bash when Read/Glob tools exist

✅ **Do**:
- Use FastAPI dependency injection
- Follow existing naming conventions
- Add tests for new endpoints
- Use async/await for I/O operations
- Check Swagger docs after API changes

### Environment-Specific Notes

**Local Development**:
- Use `uvicorn main:app --reload` for hot reloading
- PostgreSQL must be running (or use Docker Compose)
- Set `OPENAI_API_KEY` in `.env` for agents

**Docker Development**:
- Use `docker-compose up` to start all services
- Database data persists in `postgres_data` volume
- Code changes in `backend/` hot-reload in container
- Run agents with `docker-compose exec backend python agents/...`

### Cost Awareness

**LLM API Costs**:
- GPT-4o: ~$0.10-0.15 per company enrichment
- Full enrichment of 262 companies: ~$50-100
- Always test on 1-5 companies before batch processing
- Use `--limit` flag in `enrich_dossiers.py`

**Best Practices**:
- Start with `--limit 1` to test
- Use filters (`--min-year`, `--max-year`) to reduce scope
- Confirm before running batch operations

### File Reference Format

When discussing code, reference files with line numbers:
- ✅ "The endpoint is defined in `main.py:56-100`"
- ✅ "See the model in `models.py:17-47`"
- ✅ "Error handling pattern in `chat_agent.py:128-156`"

This helps with navigation and context.

---

## Quick Reference

### Essential Commands

```bash
# Backend
cd backend && uvicorn main:app --reload --port 8000

# Docker
docker-compose up -d
docker-compose logs -f backend
docker-compose down

# Tests
cd backend && pytest -v

# Agents
python agents/yc_scraper.py
python agents/enrich_dossiers.py --limit 5

# Database
psql -h localhost -U user -d founder_platform
```

### API Endpoints (Key Routes)

```
GET  /                          # Health check
GET  /companies                 # List companies (with filters)
GET  /companies/{id}            # Company dossier
POST /chat                      # RAG chatbot
POST /users/profile             # Create/update user
POST /companies/signup          # Company recruiter signup
POST /matches/generate          # Generate matches
GET  /matches                   # Get user matches
POST /companies/{id}/application # Track application
```

### Environment Variables

```bash
DATABASE_URL=postgresql://user:password@localhost:5432/founder_platform
OPENAI_API_KEY=sk-proj-...
```

### Key File Locations

```
backend/main.py              # All API endpoints
backend/models.py            # Database models
backend/database.py          # DB connection
backend/agents/              # Enrichment agents
backend/tests/               # Test suite
docker-compose.yml           # Service orchestration
.env                         # Environment variables (not in git)
```

---

**End of CLAUDE.md** - Last updated: December 5, 2025
