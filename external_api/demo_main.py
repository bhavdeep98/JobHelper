#!/usr/bin/env python3
"""
JobHelper External API - Demo Version

This is a demo version that works without database dependencies
for showcasing the API interface and documentation.
"""

from fastapi import FastAPI, HTTPException, Depends, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
import json
import time
from datetime import datetime
import uuid

# Initialize FastAPI app
app = FastAPI(
    title="JobHelper External API",
    description="Intelligent job matching API for third-party applications",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify actual origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Security
security = HTTPBearer()

# Demo data
DEMO_API_KEYS = {
    "demo-key-123": {"client_name": "Demo Client", "tier": "standard"},
    "test-key-456": {"client_name": "Test Client", "tier": "premium"}
}

DEMO_COMPANIES = [
    {
        "id": 1,
        "name": "TechStart AI",
        "description": "Series A AI startup building machine learning platforms with Python and React",
        "sector_primary": "Artificial Intelligence",
        "funding_stage": "series-a",
        "hq_city": "San Francisco",
        "hq_country": "USA",
        "remote_friendly": True,
        "company_size": "51-100",
        "website": "https://techstart-ai.com",
        "logo_url": "https://techstart-ai.com/logo.png"
    },
    {
        "id": 2,
        "name": "FinTech Innovations",
        "description": "Series B fintech company building React-based trading platform with TypeScript",
        "sector_primary": "Financial Technology",
        "funding_stage": "series-b",
        "hq_city": "New York",
        "hq_country": "USA",
        "remote_friendly": True,
        "company_size": "101-250",
        "website": "https://fintech-innovations.com",
        "logo_url": "https://fintech-innovations.com/logo.png"
    },
    {
        "id": 3,
        "name": "HealthTech Solutions",
        "description": "Series A healthtech startup building patient management systems with Node.js and Python",
        "sector_primary": "Healthcare Technology",
        "funding_stage": "series-a",
        "hq_city": "Austin",
        "hq_country": "USA",
        "remote_friendly": True,
        "company_size": "26-50",
        "website": "https://healthtech-solutions.com",
        "logo_url": "https://healthtech-solutions.com/logo.png"
    }
]

# Pydantic models
class Skill(BaseModel):
    name: str
    level: str  # beginner, intermediate, advanced, expert
    years_experience: Optional[float] = None

class Experience(BaseModel):
    title: str
    company: str
    duration: str
    description: Optional[str] = None
    technologies: Optional[List[str]] = None
    achievements: Optional[List[str]] = None

class Education(BaseModel):
    degree: Optional[str] = None
    institution: Optional[str] = None
    year: Optional[int] = None
    field: Optional[str] = None

class SalaryRange(BaseModel):
    min: Optional[float] = None
    max: Optional[float] = None
    currency: str = "USD"

class CareerPreferences(BaseModel):
    remote_work: Optional[bool] = None
    company_stage: Optional[List[str]] = None
    industry_preferences: Optional[List[str]] = None
    role_types: Optional[List[str]] = None
    salary_range: Optional[SalaryRange] = None

class ResumeData(BaseModel):
    name: str
    email: str
    phone: Optional[str] = None
    location: Optional[str] = None
    skills: List[Skill]
    experience: List[Experience]
    education: Optional[List[Education]] = None
    preferences: Optional[CareerPreferences] = None

class ResumeMatchRequest(BaseModel):
    resume: ResumeData
    options: Optional[Dict[str, Any]] = None

class RequiredSkill(BaseModel):
    name: str
    importance: str  # required, preferred, nice-to-have

class CompanyPreferences(BaseModel):
    stages: Optional[List[str]] = None
    industries: Optional[List[str]] = None
    locations: Optional[List[str]] = None
    company_size: Optional[List[str]] = None
    remote_friendly: Optional[bool] = None

class JobRequirements(BaseModel):
    skills: List[RequiredSkill]
    experience_level: str  # junior, mid, senior, staff, principal
    company_preferences: Optional[CompanyPreferences] = None
    role_type: Optional[str] = None
    salary_range: Optional[SalaryRange] = None

class JobSearchRequest(BaseModel):
    requirements: JobRequirements
    options: Optional[Dict[str, Any]] = None

class FeedbackRequest(BaseModel):
    recommendation_id: str
    user_decision: str  # accepted, rejected, applied, interested, not_interested
    company_id: Optional[int] = None
    additional_context: Optional[str] = None

# Authentication dependency
def get_api_key(credentials: HTTPAuthorizationCredentials = Depends(security)):
    """Validate API key from Authorization header."""
    token = credentials.credentials
    if token not in DEMO_API_KEYS:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid API key"
        )
    return DEMO_API_KEYS[token]

