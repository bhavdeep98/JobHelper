from fastapi import FastAPI, Depends, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from typing import List, Optional
from database import get_db, engine
from models import Base, PortfolioCompany, VCFirm, FounderProfile, CompanyInsight, HiringSignal, ApprenticeshipScore, UserLearningLog, CompanyFundingSnapshot, VCInvestment, CompanyApplication, User, CompanyUser, Match

# Create tables
Base.metadata.create_all(bind=engine)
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

# ============= APPLICATION MANAGEMENT ENDPOINTS =============

class ApplicationCreate(BaseModel):
    status: Optional[str] = "interested"
    notes: Optional[str] = None

class ApplicationUpdate(BaseModel):
    status: Optional[str] = None
    notes: Optional[str] = None
    founder_email_draft: Optional[str] = None
    founder_email_sent_at: Optional[str] = None

class EmailGenerateRequest(BaseModel):
    your_background: str
    why_interested: str

@app.post("/companies/{company_id}/application")
def create_or_update_application(
    company_id: int,
    data: ApplicationUpdate,
    db: Session = Depends(get_db)
):
    """Create or update application for a company"""
    company = db.query(PortfolioCompany).filter(PortfolioCompany.id == company_id).first()
    if not company:
        raise HTTPException(status_code=404, detail="Company not found")
    
    # Get or create application
    application = db.query(CompanyApplication).filter(CompanyApplication.company_id == company_id).first()
    if not application:
        application = CompanyApplication(company_id=company_id)
        db.add(application)
    
    # Update fields
    if data.status:
        application.status = data.status
    if data.notes is not None:
        application.notes = data.notes
    if data.founder_email_draft is not None:
        application.founder_email_draft = data.founder_email_draft
    if data.founder_email_sent_at is not None:
        from datetime import datetime
        application.founder_email_sent_at = datetime.fromisoformat(data.founder_email_sent_at)
    
    db.commit()
    db.refresh(application)
    
    return {
        "id": application.id,
        "company_id": application.company_id,
        "status": application.status,
        "notes": application.notes,
        "founder_email_draft": application.founder_email_draft,
        "founder_email_sent_at": application.founder_email_sent_at.isoformat() if application.founder_email_sent_at else None,
        "created_at": application.created_at.isoformat() if application.created_at else None
    }

@app.get("/companies/{company_id}/application")
def get_application(company_id: int, db: Session = Depends(get_db)):
    """Get application for a company"""
    application = db.query(CompanyApplication).filter(CompanyApplication.company_id == company_id).first()
    if not application:
        return None
    
    return {
        "id": application.id,
        "company_id": application.company_id,
        "status": application.status,
        "notes": application.notes,
        "founder_email_draft": application.founder_email_draft,
        "founder_email_sent_at": application.founder_email_sent_at.isoformat() if application.founder_email_sent_at else None,
        "created_at": application.created_at.isoformat() if application.created_at else None
    }

