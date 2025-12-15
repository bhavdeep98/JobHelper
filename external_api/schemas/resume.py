"""
Resume data schemas for external API validation.

This module contains Pydantic models for validating resume data submissions
according to the requirements specified in the design document.
"""

from typing import List, Optional, Dict, Any
from datetime import datetime, date
from pydantic import BaseModel, Field, EmailStr, field_validator, model_validator
from enum import Enum
import re


class SkillLevel(str, Enum):
    """Enumeration for skill proficiency levels"""
    BEGINNER = "beginner"
    INTERMEDIATE = "intermediate"
    ADVANCED = "advanced"
    EXPERT = "expert"


class UserDecision(str, Enum):
    """Enumeration for user feedback decisions"""
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    APPLIED = "applied"
    INTERESTED = "interested"
    NOT_INTERESTED = "not_interested"


class Skill(BaseModel):
    """Individual skill with proficiency level and experience"""
    name: str = Field(..., min_length=1, max_length=100, description="Skill name")
    level: SkillLevel = Field(..., description="Proficiency level")
    years_experience: Optional[float] = Field(
        None, 
        ge=0, 
        le=50, 
        description="Years of experience with this skill"
    )

    @field_validator('name')
    @classmethod
    def validate_skill_name(cls, v):
        """Validate skill name format"""
        if not v or not v.strip():
            raise ValueError('Skill name cannot be empty or whitespace only')
        
        # Remove extra whitespace and validate length
        cleaned_name = ' '.join(v.strip().split())
        if len(cleaned_name) < 1:
            raise ValueError('Skill name must contain at least one non-whitespace character')
        if len(cleaned_name) > 100:
            raise ValueError('Skill name cannot exceed 100 characters')
        
        return cleaned_name

    class Config:
        """Pydantic configuration"""
        use_enum_values = True
        json_schema_extra = {
            "example": {
                "name": "Python",
                "level": "advanced",
                "years_experience": 3.5
            }
        }


class Experience(BaseModel):
    """Work experience entry"""
    title: str = Field(..., min_length=1, max_length=200, description="Job title")
    company: str = Field(..., min_length=1, max_length=200, description="Company name")
    duration: str = Field(..., min_length=1, max_length=100, description="Duration (e.g., '2 years', 'Jan 2020 - Dec 2022')")
    description: Optional[str] = Field(None, max_length=2000, description="Job description")
    technologies: Optional[List[str]] = Field(
        default_factory=list, 
        description="Technologies used in this role"
    )
    achievements: Optional[List[str]] = Field(
        default_factory=list, 
        description="Key achievements in this role"
    )

    @field_validator('title', 'company')
    @classmethod
    def validate_required_strings(cls, v):
        """Validate required string fields"""
        if not v or not v.strip():
            raise ValueError('Field cannot be empty or whitespace only')
        return v.strip()

    @field_validator('duration')
    @classmethod
    def validate_duration(cls, v):
        """Validate duration format"""
        if not v or not v.strip():
            raise ValueError('Duration cannot be empty')
        
        # Basic validation for common duration patterns
        duration_patterns = [
            r'^\d+\s+(year|years|month|months)$',  # "2 years", "6 months"
            r'^\w+\s+\d{4}\s*-\s*\w+\s+\d{4}$',   # "Jan 2020 - Dec 2022"
            r'^\w+\s+\d{4}\s*-\s*Present$',        # "Jan 2020 - Present"
            r'^\d{4}\s*-\s*\d{4}$',                # "2020 - 2022"
            r'^\d{4}\s*-\s*Present$',              # "2020 - Present"
        ]
        
        cleaned_duration = v.strip()
        if not any(re.match(pattern, cleaned_duration, re.IGNORECASE) for pattern in duration_patterns):
            # Allow any format but warn about common patterns
            pass  # Be flexible with duration formats
        
        return cleaned_duration

    @field_validator('technologies', 'achievements')
    @classmethod
    def validate_string_arrays(cls, v):
        """Validate string arrays"""
        if v is None:
            return []
        
        # Filter out empty strings and validate length
        cleaned_items = []
        for item in v:
            if isinstance(item, str) and item.strip():
                cleaned_item = item.strip()
                if len(cleaned_item) > 200:
                    raise ValueError('Array items cannot exceed 200 characters')
                cleaned_items.append(cleaned_item)
        
        return cleaned_items

    class Config:
        """Pydantic configuration"""
        json_schema_extra = {
            "example": {
                "title": "Senior Software Engineer",
                "company": "TechCorp Inc",
                "duration": "Jan 2020 - Present",
                "description": "Led development of microservices architecture",
                "technologies": ["Python", "Docker", "Kubernetes"],
                "achievements": ["Reduced deployment time by 50%", "Led team of 5 engineers"]
            }
        }


