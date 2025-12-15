"""
Comprehensive test suite for schema validation system.
Tests all aspects of the validation system including edge cases, custom validators,
and business rule validation.
"""

import pytest
from typing import Dict, Any, List
from datetime import datetime

from schemas import (
    ResumeData, JobRequirements, ResumeMatchRequest, JobSearchRequest, FeedbackRequest,
    Skill, Experience, Education, CareerPreferences, SalaryRange,
    RequiredSkill, LocationPreference, SalaryRequirement, MatchingPreferences,
    SkillLevel, ExperienceLevel, CompanyStage, CompanySize, RemotePolicy, UserDecision
)
from services.validation_service import ValidationService


class TestResumeValidation:
    """Test resume data validation comprehensively"""
    
    def test_valid_resume_minimal(self):
        """Test minimal valid resume data"""
        minimal_resume = {
            "name": "John Doe",
            "email": "john@example.com",
            "skills": [{"name": "Python", "level": "intermediate"}],
            "experience": [{"title": "Developer", "company": "TechCorp", "duration": "2 years"}]
        }
        
        resume = ResumeData(**minimal_resume)
        assert resume.name == "John Doe"
        assert resume.email == "john@example.com"
        assert len(resume.skills) == 1
        assert len(resume.experience) == 1
    
    def test_valid_resume_complete(self):
        """Test complete valid resume data with all optional fields"""
        complete_resume = {
            "name": "Jane Smith",
            "email": "jane.smith@company.com",
            "phone": "+1-555-987-6543",
            "location": "New York, NY",
            "skills": [
                {"name": "Python", "level": "expert", "years_experience": 8},
                {"name": "JavaScript", "level": "advanced", "years_experience": 5},
                {"name": "React", "level": "intermediate", "years_experience": 3}
            ],
            "experience": [
                {
                    "title": "Senior Software Engineer",
                    "company": "BigTech Inc",
                    "duration": "Jan 2020 - Present",
                    "description": "Lead backend development team",
                    "technologies": ["Python", "Django", "PostgreSQL"],
                    "achievements": ["Improved system performance by 40%", "Led team of 6 engineers"]
                },
                {
                    "title": "Software Engineer",
                    "company": "StartupCorp",
                    "duration": "2018 - 2020",
                    "description": "Full-stack development",
                    "technologies": ["JavaScript", "React", "Node.js"],
                    "achievements": ["Built MVP from scratch"]
                }
            ],
            "education": [
                {
                    "degree": "Master of Science",
                    "institution": "Stanford University",
                    "year": 2018,
                    "field": "Computer Science"
                },
                {
                    "degree": "Bachelor of Science",
                    "institution": "UC Berkeley",
                    "year": 2016,
                    "field": "Computer Engineering"
                }
            ],
            "preferences": {
                "remote_work": True,
                "company_stage": ["series-a", "series-b", "growth"],
                "industry_preferences": ["fintech", "healthtech", "ai"],
                "role_types": ["backend", "full-stack", "platform"],
                "salary_range": {
                    "min": 150000,
                    "max": 200000,
                    "currency": "USD"
                }
            }
        }
        
        resume = ResumeData(**complete_resume)
        assert resume.name == "Jane Smith"
        assert len(resume.skills) == 3
        assert len(resume.experience) == 2
        assert len(resume.education) == 2
        assert resume.preferences.remote_work is True
        assert resume.preferences.salary_range.min == 150000
    
    def test_invalid_resume_missing_required_fields(self):
        """Test validation fails for missing required fields"""
        invalid_resumes = [
            {},  # Missing everything
            {"name": "John"},  # Missing email, skills, experience
            {"name": "John", "email": "john@example.com"},  # Missing skills, experience
            {"name": "John", "email": "john@example.com", "skills": []},  # Empty skills
            {"name": "John", "email": "john@example.com", "skills": [{"name": "Python", "level": "advanced"}], "experience": []},  # Empty experience
        ]
        
        for invalid_resume in invalid_resumes:
            with pytest.raises(Exception):
                ResumeData(**invalid_resume)
    
    def test_invalid_email_formats(self):
        """Test validation fails for invalid email formats"""
        invalid_emails = [
            "not-an-email",
            "missing@",
            "@missing-local.com",
            "spaces in@email.com",
            "double@@domain.com",
            ""
        ]
        
        base_resume = {
            "name": "John Doe",
            "skills": [{"name": "Python", "level": "intermediate"}],
            "experience": [{"title": "Developer", "company": "TechCorp", "duration": "2 years"}]
        }
        
        for invalid_email in invalid_emails:
            with pytest.raises(Exception):
                ResumeData(**{**base_resume, "email": invalid_email})
    
    def test_invalid_skill_levels(self):
        """Test validation fails for invalid skill levels"""
        invalid_levels = ["novice", "expert+", "master", "", "ADVANCED", "123"]
        
        base_resume = {
            "name": "John Doe",
            "email": "john@example.com",
            "experience": [{"title": "Developer", "company": "TechCorp", "duration": "2 years"}]
        }
        
        for invalid_level in invalid_levels:
            with pytest.raises(Exception):
                ResumeData(**{
                    **base_resume, 
                    "skills": [{"name": "Python", "level": invalid_level}]
                })
    
    def test_duplicate_skills_validation(self):
        """Test validation fails for duplicate skills"""
        resume_with_duplicates = {
            "name": "John Doe",
            "email": "john@example.com",
            "skills": [
                {"name": "Python", "level": "advanced"},
                {"name": "python", "level": "intermediate"},  # Case-insensitive duplicate
                {"name": "JavaScript", "level": "beginner"}
            ],
            "experience": [{"title": "Developer", "company": "TechCorp", "duration": "2 years"}]
        }
        
        with pytest.raises(Exception):
            ResumeData(**resume_with_duplicates)
    
    def test_name_validation_edge_cases(self):
        """Test name validation with edge cases"""
        base_resume = {
            "email": "john@example.com",
            "skills": [{"name": "Python", "level": "intermediate"}],
            "experience": [{"title": "Developer", "company": "TechCorp", "duration": "2 years"}]
        }
        
        # Valid names
        valid_names = [
            "John Doe",
            "Mary-Jane Watson",
            "José García",
            "O'Connor",
            "Dr. Smith Jr.",
            "Jean-Luc Picard"
        ]
        
        for valid_name in valid_names:
            resume = ResumeData(**{**base_resume, "name": valid_name})
            assert resume.name == valid_name.strip()
        
        # Invalid names
        invalid_names = [
            "",
            "   ",
            "123John",
            "John@Doe",
            "John#Doe"
        ]
        
        for invalid_name in invalid_names:
            with pytest.raises(Exception):
                ResumeData(**{**base_resume, "name": invalid_name})


