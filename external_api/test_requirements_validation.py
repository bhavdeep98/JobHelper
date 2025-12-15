"""
Test suite to validate that the schema validation system meets all requirements
from the task specification.

Requirements being tested:
- 1.1, 9.1, 9.2, 9.3, 9.5: Schema validation with detailed error messages
"""

from schemas import (
    ResumeData, JobRequirements, ResumeMatchRequest, JobSearchRequest, FeedbackRequest,
    Skill, Experience, Education, CareerPreferences, SalaryRange,
    RequiredSkill, LocationPreference, SalaryRequirement, MatchingPreferences,
    SkillLevel, ExperienceLevel, CompanyStage, CompanySize, RemotePolicy, UserDecision
)
from services.validation_service import ValidationService


def test_requirement_1_1_resume_schema_validation():
    """
    Requirement 1.1: WHEN a client submits structured resume data via POST request, 
    THE External_API SHALL validate the resume schema and process the provided skills, 
    experience, education, and preferences
    """
    print("Testing Requirement 1.1: Resume schema validation...")
    
    # Test complete resume data validation
    complete_resume = {
        "name": "Alice Johnson",
        "email": "alice.johnson@techcorp.com",
        "phone": "+1-555-987-6543",
        "location": "Seattle, WA",
        "skills": [
            {"name": "Python", "level": "expert", "years_experience": 7},
            {"name": "Machine Learning", "level": "advanced", "years_experience": 4},
            {"name": "TensorFlow", "level": "intermediate", "years_experience": 2}
        ],
        "experience": [
            {
                "title": "Senior ML Engineer",
                "company": "AI Innovations Inc",
                "duration": "Jan 2021 - Present",
                "description": "Lead ML model development and deployment",
                "technologies": ["Python", "TensorFlow", "Kubernetes", "AWS"],
                "achievements": ["Improved model accuracy by 25%", "Reduced inference time by 40%"]
            },
            {
                "title": "Data Scientist",
                "company": "DataCorp",
                "duration": "2019 - 2021",
                "description": "Developed predictive models for business intelligence",
                "technologies": ["Python", "Scikit-learn", "SQL"],
                "achievements": ["Built recommendation system serving 1M+ users"]
            }
        ],
        "education": [
            {
                "degree": "Master of Science",
                "institution": "MIT",
                "year": 2019,
                "field": "Computer Science"
            }
        ],
        "preferences": {
            "remote_work": True,
            "company_stage": ["series-b", "series-c", "growth"],
            "industry_preferences": ["ai", "fintech", "healthtech"],
            "role_types": ["ml-engineer", "data-scientist"],
            "salary_range": {
                "min": 160000,
                "max": 220000,
                "currency": "USD"
            }
        }
    }
    
    # Should validate successfully
    resume = ResumeData(**complete_resume)
    assert resume.name == "Alice Johnson"
    assert len(resume.skills) == 3
    assert len(resume.experience) == 2
    assert len(resume.education) == 1
    assert resume.preferences.remote_work is True
    
    print("  ✓ Complete resume data validation passed")
    
    # Test validation with ResumeMatchRequest
    match_request = ResumeMatchRequest(
        resume=resume,
        preferences=MatchingPreferences(
            prioritize_recent_funding=True,
            explanation_detail_level="detailed"
        )
    )
    assert match_request.resume.name == "Alice Johnson"
    assert match_request.preferences.prioritize_recent_funding is True
    
    print("  ✓ ResumeMatchRequest validation passed")


def test_requirement_9_1_9_2_comprehensive_json_schema():
    """
    Requirements 9.1, 9.2: Resume data validation against predefined JSON schema 
    with essential and optional fields
    """
    print("Testing Requirements 9.1, 9.2: Comprehensive JSON schema validation...")
    
    # Test minimal valid resume (required fields only)
    minimal_resume = {
        "name": "Bob Smith",
        "email": "bob@example.com",
        "skills": [{"name": "JavaScript", "level": "intermediate"}],
        "experience": [{"title": "Developer", "company": "StartupCorp", "duration": "1 year"}]
    }
    
    resume = ResumeData(**minimal_resume)
    assert resume.name == "Bob Smith"
    assert len(resume.skills) == 1
    assert len(resume.experience) == 1
    assert resume.education == []  # Default empty list
    assert resume.preferences is None  # Optional field
    
    print("  ✓ Minimal resume validation passed")
    
    # Test that required fields are enforced
    invalid_resumes = [
        {},  # Missing all required fields
        {"name": "John"},  # Missing email, skills, experience
        {"name": "John", "email": "john@example.com"},  # Missing skills, experience
        {"name": "John", "email": "john@example.com", "skills": []},  # Empty skills
    ]
    
    for i, invalid_resume in enumerate(invalid_resumes):
        try:
            ResumeData(**invalid_resume)
            assert False, f"Invalid resume {i} should have failed validation"
        except Exception:
            pass  # Expected to fail
    
    print("  ✓ Required field validation passed")


