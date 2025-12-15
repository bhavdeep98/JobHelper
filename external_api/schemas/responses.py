"""
Response schemas for external API.

This module contains Pydantic models for API responses including
match results, explanations, and error responses.
"""

from typing import List, Optional, Dict, Any, Union
from datetime import datetime
from pydantic import BaseModel, Field, field_validator
from enum import Enum

from .resume import UserDecision


class MatchConfidence(str, Enum):
    """Enumeration for match confidence levels"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    VERY_HIGH = "very_high"


class CompanyInfo(BaseModel):
    """Basic company information in match results"""
    id: int = Field(..., description="Company ID")
    name: str = Field(..., description="Company name")
    description: Optional[str] = Field(None, description="Company description")
    website: Optional[str] = Field(None, description="Company website")
    industry: Optional[str] = Field(None, description="Primary industry")
    stage: Optional[str] = Field(None, description="Funding stage")
    size: Optional[str] = Field(None, description="Company size")
    location: Optional[str] = Field(None, description="Company location")
    remote_policy: Optional[str] = Field(None, description="Remote work policy")
    
    class Config:
        """Pydantic configuration"""
        schema_extra = {
            "example": {
                "id": 1234,
                "name": "TechStartup Inc",
                "description": "AI-powered analytics platform for enterprises",
                "website": "https://techstartup.com",
                "industry": "Enterprise Software",
                "stage": "series-b",
                "size": "medium",
                "location": "San Francisco, CA",
                "remote_policy": "remote-first"
            }
        }


class SkillAlignment(BaseModel):
    """Skill alignment details in match explanation"""
    skill_name: str = Field(..., description="Name of the skill")
    user_level: str = Field(..., description="User's proficiency level")
    required_level: Optional[str] = Field(None, description="Required proficiency level")
    match_strength: float = Field(..., ge=0.0, le=1.0, description="Match strength (0.0-1.0)")
    explanation: str = Field(..., description="Explanation of the match")
    
    class Config:
        """Pydantic configuration"""
        schema_extra = {
            "example": {
                "skill_name": "Python",
                "user_level": "advanced",
                "required_level": "intermediate",
                "match_strength": 0.9,
                "explanation": "Advanced Python skills exceed intermediate requirements"
            }
        }


class ExperienceAlignment(BaseModel):
    """Experience alignment details in match explanation"""
    user_years: float = Field(..., description="User's years of experience")
    required_years: Optional[float] = Field(None, description="Required years of experience")
    level_match: bool = Field(..., description="Whether experience level matches")
    explanation: str = Field(..., description="Explanation of the experience match")
    
    class Config:
        """Pydantic configuration"""
        schema_extra = {
            "example": {
                "user_years": 5.5,
                "required_years": 3.0,
                "level_match": True,
                "explanation": "5.5 years experience exceeds 3 year requirement for Senior role"
            }
        }


class MatchExplanation(BaseModel):
    """Detailed explanation of why a company was matched"""
    overall_score: float = Field(..., ge=0.0, le=100.0, description="Overall match score (0-100)")
    confidence: MatchConfidence = Field(..., description="Confidence level of the match")
    
    # Detailed breakdowns
    skill_alignments: List[SkillAlignment] = Field(
        default_factory=list, 
        description="Detailed skill alignment analysis"
    )
    experience_alignment: Optional[ExperienceAlignment] = Field(
        None, 
        description="Experience level alignment"
    )
    
    # Score components
    skill_score: float = Field(..., ge=0.0, le=100.0, description="Skills match score")
    experience_score: float = Field(..., ge=0.0, le=100.0, description="Experience match score")
    preference_score: float = Field(..., ge=0.0, le=100.0, description="Preference alignment score")
    
    # Key factors
    strengths: List[str] = Field(
        default_factory=list, 
        description="Key strengths of this match"
    )
    concerns: List[str] = Field(
        default_factory=list, 
        description="Potential concerns or gaps"
    )
    
    # Additional context
    hiring_signals: List[str] = Field(
        default_factory=list, 
        description="Recent hiring signals from the company"
    )
    cultural_fit_indicators: List[str] = Field(
        default_factory=list, 
        description="Cultural fit indicators"
    )

    @field_validator('overall_score', 'skill_score', 'experience_score', 'preference_score')
    @classmethod
    def validate_scores(cls, v):
        """Validate score ranges"""
        if not 0.0 <= v <= 100.0:
            raise ValueError('Scores must be between 0.0 and 100.0')
        return round(v, 2)

    class Config:
        """Pydantic configuration"""
        use_enum_values = True
        schema_extra = {
            "example": {
                "overall_score": 87.5,
                "confidence": "high",
                "skill_alignments": [
                    {
                        "skill_name": "Python",
                        "user_level": "advanced",
                        "required_level": "intermediate",
                        "match_strength": 0.9,
                        "explanation": "Advanced Python skills exceed requirements"
                    }
                ],
                "experience_alignment": {
                    "user_years": 5.5,
                    "required_years": 3.0,
                    "level_match": True,
                    "explanation": "Experience exceeds requirements"
                },
                "skill_score": 92.0,
                "experience_score": 88.0,
                "preference_score": 83.0,
                "strengths": [
                    "Strong technical skill alignment",
                    "Experience level matches senior requirements"
                ],
                "concerns": [
                    "Company is in early stage (seed funding)"
                ],
                "hiring_signals": [
                    "Recently posted 3 engineering positions",
                    "Expanded engineering team by 50% in last 6 months"
                ],
                "cultural_fit_indicators": [
                    "Remote-first culture matches preferences",
                    "Strong focus on work-life balance"
                ]
            }
        }


class CompanyMatch(BaseModel):
    """Individual company match result"""
    recommendation_id: str = Field(..., description="Unique recommendation ID for tracking")
    company: CompanyInfo = Field(..., description="Company information")
    explanation: MatchExplanation = Field(..., description="Detailed match explanation")
    rank: int = Field(..., ge=1, description="Rank in the result set")
    
    class Config:
        """Pydantic configuration"""
        schema_extra = {
            "example": {
                "recommendation_id": "rec_abc123def456",
                "company": {
                    "id": 1234,
                    "name": "TechStartup Inc",
                    "description": "AI-powered analytics platform",
                    "stage": "series-b"
                },
                "explanation": {
                    "overall_score": 87.5,
                    "confidence": "high",
                    "skill_score": 92.0,
                    "experience_score": 88.0,
                    "preference_score": 83.0
                },
                "rank": 1
            }
        }


class ResumeMatchResponse(BaseModel):
    """Response for resume matching requests"""
    matches: List[CompanyMatch] = Field(
        default_factory=list, 
        description="List of matched companies"
    )
    total_matches: int = Field(..., ge=0, description="Total number of matches found")
    search_metadata: Dict[str, Any] = Field(
        default_factory=dict, 
        description="Search metadata and parameters"
    )
    processing_time_ms: int = Field(..., ge=0, description="Processing time in milliseconds")
    recommendation_model_version: str = Field(..., description="Recommendation model version")
    
    # Degradation and error handling fields
    degraded_mode: Optional[bool] = Field(
        False, 
        description="Whether the response was generated in degraded mode"
    )
    degradation_reason: Optional[str] = Field(
        None, 
        description="Reason for degraded mode if applicable"
    )
    warnings: Optional[List[str]] = Field(
        default_factory=list, 
        description="Any warnings about service availability or data freshness"
    )
    
    class Config:
        """Pydantic configuration"""
        schema_extra = {
            "example": {
                "matches": [
                    {
                        "recommendation_id": "rec_abc123def456",
                        "company": {
                            "id": 1234,
                            "name": "TechStartup Inc"
                        },
                        "explanation": {
                            "overall_score": 87.5,
                            "confidence": "high"
                        },
                        "rank": 1
                    }
                ],
                "total_matches": 15,
                "search_metadata": {
                    "skills_searched": ["Python", "React"],
                    "experience_level": "senior",
                    "filters_applied": ["company_stage", "location"]
                },
                "processing_time_ms": 245,
                "recommendation_model_version": "1.0.0"
            }
        }


class JobSearchResponse(BaseModel):
    """Response for job requirements search requests"""
    matches: List[CompanyMatch] = Field(
        default_factory=list, 
        description="List of matched companies"
    )
    total_matches: int = Field(..., ge=0, description="Total number of matches found")
    search_criteria: Dict[str, Any] = Field(
        default_factory=dict, 
        description="Applied search criteria"
    )
    processing_time_ms: int = Field(..., ge=0, description="Processing time in milliseconds")
    recommendation_model_version: str = Field(..., description="Recommendation model version")
    
    # Degradation and error handling fields
    degraded_mode: Optional[bool] = Field(
        False, 
        description="Whether the response was generated in degraded mode"
    )
    degradation_reason: Optional[str] = Field(
        None, 
        description="Reason for degraded mode if applicable"
    )
    warnings: Optional[List[str]] = Field(
        default_factory=list, 
        description="Any warnings about service availability or data freshness"
    )
    
    class Config:
        """Pydantic configuration"""
        schema_extra = {
            "example": {
                "matches": [
                    {
                        "recommendation_id": "rec_xyz789abc123",
                        "company": {
                            "id": 5678,
                            "name": "FinTech Solutions"
                        },
                        "explanation": {
                            "overall_score": 92.0,
                            "confidence": "very_high"
                        },
                        "rank": 1
                    }
                ],
                "total_matches": 8,
                "search_criteria": {
                    "required_skills": ["Python", "React"],
                    "experience_level": "senior",
                    "company_stages": ["series-a", "series-b"]
                },
                "processing_time_ms": 189,
                "recommendation_model_version": "1.0.0"
            }
        }


class FeedbackResponse(BaseModel):
    """Response for feedback submission"""
    success: bool = Field(..., description="Whether feedback was processed successfully")
    message: str = Field(..., description="Response message")
    recommendation_id: str = Field(..., description="Recommendation ID that received feedback")
    learning_impact: Optional[str] = Field(
        None, 
        description="Description of how this feedback will impact future recommendations"
    )
    
    class Config:
        """Pydantic configuration"""
        schema_extra = {
            "example": {
                "success": True,
                "message": "Feedback received and processed successfully",
                "recommendation_id": "rec_abc123def456",
                "learning_impact": "Positive feedback on Python skill matching will strengthen similar recommendations"
            }
        }


class AsyncStatusResponse(BaseModel):
    """Response for async operation status"""
    request_id: str = Field(..., description="Unique request ID")
    status: str = Field(..., description="Current status (pending, processing, completed, failed)")
    progress: Optional[float] = Field(
        None, 
        ge=0.0, 
        le=1.0, 
        description="Progress percentage (0.0-1.0)"
    )
    estimated_completion: Optional[datetime] = Field(
        None, 
        description="Estimated completion time"
    )
    result: Optional[Union[ResumeMatchResponse, JobSearchResponse]] = Field(
        None, 
        description="Result data if completed"
    )
    error_message: Optional[str] = Field(None, description="Error message if failed")
    
    class Config:
        """Pydantic configuration"""
        schema_extra = {
            "example": {
                "request_id": "req_123456789",
                "status": "completed",
                "progress": 1.0,
                "estimated_completion": None,
                "result": {
                    "matches": [],
                    "total_matches": 0,
                    "processing_time_ms": 1250
                },
                "error_message": None
            }
        }


class ValidationErrorDetail(BaseModel):
    """Detailed validation error information"""
    field: str = Field(..., description="Field that failed validation")
    message: str = Field(..., description="Error message")
    invalid_value: Optional[Any] = Field(None, description="The invalid value that was provided")
    expected_format: Optional[str] = Field(None, description="Expected format or example")
    
    class Config:
        """Pydantic configuration"""
        schema_extra = {
            "example": {
                "field": "email",
                "message": "Invalid email format",
                "invalid_value": "not-an-email",
                "expected_format": "user@example.com"
            }
        }


class ErrorResponse(BaseModel):
    """Standardized error response structure"""
    error: Dict[str, Any] = Field(..., description="Error details")
    
    class Config:
        """Pydantic configuration"""
        schema_extra = {
            "example": {
                "error": {
                    "code": "VALIDATION_ERROR",
                    "message": "Request validation failed",
                    "details": {
                        "field_errors": [
                            {
                                "field": "skills",
                                "message": "At least one skill is required",
                                "expected_format": "Array of skill objects with name and level"
                            }
                        ],
                        "correlation_id": "req_123456789"
                    }
                }
            }
        }