# Demo matching logic
def calculate_skill_match_score(resume_skills: List[Skill], company_description: str) -> int:
    """Calculate skill match score based on keyword matching."""
    score = 0
    matched_skills = []
    
    for skill in resume_skills:
        if skill.name.lower() in company_description.lower():
            # Base score for skill match
            skill_score = 15
            
            # Bonus for experience level
            if skill.level == "expert":
                skill_score += 10
            elif skill.level == "advanced":
                skill_score += 7
            elif skill.level == "intermediate":
                skill_score += 5
            
            # Bonus for years of experience
            if skill.years_experience:
                if skill.years_experience >= 5:
                    skill_score += 5
                elif skill.years_experience >= 3:
                    skill_score += 3
            
            score += skill_score
            matched_skills.append(skill.name)
    
    return min(score, 100), matched_skills

def generate_match_explanation(resume: ResumeData, company: Dict, score: int, matched_skills: List[str]) -> Dict:
    """Generate explanation for the match."""
    explanation = {
        "summary": f"Good match based on {len(matched_skills)} skill matches and experience alignment",
        "skill_alignment": [
            f"{skill} skill matches company technology stack" for skill in matched_skills[:3]
        ],
        "experience_match": f"Experience level aligns with company requirements",
        "preference_alignment": [],
        "hiring_signals": [
            "Company actively hiring for similar roles",
            "Recent funding indicates growth and hiring"
        ],
        "potential_concerns": []
    }
    
    # Add preference alignments
    if resume.preferences:
        if resume.preferences.remote_work and company["remote_friendly"]:
            explanation["preference_alignment"].append("Remote work preference matches company policy")
        
        if resume.preferences.company_stage and company["funding_stage"] in resume.preferences.company_stage:
            explanation["preference_alignment"].append(f"Company stage ({company['funding_stage']}) matches preference")
    
    # Add concerns for low scores
    if score < 60:
        explanation["potential_concerns"].append("Limited skill overlap with company requirements")
    
    return explanation

# Health check endpoints
@app.get("/health")
async def health_check():
    """Basic health check."""
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "version": "1.0.0"
    }

@app.get("/v1/health/auth")
async def authenticated_health_check(client_info = Depends(get_api_key)):
    """Authenticated health check."""
    return {
        "authenticated": True,
        "client_name": client_info["client_name"],
        "rate_limit": {
            "requests_per_minute": 100 if client_info["tier"] == "standard" else 1000,
            "requests_per_hour": 1000 if client_info["tier"] == "standard" else 10000,
            "current_usage": {
                "minute": 5,
                "hour": 45
            }
        }
    }

@app.get("/v1/health/detailed")
async def detailed_health_check():
    """Detailed health check."""
    return {
        "status": "healthy",
        "services": {
            "database": "healthy",
            "cache": "healthy", 
            "recommendation_engine": "healthy"
        },
        "performance": {
            "avg_response_time_ms": 125,
            "requests_per_second": 15.2
        },
        "timestamp": datetime.utcnow().isoformat() + "Z"
    }