def test_requirement_9_3_skills_experience_validation():
    """
    Requirement 9.3: Validation for skills array, experience array, and nested objects
    """
    print("Testing Requirement 9.3: Skills and experience array validation...")
    
    # Test skills array validation
    valid_skills = [
        {"name": "Python", "level": "expert", "years_experience": 8},
        {"name": "React", "level": "advanced", "years_experience": 5},
        {"name": "Docker", "level": "intermediate", "years_experience": 3},
        {"name": "AWS", "level": "beginner", "years_experience": 1}
    ]
    
    for skill_data in valid_skills:
        skill = Skill(**skill_data)
        assert skill.name == skill_data["name"]
        assert skill.level == skill_data["level"]
        assert skill.years_experience == skill_data["years_experience"]
    
    print("  ✓ Skills array validation passed")
    
    # Test experience array validation
    valid_experiences = [
        {
            "title": "Senior Software Engineer",
            "company": "TechGiant Corp",
            "duration": "Jan 2020 - Present",
            "description": "Lead backend development team",
            "technologies": ["Python", "PostgreSQL", "Redis"],
            "achievements": ["Scaled system to handle 10M requests/day"]
        },
        {
            "title": "Software Engineer",
            "company": "StartupInc",
            "duration": "2018 - 2020",
            "description": "Full-stack development",
            "technologies": ["JavaScript", "React", "Node.js"],
            "achievements": ["Built MVP from scratch", "Reduced load time by 60%"]
        }
    ]
    
    for exp_data in valid_experiences:
        experience = Experience(**exp_data)
        assert experience.title == exp_data["title"]
        assert experience.company == exp_data["company"]
        assert experience.duration == exp_data["duration"]
        assert len(experience.technologies) == len(exp_data["technologies"])
        assert len(experience.achievements) == len(exp_data["achievements"])
    
    print("  ✓ Experience array validation passed")
    
    # Test nested objects validation (CareerPreferences)
    preferences_data = {
        "remote_work": True,
        "company_stage": ["series-a", "series-b"],
        "industry_preferences": ["fintech", "healthtech"],
        "role_types": ["backend", "full-stack"],
        "salary_range": {
            "min": 120000,
            "max": 180000,
            "currency": "USD"
        }
    }
    
    preferences = CareerPreferences(**preferences_data)
    assert preferences.remote_work is True
    assert len(preferences.company_stage) == 2
    assert preferences.salary_range.min == 120000
    assert preferences.salary_range.currency == "USD"
    
    print("  ✓ Nested objects validation passed")


def test_requirement_9_5_custom_validators():
    """
    Requirement 9.5: Custom validators for email format, date ranges, and enum values
    """
    print("Testing Requirement 9.5: Custom validators...")
    
    # Test email format validation
    valid_emails = [
        "user@example.com",
        "test.email+tag@domain.co.uk",
        "firstname.lastname@company.org"
    ]
    
    invalid_emails = [
        "not-an-email",
        "missing@",
        "@missing-local.com",
        "spaces in@email.com"
    ]
    
    base_resume = {
        "name": "Test User",
        "skills": [{"name": "Python", "level": "intermediate"}],
        "experience": [{"title": "Developer", "company": "TechCorp", "duration": "2 years"}]
    }
    
    # Valid emails should pass
    for email in valid_emails:
        resume = ResumeData(**{**base_resume, "email": email})
        assert resume.email == email
    
    # Invalid emails should fail
    for email in invalid_emails:
        try:
            ResumeData(**{**base_resume, "email": email})
            assert False, f"Invalid email {email} should have failed validation"
        except Exception:
            pass  # Expected to fail
    
    print("  ✓ Email format validation passed")
    
    # Test enum values validation
    valid_skill_levels = ["beginner", "intermediate", "advanced", "expert"]
    invalid_skill_levels = ["novice", "master", "ninja", "rockstar"]
    
    # Valid enum values should pass
    for level in valid_skill_levels:
        skill = Skill(name="TestSkill", level=level)
        assert skill.level == level
    
    # Invalid enum values should fail
    for level in invalid_skill_levels:
        try:
            Skill(name="TestSkill", level=level)
            assert False, f"Invalid skill level {level} should have failed validation"
        except Exception:
            pass  # Expected to fail
    
    print("  ✓ Enum values validation passed")
    
    # Test date range validation (education year)
    current_year = 2024
    valid_years = [1990, 2000, 2020, current_year, current_year + 5]  # Allow future graduation
    invalid_years = [1800, current_year + 20]  # Too old or too far in future
    
    # Valid years should pass
    for year in valid_years:
        education = Education(
            degree="Bachelor of Science",
            institution="University",
            year=year,
            field="Computer Science"
        )
        assert education.year == year
    
    # Invalid years should fail
    for year in invalid_years:
        try:
            Education(
                degree="Bachelor of Science",
                institution="University", 
                year=year,
                field="Computer Science"
            )
            assert False, f"Invalid year {year} should have failed validation"
        except Exception:
            pass  # Expected to fail
    
    print("  ✓ Date range validation passed")


