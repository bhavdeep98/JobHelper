"""
Job requirements schemas for external API validation.

This module contains Pydantic models for validating job search requirements
and criteria for matching companies and positions.
"""

from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field, field_validator, model_validator
from enum import Enum


class ExperienceLevel(str, Enum):
    """Enumeration for experience levels"""
    ENTRY = "entry"
    JUNIOR = "junior"
    MID = "mid"
    SENIOR = "senior"
    STAFF = "staff"
    PRINCIPAL = "principal"
    EXECUTIVE = "executive"


class CompanyStage(str, Enum):
    """Enumeration for company funding stages"""
    PRE_SEED = "pre-seed"
    SEED = "seed"
    SERIES_A = "series-a"
    SERIES_B = "series-b"
    SERIES_C = "series-c"
    SERIES_D = "series-d"
    SERIES_E = "series-e"
    GROWTH = "growth"
    IPO = "ipo"
    PUBLIC = "public"


class CompanySize(str, Enum):
    """Enumeration for company sizes"""
    STARTUP = "startup"          # 1-10 employees
    SMALL = "small"              # 11-50 employees
    MEDIUM = "medium"            # 51-200 employees
    LARGE = "large"              # 201-1000 employees
    ENTERPRISE = "enterprise"    # 1000+ employees


class RemotePolicy(str, Enum):
    """Enumeration for remote work policies"""
    REMOTE_ONLY = "remote-only"
    REMOTE_FIRST = "remote-first"
    HYBRID = "hybrid"
    OFFICE_ONLY = "office-only"
    FLEXIBLE = "flexible"


class RequiredSkill(BaseModel):
    """Required skill with importance weight"""
    name: str = Field(..., min_length=1, max_length=100, description="Skill name")
    importance: Optional[float] = Field(
        default=1.0, 
        ge=0.1, 
        le=10.0, 
        description="Importance weight (0.1-10.0, default 1.0)"
    )
    min_years: Optional[float] = Field(
        None, 
        ge=0, 
        le=50, 
        description="Minimum years of experience required"
    )

    @field_validator('name')
    @classmethod
    def validate_skill_name(cls, v):
        """Validate skill name format"""
        if not v or not v.strip():
            raise ValueError('Skill name cannot be empty or whitespace only')
        
        cleaned_name = ' '.join(v.strip().split())
        if len(cleaned_name) < 1:
            raise ValueError('Skill name must contain at least one non-whitespace character')
        
        return cleaned_name

    class Config:
        """Pydantic configuration"""
        json_schema_extra = {
            "example": {
                "name": "Python",
                "importance": 2.0,
                "min_years": 3
            }
        }


class LocationPreference(BaseModel):
    """Location preferences for job search"""
    cities: Optional[List[str]] = Field(
        default_factory=list, 
        description="Preferred cities"
    )
    states: Optional[List[str]] = Field(
        default_factory=list, 
        description="Preferred states/provinces"
    )
    countries: Optional[List[str]] = Field(
        default_factory=list, 
        description="Preferred countries"
    )
    remote_policy: Optional[RemotePolicy] = Field(
        None, 
        description="Remote work policy preference"
    )

    @field_validator('cities', 'states', 'countries')
    @classmethod
    def validate_location_arrays(cls, v):
        """Validate location arrays"""
        if v is None:
            return []
        
        cleaned_items = []
        for item in v:
            if isinstance(item, str) and item.strip():
                cleaned_item = item.strip()
                if len(cleaned_item) > 100:
                    raise ValueError('Location items cannot exceed 100 characters')
                cleaned_items.append(cleaned_item)
        
        return cleaned_items

    class Config:
        """Pydantic configuration"""
        use_enum_values = True
        json_schema_extra = {
            "example": {
                "cities": ["San Francisco", "New York", "Austin"],
                "states": ["California", "New York", "Texas"],
                "countries": ["United States"],
                "remote_policy": "remote-first"
            }
        }


class SalaryRequirement(BaseModel):
    """Salary requirements for job search"""
    min_salary: Optional[float] = Field(None, ge=0, description="Minimum acceptable salary")
    max_salary: Optional[float] = Field(None, ge=0, description="Maximum expected salary")
    currency: str = Field(default="USD", max_length=3, description="Currency code")
    equity_acceptable: Optional[bool] = Field(
        None, 
        description="Whether equity compensation is acceptable"
    )

    @field_validator('currency')
    @classmethod
    def validate_currency(cls, v):
        """Validate currency code format"""
        if not v or len(v) != 3:
            raise ValueError('Currency must be a 3-character code (e.g., USD, EUR)')
        return v.upper()

    @field_validator('min_salary', 'max_salary')
    @classmethod
    def validate_salary_values(cls, v):
        """Validate salary values"""
        if v is not None and v < 0:
            raise ValueError('Salary values cannot be negative')
        return v

    @model_validator(mode='after')
    def validate_salary_range(self):
        """Validate salary range consistency"""
        if self.min_salary is not None and self.max_salary is not None:
            if self.min_salary > self.max_salary:
                raise ValueError('Minimum salary cannot be greater than maximum salary')
        return self

    class Config:
        """Pydantic configuration"""
        json_schema_extra = {
            "example": {
                "min_salary": 100000,
                "max_salary": 150000,
                "currency": "USD",
                "equity_acceptable": True
            }
        }