class TestJobRequirementsValidation:
    """Test job requirements validation comprehensively"""
    
    def test_valid_job_requirements_minimal(self):
        """Test minimal valid job requirements"""
        minimal_requirements = {
            "required_skills": [{"name": "Python", "importance": 1.0}]
        }
        
        requirements = JobRequirements(**minimal_requirements)
        assert len(requirements.required_skills) == 1
        assert requirements.required_skills[0].name == "Python"
        assert requirements.max_results == 20  # Default value
        assert requirements.min_match_score == 0.3  # Default value
    
    def test_valid_job_requirements_complete(self):
        """Test complete valid job requirements with all fields"""
        complete_requirements = {
            "required_skills": [
                {"name": "Python", "importance": 3.0, "min_years": 5},
                {"name": "React", "importance": 2.5, "min_years": 3},
                {"name": "PostgreSQL", "importance": 1.5, "min_years": 2}
            ],
            "experience_level": "senior",
            "min_years_experience": 7,
            "company_stages": ["series-a", "series-b", "series-c"],
            "company_sizes": ["medium", "large"],
            "industries": ["fintech", "healthtech", "edtech"],
            "role_titles": ["Senior Software Engineer", "Tech Lead", "Principal Engineer"],
            "role_types": ["backend", "full-stack"],
            "location_preferences": {
                "cities": ["San Francisco", "New York", "Seattle"],
                "states": ["California", "New York", "Washington"],
                "countries": ["United States"],
                "remote_policy": "remote-first"
            },
            "salary_requirements": {
                "min_salary": 140000,
                "max_salary": 200000,
                "currency": "USD",
                "equity_acceptable": True
            },
            "exclude_companies": ["BadCorp Inc", "AvoidThis LLC"],
            "must_have_benefits": ["health insurance", "401k", "unlimited pto"],
            "max_results": 15,
            "min_match_score": 0.5
        }
        
        requirements = JobRequirements(**complete_requirements)
        assert len(requirements.required_skills) == 3
        assert requirements.experience_level == ExperienceLevel.SENIOR
        assert len(requirements.company_stages) == 3
        assert requirements.salary_requirements.min_salary == 140000
        assert requirements.max_results == 15
    
    def test_invalid_job_requirements_empty_skills(self):
        """Test validation fails for empty required skills"""
        invalid_requirements = [
            {},  # Missing required_skills
            {"required_skills": []},  # Empty required_skills
        ]
        
        for invalid_req in invalid_requirements:
            with pytest.raises(Exception):
                JobRequirements(**invalid_req)
    
    def test_invalid_experience_levels(self):
        """Test validation fails for invalid experience levels"""
        invalid_levels = ["beginner", "expert", "ninja", "rockstar", ""]
        
        base_requirements = {
            "required_skills": [{"name": "Python", "importance": 1.0}]
        }
        
        for invalid_level in invalid_levels:
            with pytest.raises(Exception):
                JobRequirements(**{**base_requirements, "experience_level": invalid_level})
    
    def test_invalid_company_stages(self):
        """Test validation fails for invalid company stages"""
        invalid_stages = ["pre-ipo", "unicorn", "startup", ""]
        
        base_requirements = {
            "required_skills": [{"name": "Python", "importance": 1.0}]
        }
        
        for invalid_stage in invalid_stages:
            with pytest.raises(Exception):
                JobRequirements(**{**base_requirements, "company_stages": [invalid_stage]})
    
    def test_salary_range_validation(self):
        """Test salary range validation logic"""
        base_requirements = {
            "required_skills": [{"name": "Python", "importance": 1.0}]
        }
        
        # Valid salary ranges
        valid_salary_requirements = [
            {"min_salary": 100000, "max_salary": 150000, "currency": "USD"},
            {"min_salary": 80000, "currency": "USD"},  # Only min
            {"max_salary": 200000, "currency": "EUR"},  # Only max
            {"currency": "GBP"}  # Only currency
        ]
        
        for valid_salary in valid_salary_requirements:
            requirements = JobRequirements(**{
                **base_requirements, 
                "salary_requirements": valid_salary
            })
            assert requirements.salary_requirements is not None
        
        # Invalid salary ranges - test each one individually
        # Min > Max
        with pytest.raises(Exception):
            JobRequirements(**{
                **base_requirements, 
                "salary_requirements": {"min_salary": 150000, "max_salary": 100000, "currency": "USD"}
            })
        
        # Negative salary
        with pytest.raises(Exception):
            JobRequirements(**{
                **base_requirements, 
                "salary_requirements": {"min_salary": -50000, "currency": "USD"}
            })
        
        # Invalid currency length
        with pytest.raises(Exception):
            JobRequirements(**{
                **base_requirements, 
                "salary_requirements": {"min_salary": 100000, "currency": "US"}
            })