@app.post("/companies/{company_id}/generate-founder-email")
async def generate_founder_email(
    company_id: int,
    request: EmailGenerateRequest,
    db: Session = Depends(get_db)
):
    """Generate personalized email to company founders using GPT-4"""
    import os
    from openai import AsyncOpenAI
    
    # Get company details
    company = db.query(PortfolioCompany).filter(PortfolioCompany.id == company_id).first()
    if not company:
        raise HTTPException(status_code=404, detail="Company not found")
    
    # Get VC firms
    vc_firms = [inv.vc_firm.name for inv in company.investments if inv.vc_firm]
    
    # Build context
    context = f"""
Company: {company.name}
Founded: {company.founded_year or "Unknown"}
Sector: {company.sector_primary or "N/A"}
Description: {company.description or "N/A"}
VC Backing: {", ".join(vc_firms) if vc_firms else "N/A"}
"""
    
    if company.founder_profile:
        context += f"\nFounder: {company.founder_profile.founder_name or 'Unknown'}"
        if company.founder_profile.background_summary:
            context += f"\nFounder Background: {company.founder_profile.background_summary}"
    
    # Generate email with GPT-4
    client = AsyncOpenAI(api_key=os.getenv("OPENAI_API_KEY"))
    
    prompt = f"""Generate a professional cold email to the founder(s) of {company.name}.

Company Context:
{context}

Sender's Background:
{request.your_background}

Why They're Interested:
{request.why_interested}

Generate a concise, personalized email (max 200 words) that:
1. Shows you've researched the company
2. Highlights relevant skills/experience  
3. Expresses genuine interest
4. Includes clear call-to-action
5. Professional but not overly formal

Return ONLY the email body, no subject line or signature."""

    response = await client.chat.completions.create(
        model="gpt-4",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.7,
        max_tokens=400
    )
    
    email_draft = response.choices[0].message.content
    
    # Save draft to application
    application = db.query(CompanyApplication).filter(CompanyApplication.company_id == company_id).first()
    if not application:
        application = CompanyApplication(company_id=company_id)
        db.add(application)
    
    application.founder_email_draft = email_draft
    db.commit()
    
    return {
        "email_draft": email_draft,
        "company_name": company.name,
        "founder_name": company.founder_profile.founder_name if company.founder_profile else None
    }

@app.get("/applications")
def get_all_applications(db: Session = Depends(get_db)):
    """Get all user's applications"""
    applications = db.query(CompanyApplication).all()
    
    return [
        {
            "id": app.id,
            "company_id": app.company_id,
            "company_name": app.company.name,
            "status": app.status,
            "notes": app.notes,
            "has_email_draft": bool(app.founder_email_draft),
            "email_sent": bool(app.founder_email_sent_at),
            "created_at": app.created_at.isoformat() if app.created_at else None
        }
        for app in applications
    ]

# ============= PERSONAL SPACE ENDPOINTS =============
from fastapi import UploadFile, File
from scrape_utils import scrape_portfolio
import shutil
import os

class SpaceUpdate(BaseModel):
    email: str
    portfolio_url: Optional[str] = None
    custom_content: Optional[str] = None
    theme: Optional[str] = None

@app.post("/users/space/update")
def update_user_space(data: SpaceUpdate, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == data.email).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    if data.portfolio_url is not None:
        user.portfolio_url = data.portfolio_url
    if data.custom_content is not None:
        user.custom_content = data.custom_content
    if data.theme is not None:
        user.theme = data.theme
        
    db.commit()
    return {"status": "success", "message": "Space updated"}

@app.post("/users/upload-resume")
async def upload_resume(email: str, file: UploadFile = File(...), db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == email).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
        
    # Create uploads dir
    os.makedirs("uploads", exist_ok=True)
    
    file_location = f"uploads/{email}_{file.filename}"
    with open(file_location, "wb+") as file_object:
        shutil.copyfileobj(file.file, file_object)
        
    user.resume_url = file_location
    db.commit()
    
    return {"status": "success", "file_path": file_location}

@app.post("/users/scrape-portfolio")
def trigger_scrape(email: str, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == email).first()
    if not user or not user.portfolio_url:
        raise HTTPException(status_code=400, detail="User or portfolio URL not found")
        
    result = scrape_portfolio(user.portfolio_url)
    
    if "error" in result:
        return {"status": "error", "message": result["error"]}
        
    user.scraped_data = result["content"]
    db.commit()
    
    return {"status": "success", "preview": result["content"][:200]}

@app.get("/users/public/{email}")
def get_public_space(email: str, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == email).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
        
    return {
        "name": user.name,
        "bio": user.bio,
        "skills": user.skills,
        "portfolio_url": user.portfolio_url,
        "resume_url": user.resume_url,
        "custom_content": user.custom_content,
        "theme": user.theme
    }

# ============= MATCHING PLATFORM ENDPOINTS =============

class UserCreate(BaseModel):
    email: str
    name: str
    bio: str
    skills: List[str]
    preferences: dict = {}

