from fastapi import FastAPI, Depends, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from typing import List, Optional
from database import get_db
from models import PortfolioCompany, VCFirm, FounderProfile, CompanyInsight, HiringSignal, ApprenticeshipScore, UserLearningLog, CompanyFundingSnapshot, VCInvestment
from pydantic import BaseModel

class LearningLogCreate(BaseModel):
    company_id: int
    title: str
    content: str
    tags: Optional[List[str]] = []

class ChatRequest(BaseModel):
    question: str
    filters: Optional[dict] = None

app = FastAPI()

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"], # Next.js frontend
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.post("/learning-logs")
def create_learning_log(log: LearningLogCreate, db: Session = Depends(get_db)):
    db_log = UserLearningLog(
        company_id=log.company_id,
        title=log.title,
        content=log.content,
        tags=log.tags
    )
    db.add(db_log)
    db.commit()
    db.refresh(db_log)
    return db_log

@app.get("/learning-logs")
def get_learning_logs(db: Session = Depends(get_db)):
    return db.query(UserLearningLog).order_by(UserLearningLog.created_at.desc()).all()



@app.get("/")
def read_root():
    return {"status": "ok", "message": "Founder Development Platform API"}

@app.get("/companies")
def get_companies(
    db: Session = Depends(get_db),
    stage: Optional[str] = Query(None, description="Filter by funding stage"),
    min_founded_year: Optional[int] = Query(None, description="Minimum founded year"),
    max_founded_year: Optional[int] = Query(None, description="Maximum founded year"),
    vc_firm: Optional[str] = Query(None, description="Filter by VC firm slug (e.g., 'yc', 'sequoia')"),
    sort_by: str = Query("score", description="Sort by: score, founded_year, funding_date")
):
    """
    Get list of all companies with summary data.
    Supports filtering by stage, founded year, VC firm, and sorting.
    """
    query = db.query(PortfolioCompany)
    
    # Apply VC firm filter
    if vc_firm:
        query = query.join(VCInvestment).join(VCFirm).filter(VCFirm.slug == vc_firm)
    
    # Apply founded year filters
    if min_founded_year:
        query = query.filter(PortfolioCompany.founded_year >= min_founded_year)
    if max_founded_year:
        query = query.filter(PortfolioCompany.founded_year <= max_founded_year)
    
    companies = query.all()
    results = []
    
    for c in companies:
        # Get latest funding snapshot
        latest_funding = db.query(CompanyFundingSnapshot)\
            .filter(CompanyFundingSnapshot.company_id == c.id)\
            .order_by(CompanyFundingSnapshot.latest_round_date.desc())\
            .first()
        
        latest_stage = latest_funding.latest_round_type if latest_funding else None
        latest_date = latest_funding.latest_round_date if latest_funding else None
        
        # Apply stage filter
        if stage and latest_stage != stage:
            continue
            
        results.append({
            "id": c.id,
            "name": c.name,
            "description": c.description,
            "website_url": c.website_url,
            "logo_url": None,
            "apprenticeship_score": c.apprenticeship_score.score if c.apprenticeship_score else None,
            "hiring_signal_count": len(c.hiring_signals),
            "founded_year": c.founded_year,
            "latest_funding_stage": latest_stage,
            "latest_funding_date": latest_date.isoformat() if latest_date else None
        })
    
    # Sort results
    if sort_by == "founded_year":
        results.sort(key=lambda x: x["founded_year"] or 0, reverse=True)
    elif sort_by == "funding_date":
        results.sort(key=lambda x: x["latest_funding_date"] or "", reverse=True)
    else:  # default: score
        results.sort(key=lambda x: x["apprenticeship_score"] or 0, reverse=True)
    
    return results

@app.get("/companies/{company_id}")
def get_company_dossier(company_id: int, db: Session = Depends(get_db)):
    """
    Get full dossier for a specific company.
    """
    company = db.query(PortfolioCompany).filter(PortfolioCompany.id == company_id).first()
    if not company:
        raise HTTPException(status_code=404, detail="Company not found")
    
    return {
        "id": company.id,
        "name": company.name,
        "description": company.description,
        "website_url": company.website_url,
        "sequoia_url": None, # Extract from desc if needed
        "founder_profile": company.founder_profile,
        "company_insight": company.company_insight,
        "hiring_signals": company.hiring_signals,
        "apprenticeship_score": company.apprenticeship_score,
        "careers_url": company.careers.careers_url if company.careers else None
    }


@app.post("/chat")
def chat(request: ChatRequest, db: Session = Depends(get_db)):
    """
    RAG-powered chat endpoint for answering questions about companies.
    """
    from agents.chat_agent import answer_question
    
    result = answer_question(
        question=request.question,
        db=db,
        filters=request.filters
    )
    
    return result