class TestValidationService:
    """Test validation service functionality"""
    
    def setup_method(self):
        """Set up test fixtures"""
        self.validation_service = ValidationService()
    
    def test_validate_resume_match_request_valid(self):
        """Test validation of valid resume match request"""
        valid_request = {
            "resume": {
                "name": "John Doe",
                "email": "john@example.com",
                "skills": [{"name": "Python", "level": "advanced"}],
                "experience": [{"title": "Developer", "company": "TechCorp", "duration": "2 years"}]
            },
            "preferences": {
                "prioritize_recent_funding": True,
                "explanation_detail_level": "detailed"
            }
        }
        
        validated_request, errors = self.validation_service.validate_resume_match_request(valid_request)
        
        assert validated_request is not None
        assert len(errors) == 0
        assert validated_request.resume.name == "John Doe"
        assert validated_request.preferences.prioritize_recent_funding is True
    
    def test_validate_resume_match_request_invalid(self):
        """Test validation of invalid resume match request"""
        invalid_request = {
            "resume": {
                "name": "",  # Invalid name
                "email": "not-an-email",  # Invalid email
                "skills": [],  # Empty skills
                "experience": []  # Empty experience
            }
        }
        
        validated_request, errors = self.validation_service.validate_resume_match_request(invalid_request)
        
        assert validated_request is None
        assert len(errors) > 0
        
        # Check that we get specific error details
        error_fields = [error.field for error in errors]
        assert any("name" in field for field in error_fields)
        assert any("email" in field for field in error_fields)
        assert any("skills" in field for field in error_fields)
    
    def test_validate_job_search_request_valid(self):
        """Test validation of valid job search request"""
        valid_request = {
            "requirements": {
                "required_skills": [
                    {"name": "Python", "importance": 2.0, "min_years": 3}
                ],
                "experience_level": "senior",
                "max_results": 10
            }
        }
        
        validated_request, errors = self.validation_service.validate_job_search_request(valid_request)
        
        assert validated_request is not None
        assert len(errors) == 0
        assert len(validated_request.requirements.required_skills) == 1
    
    def test_validate_feedback_request_valid(self):
        """Test validation of valid feedback request"""
        valid_request = {
            "recommendation_id": "rec_abc123def456",
            "user_decision": "applied",
            "company_id": 1234,
            "additional_context": "Applied for Senior Developer position"
        }
        
        validated_request, errors = self.validation_service.validate_feedback_request(valid_request)
        
        assert validated_request is not None
        assert len(errors) == 0
        assert validated_request.recommendation_id == "rec_abc123def456"
        assert validated_request.user_decision == UserDecision.APPLIED
    
    def test_validate_feedback_request_invalid(self):
        """Test validation of invalid feedback request"""
        invalid_request = {
            "recommendation_id": "",  # Empty ID
            "user_decision": "invalid_decision",  # Invalid enum value
        }
        
        validated_request, errors = self.validation_service.validate_feedback_request(invalid_request)
        
        assert validated_request is None
        assert len(errors) > 0
    
    def test_api_key_format_validation(self):
        """Test API key format validation"""
        # Valid API keys
        valid_keys = [
            "sk_test_1234567890abcdef1234567890abcdef",
            "api-key-with-hyphens-123456789",
            "UPPERCASE_API_KEY_123456789",
            "mixed_Case_API_key_123456789"
        ]
        
        for valid_key in valid_keys:
            assert self.validation_service.validate_api_key_format(valid_key) is True
        
        # Invalid API keys
        invalid_keys = [
            "",
            "short",
            "key with spaces",
            "key@with#special$chars",
            None,
            123456789,
            "x" * 200  # Too long
        ]
        
        for invalid_key in invalid_keys:
            assert self.validation_service.validate_api_key_format(invalid_key) is False
    
    def test_data_sanitization_for_logging(self):
        """Test data sanitization removes PII"""
        sensitive_data = {
            "name": "John Doe",
            "email": "john@example.com",
            "phone": "+1-555-123-4567",
            "api_key": "secret_key_123",
            "skills": ["Python", "JavaScript"],
            "nested": {
                "email": "nested@example.com",
                "location": "San Francisco"
            }
        }
        
        sanitized = self.validation_service.sanitize_for_logging(sensitive_data)
        
        assert sanitized["name"] == "[REDACTED]"
        assert sanitized["email"] == "[REDACTED]"
        assert sanitized["phone"] == "[REDACTED]"
        assert sanitized["api_key"] == "[REDACTED]"
        assert sanitized["skills"] == ["Python", "JavaScript"]  # Non-sensitive preserved
        assert sanitized["nested"]["email"] == "[REDACTED]"
        assert sanitized["nested"]["location"] == "[REDACTED]"