class CompanySignup(BaseModel):
    name: str
    description: str
    website_url: str
    email: str # Recruiter email

@app.post("/users/profile")
def create_user_profile(user: UserCreate, db: Session = Depends(get_db)):
    """Create or update a job seeker profile"""
    db_user = db.query(User).filter(User.email == user.email).first()
    if not db_user:
        db_user = User(
            email=user.email,
            name=user.name,
            bio=user.bio,
            skills=user.skills,
            preferences=user.preferences
        )
        db.add(db_user)
    else:
        db_user.name = user.name
        db_user.bio = user.bio
        db_user.skills = user.skills
        db_user.preferences = user.preferences
    
    # TODO: Generate embedding for bio/skills here
    # db_user.embedding = generate_embedding(user.bio + " " + " ".join(user.skills))
    
    db.commit()
    db.refresh(db_user)
    return db_user

@app.post("/companies/signup")
def company_signup(data: CompanySignup, db: Session = Depends(get_db)):
    """Sign up a new company or claim an existing one"""
    # Check if company exists by name or website
    company = db.query(PortfolioCompany).filter(
        (PortfolioCompany.name == data.name) | (PortfolioCompany.website_url == data.website_url)
    ).first()
    
    if not company:
        company = PortfolioCompany(
            name=data.name,
            description=data.description,
            website_url=data.website_url,
            is_claimed=True
        )
        db.add(company)
        db.commit() # Commit to get ID
        db.refresh(company)
    else:
        if not company.is_claimed:
            company.is_claimed = True
            company.description = data.description # Update description
        else:
            # Already claimed, maybe check auth? For now just allow adding user
            pass
            
    # Create Company User
    user = db.query(CompanyUser).filter(CompanyUser.email == data.email).first()
    if not user:
        user = CompanyUser(email=data.email, company_id=company.id)
        db.add(user)
        db.commit()
    
    return {"status": "success", "company_id": company.id, "message": "Company signed up/claimed successfully"}

@app.post("/matches/generate")
def generate_matches(user_email: str, db: Session = Depends(get_db)):
    """
    Trigger matching algorithm for a user.
    This is a simplified version. In production, this would use vector search.
    """
    user = db.query(User).filter(User.email == user_email).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
        
    # Simple keyword matching for now (Transparency: "Keyword Overlap")
    companies = db.query(PortfolioCompany).all()
    matches = []
    
    for company in companies:
        score = 0
        reasons = []
        
        # 1. Skill/Keyword overlap
        if company.description:
            desc_lower = company.description.lower()
            for skill in user.skills:
                if skill.lower() in desc_lower:
                    score += 10
                    reasons.append(f"Matches skill: {skill}")
        
        # 2. Preferences (e.g. Remote) - Mock logic
        # if user.preferences.get("remote") and "remote" in desc_lower:
        #     score += 20
        #     reasons.append("Remote friendly")
            
        if score > 0:
            # Check if match exists
            existing_match = db.query(Match).filter(
                Match.user_id == user.id, Match.company_id == company.id
            ).first()
            
            if not existing_match:
                match = Match(
                    user_id=user.id,
                    company_id=company.id,
                    score=min(score, 100), # Cap at 100
                    reasoning="; ".join(reasons),
                    status="pending"
                )
                db.add(match)
            else:
                existing_match.score = min(score, 100)
                existing_match.reasoning = "; ".join(reasons)
                
    db.commit()
    return {"status": "success", "message": "Matches generated"}

@app.get("/matches")
def get_matches(user_email: str, db: Session = Depends(get_db)):
    """Get matches for a user with transparency report"""
    user = db.query(User).filter(User.email == user_email).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
        
    matches = db.query(Match).filter(Match.user_id == user.id).order_by(Match.score.desc()).all()
    
    return [
        {
            "company_name": m.company.name,
            "website": m.company.website_url,
            "score": m.score,
            "reasoning": m.reasoning, # Transparency Report
            "status": m.status
        }
        for m in matches
    ]