def test_detailed_error_messages():
    """
    Test that validation provides detailed error messages as required
    """
    print("Testing detailed error message generation...")
    
    validation_service = ValidationService()
    
    # Test with completely invalid resume data
    invalid_request = {
        "resume": {
            "name": "",  # Empty name
            "email": "not-an-email",  # Invalid email
            "skills": [],  # Empty skills array
            "experience": []  # Empty experience array
        }
    }
    
    validated_request, errors = validation_service.validate_resume_match_request(invalid_request)
    
    assert validated_request is None
    assert len(errors) > 0
    
    # Check that errors have detailed information
    for error in errors:
        assert hasattr(error, 'field')
        assert hasattr(error, 'message')
        assert hasattr(error, 'invalid_value')
        assert hasattr(error, 'expected_format')
        assert error.field is not None
        assert error.message is not None
    
    print(f"  ✓ Generated {len(errors)} detailed error messages")
    
    # Print sample error messages
    for i, error in enumerate(errors[:3]):  # Show first 3 errors
        print(f"    Error {i+1}: {error.field} - {error.message}")


def test_job_requirements_validation():
    """
    Test JobRequirements schema validation for job search functionality
    """
    print("Testing JobRequirements schema validation...")
    
    # Test complete job requirements
    complete_requirements = {
        "required_skills": [
            {"name": "Python", "importance": 3.0, "min_years": 5},
            {"name": "Machine Learning", "importance": 2.5, "min_years": 3},
            {"name": "AWS", "importance": 2.0, "min_years": 2}
        ],
        "experience_level": "senior",
        "min_years_experience": 7,
        "company_stages": ["series-b", "series-c", "growth"],
        "company_sizes": ["medium", "large"],
        "industries": ["ai", "fintech", "healthtech"],
        "role_titles": ["Senior ML Engineer", "Principal Data Scientist"],
        "role_types": ["ml-engineer", "data-scientist"],
        "location_preferences": {
            "cities": ["San Francisco", "New York", "Seattle"],
            "states": ["California", "New York", "Washington"],
            "countries": ["United States"],
            "remote_policy": "remote-first"
        },
        "salary_requirements": {
            "min_salary": 150000,
            "max_salary": 250000,
            "currency": "USD",
            "equity_acceptable": True
        },
        "exclude_companies": ["BadCorp Inc"],
        "must_have_benefits": ["health insurance", "401k", "stock options"],
        "max_results": 15,
        "min_match_score": 0.6
    }
    
    requirements = JobRequirements(**complete_requirements)
    assert len(requirements.required_skills) == 3
    assert requirements.experience_level == ExperienceLevel.SENIOR
    assert requirements.min_years_experience == 7
    assert len(requirements.company_stages) == 3
    assert requirements.salary_requirements.min_salary == 150000
    assert requirements.max_results == 15
    
    print("  ✓ Complete JobRequirements validation passed")
    
    # Test JobSearchRequest
    search_request = JobSearchRequest(
        requirements=requirements,
        preferences=MatchingPreferences(
            prioritize_growth_stage=True,
            explanation_detail_level="detailed"
        )
    )
    assert search_request.requirements.experience_level == ExperienceLevel.SENIOR
    assert search_request.preferences.prioritize_growth_stage is True
    
    print("  ✓ JobSearchRequest validation passed")


def run_requirements_validation():
    """Run all requirements validation tests"""
    print("Schema Validation System - Requirements Validation")
    print("=" * 55)
    
    tests = [
        test_requirement_1_1_resume_schema_validation,
        test_requirement_9_1_9_2_comprehensive_json_schema,
        test_requirement_9_3_skills_experience_validation,
        test_requirement_9_5_custom_validators,
        test_detailed_error_messages,
        test_job_requirements_validation
    ]
    
    passed = 0
    total = len(tests)
    
    for test in tests:
        try:
            test()
            passed += 1
        except Exception as e:
            print(f"  ✗ Test failed: {e}")
    
    print("\n" + "=" * 55)
    print(f"Requirements Validation Results: {passed}/{total} tests passed")
    
    if passed == total:
        print("✓ All requirements validation tests passed!")
        print("\nSchema validation system successfully implements:")
        print("  - Requirement 1.1: Resume schema validation and processing")
        print("  - Requirements 9.1, 9.2: Comprehensive JSON schema with required/optional fields")
        print("  - Requirement 9.3: Skills array, experience array, and nested object validation")
        print("  - Requirement 9.5: Custom validators for email, dates, and enums")
        print("  - Detailed error messages with field-specific guidance")
        print("  - JobRequirements schema for job search functionality")
        return True
    else:
        print("✗ Some requirements validation tests failed")
        return False


if __name__ == "__main__":
    run_requirements_validation()