class TestBusinessRuleValidation:
    """Test business rule validation in validation service"""
    
    def setup_method(self):
        """Set up test fixtures"""
        self.validation_service = ValidationService()
    
    def test_resume_business_rules_too_many_skills(self):
        """Test business rule validation for too many skills"""
        # Create resume with excessive skills
        many_skills = [{"name": f"Skill{i}", "level": "intermediate"} for i in range(60)]
        
        resume_data = {
            "name": "John Doe",
            "email": "john@example.com",
            "skills": many_skills,
            "experience": [{"title": "Developer", "company": "TechCorp", "duration": "2 years"}]
        }
        
        validated_resume, errors = self.validation_service.validate_resume_data(resume_data)
        
        assert validated_resume is None
        assert len(errors) > 0
        assert any("too many skills" in error.message.lower() for error in errors)
    
    def test_resume_business_rules_expert_with_low_experience(self):
        """Test business rule validation for expert level with insufficient experience"""
        resume_data = {
            "name": "John Doe",
            "email": "john@example.com",
            "skills": [
                {"name": "Python", "level": "expert", "years_experience": 1}  # Expert with only 1 year
            ],
            "experience": [{"title": "Developer", "company": "TechCorp", "duration": "2 years"}]
        }
        
        validated_resume, errors = self.validation_service.validate_resume_data(resume_data)
        
        assert validated_resume is None
        assert len(errors) > 0
        assert any("expert level" in error.message.lower() and "inconsistent" in error.message.lower() for error in errors)
    
    def test_job_requirements_business_rules_excessive_importance(self):
        """Test business rule validation for excessive skill importance weights"""
        requirements_data = {
            "required_skills": [
                {"name": f"Skill{i}", "importance": 5.0} for i in range(15)  # Total importance = 75
            ]
        }
        
        validated_requirements, errors = self.validation_service.validate_job_requirements(requirements_data)
        
        assert validated_requirements is None
        assert len(errors) > 0
        assert any("importance weights" in error.message.lower() for error in errors)


