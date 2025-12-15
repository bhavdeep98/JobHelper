"""
Validation service for external API.

This module provides comprehensive validation services with detailed error messages
and custom validation logic for the external API schemas.
"""

from typing import Dict, List, Any, Optional, Tuple
from pydantic import ValidationError
import json
import hashlib
import re
from datetime import datetime

from schemas import (
    ResumeData, 
    JobRequirements, 
    ResumeMatchRequest, 
    JobSearchRequest,
    FeedbackRequest,
    ValidationErrorDetail
)


class ValidationService:
    """Service for comprehensive data validation with detailed error reporting"""
    
    def __init__(self):
        """Initialize validation service"""
        self.validation_cache = {}  # Simple in-memory cache for validation results
    
    def validate_resume_match_request(self, data: Dict[str, Any]) -> Tuple[Optional[ResumeMatchRequest], List[ValidationErrorDetail]]:
        """
        Validate resume match request data
        
        Args:
            data: Raw request data dictionary
            
        Returns:
            Tuple of (validated_request, validation_errors)
        """
        try:
            validated_request = ResumeMatchRequest(**data)
            return validated_request, []
        except ValidationError as e:
            errors = self._convert_pydantic_errors(e.errors())
            return None, errors
        except Exception as e:
            errors = [ValidationErrorDetail(
                field="request",
                message=f"Unexpected validation error: {str(e)}",
                invalid_value=None,
                expected_format="Valid ResumeMatchRequest object"
            )]
            return None, errors
    
    def validate_job_search_request(self, data: Dict[str, Any]) -> Tuple[Optional[JobSearchRequest], List[ValidationErrorDetail]]:
        """
        Validate job search request data
        
        Args:
            data: Raw request data dictionary
            
        Returns:
            Tuple of (validated_request, validation_errors)
        """
        try:
            validated_request = JobSearchRequest(**data)
            return validated_request, []
        except ValidationError as e:
            errors = self._convert_pydantic_errors(e.errors())
            return None, errors
        except Exception as e:
            errors = [ValidationErrorDetail(
                field="request",
                message=f"Unexpected validation error: {str(e)}",
                invalid_value=None,
                expected_format="Valid JobSearchRequest object"
            )]
            return None, errors
    
    def validate_feedback_request(self, data: Dict[str, Any]) -> Tuple[Optional[FeedbackRequest], List[ValidationErrorDetail]]:
        """
        Validate feedback request data
        
        Args:
            data: Raw request data dictionary
            
        Returns:
            Tuple of (validated_request, validation_errors)
        """
        try:
            validated_request = FeedbackRequest(**data)
            return validated_request, []
        except ValidationError as e:
            errors = self._convert_pydantic_errors(e.errors())
            return None, errors
        except Exception as e:
            errors = [ValidationErrorDetail(
                field="request",
                message=f"Unexpected validation error: {str(e)}",
                invalid_value=None,
                expected_format="Valid FeedbackRequest object"
            )]
            return None, errors
    
    def validate_resume_data(self, resume_data: Dict[str, Any]) -> Tuple[Optional[ResumeData], List[ValidationErrorDetail]]:
        """
        Validate resume data with enhanced error reporting
        
        Args:
            resume_data: Raw resume data dictionary
            
        Returns:
            Tuple of (validated_resume, validation_errors)
        """
        try:
            validated_resume = ResumeData(**resume_data)
            
            # Additional business logic validation
            additional_errors = self._validate_resume_business_rules(validated_resume)
            
            if additional_errors:
                return None, additional_errors
            
            return validated_resume, []
        except ValidationError as e:
            errors = self._convert_pydantic_errors(e.errors())
            return None, errors
        except Exception as e:
            errors = [ValidationErrorDetail(
                field="resume",
                message=f"Unexpected validation error: {str(e)}",
                invalid_value=None,
                expected_format="Valid ResumeData object"
            )]
            return None, errors
    
    def validate_job_requirements(self, requirements_data: Dict[str, Any]) -> Tuple[Optional[JobRequirements], List[ValidationErrorDetail]]:
        """
        Validate job requirements with enhanced error reporting
        
        Args:
            requirements_data: Raw job requirements dictionary
            
        Returns:
            Tuple of (validated_requirements, validation_errors)
        """
        try:
            validated_requirements = JobRequirements(**requirements_data)
            
            # Additional business logic validation
            additional_errors = self._validate_requirements_business_rules(validated_requirements)
            
            if additional_errors:
                return None, additional_errors
            
            return validated_requirements, []
        except ValidationError as e:
            errors = self._convert_pydantic_errors(e.errors())
            return None, errors
        except Exception as e:
            errors = [ValidationErrorDetail(
                field="requirements",
                message=f"Unexpected validation error: {str(e)}",
                invalid_value=None,
                expected_format="Valid JobRequirements object"
            )]
            return None, errors
    
    def _convert_pydantic_errors(self, pydantic_errors: List[Dict[str, Any]]) -> List[ValidationErrorDetail]:
        """
        Convert Pydantic validation errors to detailed error objects
        
        Args:
            pydantic_errors: List of Pydantic error dictionaries
            
        Returns:
            List of ValidationErrorDetail objects
        """
        detailed_errors = []
        
        for error in pydantic_errors:
            field_path = ".".join(str(loc) for loc in error.get("loc", []))
            error_type = error.get("type", "unknown")
            message = error.get("msg", "Validation failed")
            invalid_value = error.get("input")
            
            # Enhance error messages with specific guidance
            enhanced_message, expected_format = self._enhance_error_message(error_type, message, field_path)
            
            detailed_errors.append(ValidationErrorDetail(
                field=field_path,
                message=enhanced_message,
                invalid_value=invalid_value,
                expected_format=expected_format
            ))
        
        return detailed_errors
    
    def _enhance_error_message(self, error_type: str, original_message: str, field_path: str) -> Tuple[str, Optional[str]]:
        """
        Enhance error messages with specific guidance and examples
        
        Args:
            error_type: Type of validation error
            original_message: Original Pydantic error message
            field_path: Path to the field that failed validation
            
        Returns:
            Tuple of (enhanced_message, expected_format)
        """
        # Common error type mappings
        error_enhancements = {
            "missing": {
                "message": f"Required field '{field_path}' is missing",
                "format": "This field is required and cannot be omitted"
            },
            "value_error.missing": {
                "message": f"Required field '{field_path}' is missing",
                "format": "This field is required and cannot be omitted"
            },
            "type_error.none.not_allowed": {
                "message": f"Field '{field_path}' cannot be null",
                "format": "Provide a valid value for this field"
            },
            "value_error.email": {
                "message": f"Invalid email format in field '{field_path}'",
                "format": "user@example.com"
            },
            "type_error.str": {
                "message": f"Field '{field_path}' must be a string",
                "format": "Provide text value in quotes"
            },
            "type_error.int": {
                "message": f"Field '{field_path}' must be an integer",
                "format": "Provide a whole number (e.g., 5, 10, 25)"
            },
            "type_error.float": {
                "message": f"Field '{field_path}' must be a number",
                "format": "Provide a numeric value (e.g., 3.5, 10, 25.0)"
            },
            "type_error.list": {
                "message": f"Field '{field_path}' must be an array",
                "format": "Provide values in square brackets [item1, item2]"
            },
            "value_error.list.min_items": {
                "message": f"Field '{field_path}' requires at least one item",
                "format": "Provide at least one item in the array"
            },
            "value_error.str.min_length": {
                "message": f"Field '{field_path}' is too short",
                "format": "Provide a longer text value"
            },
            "value_error.str.max_length": {
                "message": f"Field '{field_path}' is too long",
                "format": "Provide a shorter text value"
            },
            "value_error.number.not_ge": {
                "message": f"Field '{field_path}' value is too small",
                "format": "Provide a larger number"
            },
            "value_error.number.not_le": {
                "message": f"Field '{field_path}' value is too large",
                "format": "Provide a smaller number"
            }
        }
        
        # Field-specific enhancements
        field_specific_formats = {
            "email": "user@example.com",
            "phone": "+1-555-123-4567 or (555) 123-4567",
            "skills": "[{\"name\": \"Python\", \"level\": \"advanced\", \"years_experience\": 3}]",
            "experience": "[{\"title\": \"Software Engineer\", \"company\": \"TechCorp\", \"duration\": \"2 years\"}]",
            "name": "John Doe",
            "location": "San Francisco, CA",
            "duration": "2 years, Jan 2020 - Dec 2022, or 2020 - Present"
        }
        
        # Get enhancement or use original message
        enhancement = error_enhancements.get(error_type, {
            "message": original_message,
            "format": None
        })
        
        # Check for field-specific format guidance
        field_name = field_path.split(".")[-1]  # Get the last part of the field path
        if field_name in field_specific_formats:
            enhancement["format"] = field_specific_formats[field_name]
        
        return enhancement["message"], enhancement["format"]
    
    def _validate_resume_business_rules(self, resume: ResumeData) -> List[ValidationErrorDetail]:
        """
        Validate business rules for resume data
        
        Args:
            resume: Validated ResumeData object
            
        Returns:
            List of validation errors for business rule violations
        """
        errors = []
        
        # Check for reasonable skill distribution
        if len(resume.skills) > 50:
            errors.append(ValidationErrorDetail(
                field="skills",
                message="Too many skills listed (maximum 50 recommended)",
                invalid_value=len(resume.skills),
                expected_format="Focus on your most relevant and strongest skills"
            ))
        
        # Check for expert-level skills with insufficient experience
        for i, skill in enumerate(resume.skills):
            if skill.level == "expert" and skill.years_experience and skill.years_experience < 3:
                errors.append(ValidationErrorDetail(
                    field=f"skills.{i}.years_experience",
                    message=f"Expert level in {skill.name} with only {skill.years_experience} years seems inconsistent",
                    invalid_value=skill.years_experience,
                    expected_format="Expert level typically requires 5+ years of experience"
                ))
        
        # Check for reasonable experience entries
        if len(resume.experience) > 20:
            errors.append(ValidationErrorDetail(
                field="experience",
                message="Too many experience entries (maximum 20 recommended)",
                invalid_value=len(resume.experience),
                expected_format="Focus on your most relevant work experience"
            ))
        
        # Validate email domain (basic check)
        if resume.email:
            domain = resume.email.split("@")[-1].lower()
            suspicious_domains = ["test.com", "example.com", "fake.com", "invalid.com"]
            if domain in suspicious_domains:
                errors.append(ValidationErrorDetail(
                    field="email",
                    message=f"Email domain '{domain}' appears to be a placeholder",
                    invalid_value=resume.email,
                    expected_format="Provide a real email address"
                ))
        
        return errors
    
    def _validate_requirements_business_rules(self, requirements: JobRequirements) -> List[ValidationErrorDetail]:
        """
        Validate business rules for job requirements
        
        Args:
            requirements: Validated JobRequirements object
            
        Returns:
            List of validation errors for business rule violations
        """
        errors = []
        
        # Check for reasonable skill requirements
        if len(requirements.required_skills) > 20:
            errors.append(ValidationErrorDetail(
                field="required_skills",
                message="Too many required skills (maximum 20 recommended)",
                invalid_value=len(requirements.required_skills),
                expected_format="Focus on the most critical skills for the role"
            ))
        
        # Check for unrealistic experience requirements
        total_importance = sum(skill.importance for skill in requirements.required_skills)
        if total_importance > 50:
            errors.append(ValidationErrorDetail(
                field="required_skills",
                message="Total skill importance weights seem excessive",
                invalid_value=total_importance,
                expected_format="Consider reducing importance weights or number of skills"
            ))
        
        # Check salary range consistency
        if (requirements.salary_requirements and 
            requirements.salary_requirements.min_salary and 
            requirements.salary_requirements.max_salary):
            
            min_sal = requirements.salary_requirements.min_salary
            max_sal = requirements.salary_requirements.max_salary
            
            if max_sal < min_sal:
                errors.append(ValidationErrorDetail(
                    field="salary_requirements.max_salary",
                    message="Maximum salary cannot be less than minimum salary",
                    invalid_value=max_sal,
                    expected_format=f"Value should be greater than {min_sal}"
                ))
            
            # Check for unrealistic salary ranges
            if min_sal > 1000000:  # $1M+ seems unrealistic for most roles
                errors.append(ValidationErrorDetail(
                    field="salary_requirements.min_salary",
                    message="Minimum salary seems unrealistically high",
                    invalid_value=min_sal,
                    expected_format="Consider a more realistic salary range"
                ))
        
        return errors
    
    def generate_data_hash(self, data: Any) -> str:
        """
        Generate a hash for data (used for caching and privacy)
        
        Args:
            data: Data to hash
            
        Returns:
            SHA-256 hash string
        """
        if isinstance(data, dict):
            # Sort keys for consistent hashing
            data_str = json.dumps(data, sort_keys=True)
        else:
            data_str = str(data)
        
        return hashlib.sha256(data_str.encode()).hexdigest()
    
    def validate_api_key_format(self, api_key: str) -> bool:
        """
        Validate API key format
        
        Args:
            api_key: API key string
            
        Returns:
            True if format is valid
        """
        if not api_key or not isinstance(api_key, str):
            return False
        
        # Basic format validation - should be alphanumeric with possible hyphens
        if not re.match(r'^[a-zA-Z0-9\-_]{20,100}$', api_key):
            return False
        
        return True
    
    def sanitize_for_logging(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Sanitize data for safe logging (remove PII)
        
        Args:
            data: Data dictionary to sanitize
            
        Returns:
            Sanitized data dictionary
        """
        sensitive_fields = {
            'email', 'phone', 'name', 'location', 'api_key', 
            'password', 'token', 'address', 'ssn'
        }
        
        def sanitize_recursive(obj):
            if isinstance(obj, dict):
                sanitized = {}
                for key, value in obj.items():
                    if key.lower() in sensitive_fields:
                        sanitized[key] = "[REDACTED]"
                    else:
                        sanitized[key] = sanitize_recursive(value)
                return sanitized
            elif isinstance(obj, list):
                return [sanitize_recursive(item) for item in obj]
            else:
                return obj
        
        return sanitize_recursive(data)