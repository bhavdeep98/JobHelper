# JobHelper

JobHelper is a comprehensive platform designed to bridge the gap between job seekers and companies using intelligent matching and automated tools. It features a modern Next.js frontend and a robust FastAPI backend.

## Features

- **Matching Platform**: Intelligent matching between job seekers and companies based on skills, bio, and preferences.
- **Personal Space**: Customizable profiles for users to showcase their portfolio, resume, and skills.
- **Company Intelligence**: Automated scraping and enrichment of company data to provide deep insights.
- **Learning Logs**: Track your learning progress and link it to potential employers.
- **Chat Interface**: Interact with the platform to ask questions about companies and jobs.

## Tech Stack

- **Frontend**: Next.js 15, React, Tailwind CSS, Framer Motion
- **Backend**: FastAPI, SQLAlchemy, PostgreSQL (Supabase), Pydantic
- **Database**: PostgreSQL
- **AI/ML**: Vector embeddings for semantic matching (planned)

## Getting Started

### Prerequisites

- Node.js (v18+)
- Python (v3.10+)
- PostgreSQL database

### Backend Setup

1. Navigate to the backend directory:
   ```bash
   cd backend
   ```
2. Create and activate a virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Run the server:
   ```bash
   uvicorn main:app --reload --port 8000
   ```
   The API documentation will be available at `http://localhost:8000/docs`.

### Frontend Setup

1. Navigate to the frontend directory:
   ```bash
   cd frontend
   ```
2. Install dependencies:
   ```bash
   npm install
   ```
3. Run the development server:
   ```bash
   npm run dev
   ```
   Open [http://localhost:3000](http://localhost:3000) with your browser to see the result.

## Project Structure

- `frontend/`: Next.js application source code.
- `backend/`: FastAPI application source code, including models and API endpoints.

## Documentation

- `docs/ARCHITECTURE.md`: High-level system view with visualizations of core flows.
- `docs/LOW_LEVEL_DESIGN.md`: Module-level wiring, data access patterns, and model relationships.
- `docs/USER_SCENARIOS.md`: Narrative end-to-end user journeys.
- `docs/USE_CASES.md`: Tabular overview of supported use cases and the subsystems they touch.