def run_comprehensive_tests():
    """Run all comprehensive validation tests"""
    print("Running Comprehensive Schema Validation Tests")
    print("=" * 50)
    
    # Import pytest and run tests
    try:
        import pytest
        
        # Run tests with verbose output
        exit_code = pytest.main([
            __file__,
            "-v",
            "--tb=short",
            "--no-header"
        ])
        
        if exit_code == 0:
            print("\n✓ All comprehensive validation tests passed!")
            return True
        else:
            print(f"\n✗ Some tests failed (exit code: {exit_code})")
            return False
            
    except ImportError:
        print("pytest not available, running basic tests...")
        
        # Run basic tests without pytest
        test_classes = [
            TestResumeValidation(),
            TestJobRequirementsValidation(), 
            TestValidationService(),
            TestBusinessRuleValidation()
        ]
        
        total_tests = 0
        passed_tests = 0
        
        for test_class in test_classes:
            class_name = test_class.__class__.__name__
            print(f"\nRunning {class_name}...")
            
            # Get all test methods
            test_methods = [method for method in dir(test_class) if method.startswith('test_')]
            
            for test_method_name in test_methods:
                total_tests += 1
                try:
                    # Set up if method exists
                    if hasattr(test_class, 'setup_method'):
                        test_class.setup_method()
                    
                    # Run test method
                    test_method = getattr(test_class, test_method_name)
                    test_method()
                    
                    print(f"  ✓ {test_method_name}")
                    passed_tests += 1
                    
                except Exception as e:
                    print(f"  ✗ {test_method_name}: {str(e)}")
        
        print(f"\nTest Results: {passed_tests}/{total_tests} tests passed")
        return passed_tests == total_tests


if __name__ == "__main__":
    run_comprehensive_tests()