class Education(BaseModel):
    """Education entry"""
    degree: Optional[str] = Field(None, max_length=200, description="Degree name")
    institution: Optional[str] = Field(None, max_length=200, description="Institution name")
    year: Optional[int] = Field(
        None, 
        ge=1950, 
        le=datetime.now().year + 10, 
        description="Graduation year"
    )
    field: Optional[str] = Field(None, max_length=200, description="Field of study")

    @field_validator('degree', 'institution', 'field')
    @classmethod
    def validate_optional_strings(cls, v):
        """Validate optional string fields"""
        if v is not None:
            if not v.strip():
                raise ValueError('Field cannot be empty or whitespace only if provided')
            return v.strip()
        return v

    class Config:
        """Pydantic configuration"""
        json_schema_extra = {
            "example": {
                "degree": "Bachelor of Science",
                "institution": "University of Technology",
                "year": 2018,
                "field": "Computer Science"
            }
        }


class SalaryRange(BaseModel):
    """Salary range preferences"""
    min: Optional[float] = Field(None, ge=0, description="Minimum salary")
    max: Optional[float] = Field(None, ge=0, description="Maximum salary")
    currency: str = Field(default="USD", max_length=3, description="Currency code")

    @field_validator('currency')
    @classmethod
    def validate_currency(cls, v):
        """Validate currency code format"""
        if not v or len(v) != 3:
            raise ValueError('Currency must be a 3-character code (e.g., USD, EUR)')
        return v.upper()

    @model_validator(mode='after')
    def validate_salary_range(self):
        """Validate salary range consistency"""
        if self.min is not None and self.max is not None:
            if self.min > self.max:
                raise ValueError('Minimum salary cannot be greater than maximum salary')
            if self.min < 0 or self.max < 0:
                raise ValueError('Salary values cannot be negative')
        
        return self

    class Config:
        """Pydantic configuration"""
        json_schema_extra = {
            "example": {
                "min": 80000,
                "max": 120000,
                "currency": "USD"
            }
        }


class CareerPreferences(BaseModel):
    """Career and job preferences"""
    remote_work: Optional[bool] = Field(None, description="Remote work preference")
    company_stage: Optional[List[str]] = Field(
        default_factory=list, 
        description="Preferred company stages (e.g., seed, series-a, series-b)"
    )
    industry_preferences: Optional[List[str]] = Field(
        default_factory=list, 
        description="Preferred industries"
    )
    role_types: Optional[List[str]] = Field(
        default_factory=list, 
        description="Preferred role types"
    )
    salary_range: Optional[SalaryRange] = Field(None, description="Salary expectations")

    @field_validator('company_stage', 'industry_preferences', 'role_types')
    @classmethod
    def validate_preference_arrays(cls, v):
        """Validate preference arrays"""
        if v is None:
            return []
        
        # Filter out empty strings and validate
        cleaned_items = []
        for item in v:
            if isinstance(item, str) and item.strip():
                cleaned_item = item.strip().lower()
                if len(cleaned_item) > 100:
                    raise ValueError('Preference items cannot exceed 100 characters')
                cleaned_items.append(cleaned_item)
        
        return cleaned_items

    class Config:
        """Pydantic configuration"""
        json_schema_extra = {
            "example": {
                "remote_work": True,
                "company_stage": ["series-a", "series-b"],
                "industry_preferences": ["fintech", "healthtech"],
                "role_types": ["backend", "full-stack"],
                "salary_range": {
                    "min": 90000,
                    "max": 130000,
                    "currency": "USD"
                }
            }
        }