class JobRequirements(BaseModel):
    """Complete job requirements structure for company matching"""
    
    # Core requirements
    required_skills: List[RequiredSkill] = Field(
        ..., 
        min_items=1, 
        description="Required skills with importance weights"
    )
    
    # Experience and level requirements
    experience_level: Optional[ExperienceLevel] = Field(
        None, 
        description="Desired experience level"
    )
    min_years_experience: Optional[float] = Field(
        None, 
        ge=0, 
        le=50, 
        description="Minimum years of total experience"
    )
    
    # Company preferences
    company_stages: Optional[List[CompanyStage]] = Field(
        default_factory=list, 
        description="Preferred company funding stages"
    )
    company_sizes: Optional[List[CompanySize]] = Field(
        default_factory=list, 
        description="Preferred company sizes"
    )
    industries: Optional[List[str]] = Field(
        default_factory=list, 
        description="Preferred industries"
    )
    
    # Role and position preferences
    role_titles: Optional[List[str]] = Field(
        default_factory=list, 
        description="Preferred role titles or keywords"
    )
    role_types: Optional[List[str]] = Field(
        default_factory=list, 
        description="Preferred role types (e.g., backend, frontend, full-stack)"
    )
    
    # Location and remote work
    location_preferences: Optional[LocationPreference] = Field(
        None, 
        description="Location and remote work preferences"
    )
    
    # Compensation
    salary_requirements: Optional[SalaryRequirement] = Field(
        None, 
        description="Salary and compensation requirements"
    )
    
    # Additional filters
    exclude_companies: Optional[List[str]] = Field(
        default_factory=list, 
        description="Companies to exclude from results"
    )
    must_have_benefits: Optional[List[str]] = Field(
        default_factory=list, 
        description="Required benefits or perks"
    )
    
    # Search parameters
    max_results: Optional[int] = Field(
        default=20, 
        ge=1, 
        le=100, 
        description="Maximum number of results to return"
    )
    min_match_score: Optional[float] = Field(
        default=0.3, 
        ge=0.0, 
        le=1.0, 
        description="Minimum match score threshold (0.0-1.0)"
    )

    @field_validator('required_skills')
    @classmethod
    def validate_required_skills(cls, v):
        """Validate required skills array"""
        if not v or len(v) == 0:
            raise ValueError('At least one required skill must be specified')
        
        # Check for duplicate skill names (case-insensitive)
        skill_names = [skill.name.lower() for skill in v]
        if len(skill_names) != len(set(skill_names)):
            raise ValueError('Duplicate required skills are not allowed')
        
        return v

    @field_validator('industries', 'role_titles', 'role_types', 'exclude_companies', 'must_have_benefits')
    @classmethod
    def validate_string_arrays(cls, v):
        """Validate string arrays"""
        if v is None:
            return []
        
        cleaned_items = []
        for item in v:
            if isinstance(item, str) and item.strip():
                cleaned_item = item.strip()
                if len(cleaned_item) > 200:
                    raise ValueError('Array items cannot exceed 200 characters')
                cleaned_items.append(cleaned_item)
        
        return cleaned_items

    @field_validator('company_stages')
    @classmethod
    def validate_company_stages(cls, v):
        """Validate company stages"""
        if v is None:
            return []
        
        # Ensure all values are valid enum values
        valid_stages = [stage.value for stage in CompanyStage]
        for stage in v:
            if stage not in valid_stages:
                raise ValueError(f'Invalid company stage: {stage}. Valid options: {valid_stages}')
        
        return v

    @field_validator('company_sizes')
    @classmethod
    def validate_company_sizes(cls, v):
        """Validate company sizes"""
        if v is None:
            return []
        
        # Ensure all values are valid enum values
        valid_sizes = [size.value for size in CompanySize]
        for size in v:
            if size not in valid_sizes:
                raise ValueError(f'Invalid company size: {size}. Valid options: {valid_sizes}')
        
        return v

    class Config:
        """Pydantic configuration"""
        use_enum_values = True
        json_schema_extra = {
            "example": {
                "required_skills": [
                    {
                        "name": "Python",
                        "importance": 3.0,
                        "min_years": 3
                    },
                    {
                        "name": "React",
                        "importance": 2.0,
                        "min_years": 2
                    }
                ],
                "experience_level": "senior",
                "min_years_experience": 5,
                "company_stages": ["series-a", "series-b", "series-c"],
                "company_sizes": ["small", "medium"],
                "industries": ["fintech", "healthtech", "edtech"],
                "role_titles": ["Senior Software Engineer", "Tech Lead"],
                "role_types": ["backend", "full-stack"],
                "location_preferences": {
                    "cities": ["San Francisco", "New York"],
                    "remote_policy": "remote-first"
                },
                "salary_requirements": {
                    "min_salary": 120000,
                    "max_salary": 180000,
                    "currency": "USD",
                    "equity_acceptable": True
                },
                "exclude_companies": ["BadCorp Inc"],
                "must_have_benefits": ["health insurance", "401k"],
                "max_results": 25,
                "min_match_score": 0.4
            }
        }


class MatchingPreferences(BaseModel):
    """Additional preferences for the matching algorithm"""
    
    prioritize_recent_funding: Optional[bool] = Field(
        default=False, 
        description="Prioritize companies with recent funding"
    )
    prioritize_growth_stage: Optional[bool] = Field(
        default=False, 
        description="Prioritize companies in growth stage"
    )
    include_stealth_companies: Optional[bool] = Field(
        default=True, 
        description="Include companies in stealth mode"
    )
    diversity_focus: Optional[bool] = Field(
        default=False, 
        description="Prioritize companies with diversity initiatives"
    )
    explanation_detail_level: Optional[str] = Field(
        default="standard", 
        pattern="^(minimal|standard|detailed)$",
        description="Level of detail in match explanations"
    )

    class Config:
        """Pydantic configuration"""
        json_schema_extra = {
            "example": {
                "prioritize_recent_funding": True,
                "prioritize_growth_stage": False,
                "include_stealth_companies": True,
                "diversity_focus": True,
                "explanation_detail_level": "detailed"
            }
        }