# Core API endpoints
@app.post("/v1/match/resume")
async def match_resume_to_companies(
    request: ResumeMatchRequest,
    client_info = Depends(get_api_key)
):
    """Match a resume against available companies."""
    start_time = time.time()
    
    # Get options
    options = request.options or {}
    max_results = options.get("max_results", 10)
    min_score = options.get("min_score", 50)
    
    matches = []
    
    # Calculate matches for each company
    for company in DEMO_COMPANIES:
        score, matched_skills = calculate_skill_match_score(request.resume.skills, company["description"])
        
        if score >= min_score:
            recommendation_id = f"rec_{uuid.uuid4().hex[:12]}"
            
            match = {
                "recommendation_id": recommendation_id,
                "company": company,
                "match_score": score,
                "confidence": min(score / 100.0, 0.95),
                "explanation": generate_match_explanation(request.resume, company, score, matched_skills)
            }
            matches.append(match)
    
    # Sort by score and limit results
    matches.sort(key=lambda x: x["match_score"], reverse=True)
    matches = matches[:max_results]
    
    processing_time = int((time.time() - start_time) * 1000)
    
    return {
        "matches": matches,
        "total_matches": len(matches),
        "processing_time_ms": processing_time,
        "request_id": f"req_{uuid.uuid4().hex[:12]}"
    }

@app.post("/v1/search/jobs")
async def search_jobs_by_requirements(
    request: JobSearchRequest,
    client_info = Depends(get_api_key)
):
    """Search for companies based on job requirements."""
    start_time = time.time()
    
    # Get options
    options = request.options or {}
    max_results = options.get("max_results", 20)
    
    companies = []
    
    # Simple matching based on required skills
    required_skills = [skill.name.lower() for skill in request.requirements.skills if skill.importance == "required"]
    
    for company in DEMO_COMPANIES:
        # Check if company matches required skills
        company_desc = company["description"].lower()
        skill_matches = [skill for skill in required_skills if skill in company_desc]
        
        if skill_matches:
            relevance_score = min(len(skill_matches) * 25, 100)
            
            result = {
                "company": company,
                "relevance_score": relevance_score,
                "matching_criteria": {
                    "skill_matches": skill_matches,
                    "experience_level_match": True,
                    "preference_matches": ["funding_stage", "remote_friendly"]
                },
                "job_postings": [
                    {
                        "title": f"Senior {request.requirements.role_type or 'Engineer'}",
                        "department": "Engineering",
                        "posted_date": "2024-12-10",
                        "job_url": f"{company['website']}/careers/senior-engineer"
                    }
                ]
            }
            companies.append(result)
    
    # Sort by relevance
    companies.sort(key=lambda x: x["relevance_score"], reverse=True)
    companies = companies[:max_results]
    
    processing_time = int((time.time() - start_time) * 1000)
    
    return {
        "companies": companies,
        "total_results": len(companies),
        "processing_time_ms": processing_time,
        "request_id": f"req_{uuid.uuid4().hex[:12]}"
    }

@app.post("/v1/feedback")
async def provide_feedback(
    request: FeedbackRequest,
    client_info = Depends(get_api_key)
):
    """Provide feedback on recommendations."""
    # In a real implementation, this would store feedback in the database
    # and update the learning model
    
    learning_impact = "Feedback recorded and will improve future recommendations"
    
    if request.user_decision in ["applied", "accepted"]:
        learning_impact = "Positive feedback will strengthen similar matching factors"
    elif request.user_decision in ["rejected", "not_interested"]:
        learning_impact = "Negative feedback will reduce weight of these matching factors"
    
    return {
        "success": True,
        "message": "Feedback recorded successfully",
        "learning_impact": learning_impact
    }

@app.get("/v1/status/{request_id}")
async def get_request_status(
    request_id: str,
    client_info = Depends(get_api_key)
):
    """Get the status of an async operation."""
    # Demo: all requests complete immediately
    return {
        "status": "completed",
        "result": {
            "message": "This is a demo - all operations complete immediately"
        },
        "completed_at": datetime.utcnow().isoformat() + "Z"
    }

# Error handlers
@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc):
    """Handle HTTP exceptions with structured responses."""
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": {
                "code": "HTTP_ERROR",
                "message": exc.detail,
                "details": {
                    "correlation_id": f"err_{uuid.uuid4().hex[:8]}"
                }
            }
        }
    )

@app.exception_handler(Exception)
async def general_exception_handler(request, exc):
    """Handle general exceptions."""
    return JSONResponse(
        status_code=500,
        content={
            "error": {
                "code": "INTERNAL_ERROR",
                "message": "An internal error occurred",
                "details": {
                    "correlation_id": f"err_{uuid.uuid4().hex[:8]}"
                }
            }
        }
    )

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)