class ResumeData(BaseModel):
    """Complete resume data structure for validation"""
    # Required fields
    name: str = Field(..., min_length=1, max_length=200, description="Full name")
    email: EmailStr = Field(..., description="Email address")
    skills: List[Skill] = Field(..., min_items=1, description="Skills and proficiencies")
    experience: List[Experience] = Field(..., min_items=1, description="Work experience")
    
    # Optional fields
    phone: Optional[str] = Field(None, max_length=50, description="Phone number")
    location: Optional[str] = Field(None, max_length=200, description="Location")
    education: Optional[List[Education]] = Field(
        default_factory=list, 
        description="Education history"
    )
    preferences: Optional[CareerPreferences] = Field(
        None, 
        description="Career preferences and requirements"
    )

    @field_validator('name')
    @classmethod
    def validate_name(cls, v):
        """Validate name format"""
        if not v or not v.strip():
            raise ValueError('Name cannot be empty or whitespace only')
        
        cleaned_name = ' '.join(v.strip().split())
        if len(cleaned_name) < 1:
            raise ValueError('Name must contain at least one non-whitespace character')
        
        # Basic name validation (allow letters, spaces, hyphens, apostrophes, periods, and unicode letters)
        if not re.match(r"^[a-zA-ZÀ-ÿĀ-žА-я\s\-'\.]+$", cleaned_name):
            raise ValueError('Name can only contain letters, spaces, hyphens, apostrophes, and periods')
        
        return cleaned_name

    @field_validator('phone')
    @classmethod
    def validate_phone(cls, v):
        """Validate phone number format"""
        if v is not None:
            if not v.strip():
                raise ValueError('Phone number cannot be empty if provided')
            
            # Basic phone validation - allow various international formats
            cleaned_phone = re.sub(r'[^\d\+\-\(\)\s]', '', v.strip())
            if len(cleaned_phone) < 7:  # Minimum reasonable phone length
                raise ValueError('Phone number appears to be too short')
            
            return cleaned_phone
        return v

    @field_validator('location')
    @classmethod
    def validate_location(cls, v):
        """Validate location format"""
        if v is not None:
            if not v.strip():
                raise ValueError('Location cannot be empty if provided')
            return v.strip()
        return v

    @field_validator('skills')
    @classmethod
    def validate_skills_array(cls, v):
        """Validate skills array"""
        if not v or len(v) == 0:
            raise ValueError('At least one skill is required')
        
        # Check for duplicate skill names (case-insensitive)
        skill_names = [skill.name.lower() for skill in v]
        if len(skill_names) != len(set(skill_names)):
            raise ValueError('Duplicate skills are not allowed')
        
        return v

    @field_validator('experience')
    @classmethod
    def validate_experience_array(cls, v):
        """Validate experience array"""
        if not v or len(v) == 0:
            raise ValueError('At least one work experience entry is required')
        
        return v

    class Config:
        """Pydantic configuration"""
        use_enum_values = True
        json_schema_extra = {
            "example": {
                "name": "John Doe",
                "email": "john.doe@example.com",
                "phone": "+1-555-123-4567",
                "location": "San Francisco, CA",
                "skills": [
                    {
                        "name": "Python",
                        "level": "advanced",
                        "years_experience": 5
                    },
                    {
                        "name": "React",
                        "level": "intermediate",
                        "years_experience": 3
                    }
                ],
                "experience": [
                    {
                        "title": "Senior Software Engineer",
                        "company": "TechCorp Inc",
                        "duration": "Jan 2020 - Present",
                        "description": "Led development of microservices architecture",
                        "technologies": ["Python", "Docker", "Kubernetes"],
                        "achievements": ["Reduced deployment time by 50%"]
                    }
                ],
                "education": [
                    {
                        "degree": "Bachelor of Science",
                        "institution": "University of Technology",
                        "year": 2018,
                        "field": "Computer Science"
                    }
                ],
                "preferences": {
                    "remote_work": True,
                    "company_stage": ["series-a", "series-b"],
                    "industry_preferences": ["fintech", "healthtech"],
                    "role_types": ["backend", "full-stack"],
                    "salary_range": {
                        "min": 90000,
                        "max": 130000,
                        "currency": "USD"
                    }
                }
            }
        }