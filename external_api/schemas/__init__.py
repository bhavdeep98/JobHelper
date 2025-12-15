# Pydantic schemas for request/response validation

# Resume and user data schemas
from .resume import (
    ResumeData,
    Skill,
    Experience,
    Education,
    CareerPreferences,
    SalaryRange,
    SkillLevel,
    UserDecision
)

# Job requirements schemas
from .job_requirements import (
    JobRequirements,
    RequiredSkill,
    LocationPreference,
    SalaryRequirement,
    MatchingPreferences,
    ExperienceLevel,
    CompanyStage,
    CompanySize,
    RemotePolicy
)

# Request schemas
from .requests import (
    ResumeMatchRequest,
    JobSearchRequest,
    FeedbackRequest
)

# Response schemas
from .responses import (
    ResumeMatchResponse,
    JobSearchResponse,
    FeedbackResponse,
    AsyncStatusResponse,
    CompanyMatch,
    CompanyInfo,
    MatchExplanation,
    SkillAlignment,
    ExperienceAlignment,
    MatchConfidence,
    ValidationErrorDetail,
    ErrorResponse
)

__all__ = [
    # Resume schemas
    "ResumeData",
    "Skill",
    "Experience", 
    "Education",
    "CareerPreferences",
    "SalaryRange",
    "SkillLevel",
    "UserDecision",
    
    # Job requirements schemas
    "JobRequirements",
    "RequiredSkill",
    "LocationPreference", 
    "SalaryRequirement",
    "MatchingPreferences",
    "ExperienceLevel",
    "CompanyStage",
    "CompanySize",
    "RemotePolicy",
    
    # Request schemas
    "ResumeMatchRequest",
    "JobSearchRequest", 
    "FeedbackRequest",
    
    # Response schemas
    "ResumeMatchResponse",
    "JobSearchResponse",
    "FeedbackResponse",
    "AsyncStatusResponse",
    "CompanyMatch",
    "CompanyInfo",
    "MatchExplanation",
    "SkillAlignment",
    "ExperienceAlignment", 
    "MatchConfidence",
    "ValidationErrorDetail",
    "ErrorResponse"
]