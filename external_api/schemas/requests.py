"""
Request schemas for external API endpoints.

This module contains Pydantic models for API request validation
including resume matching and job search requests.
"""

from typing import Optional
from pydantic import BaseModel, Field

from .resume import ResumeData
from .job_requirements import JobRequirements, MatchingPreferences
from .resume import UserDecision


class ResumeMatchRequest(BaseModel):
    """Request for matching resume to companies"""
    resume: ResumeData = Field(..., description="Complete resume data")
    preferences: Optional[MatchingPreferences] = Field(
        None, 
        description="Additional matching preferences"
    )
    
    class Config:
        """Pydantic configuration"""
        schema_extra = {
            "example": {
                "resume": {
                    "name": "John Doe",
                    "email": "john.doe@example.com",
                    "skills": [
                        {
                            "name": "Python",
                            "level": "advanced",
                            "years_experience": 5
                        }
                    ],
                    "experience": [
                        {
                            "title": "Senior Software Engineer",
                            "company": "TechCorp Inc",
                            "duration": "Jan 2020 - Present"
                        }
                    ]
                },
                "preferences": {
                    "prioritize_recent_funding": True,
                    "explanation_detail_level": "detailed"
                }
            }
        }


class JobSearchRequest(BaseModel):
    """Request for searching companies by job requirements"""
    requirements: JobRequirements = Field(..., description="Job search requirements")
    preferences: Optional[MatchingPreferences] = Field(
        None, 
        description="Additional matching preferences"
    )
    
    class Config:
        """Pydantic configuration"""
        schema_extra = {
            "example": {
                "requirements": {
                    "required_skills": [
                        {
                            "name": "Python",
                            "importance": 3.0,
                            "min_years": 3
                        }
                    ],
                    "experience_level": "senior",
                    "company_stages": ["series-a", "series-b"],
                    "max_results": 20
                },
                "preferences": {
                    "prioritize_growth_stage": True,
                    "explanation_detail_level": "standard"
                }
            }
        }


class FeedbackRequest(BaseModel):
    """Request for providing feedback on recommendations"""
    recommendation_id: str = Field(
        ..., 
        min_length=1, 
        description="Unique recommendation ID from the original response"
    )
    user_decision: UserDecision = Field(
        ..., 
        description="User's decision on the recommendation"
    )
    company_id: Optional[int] = Field(
        None, 
        description="Company ID (optional, for additional context)"
    )
    additional_context: Optional[str] = Field(
        None, 
        max_length=1000, 
        description="Additional context or reason for the decision"
    )
    
    class Config:
        """Pydantic configuration"""
        use_enum_values = True
        schema_extra = {
            "example": {
                "recommendation_id": "rec_abc123def456",
                "user_decision": "applied",
                "company_id": 1234,
                "additional_context": "Applied for Senior Frontend Developer position"
            }
        }