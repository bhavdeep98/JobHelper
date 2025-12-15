"""
Simple test script to verify schema validation system works correctly.
This is a basic validation test to ensure the schemas are working.
"""

import json
from schemas import ResumeData, JobRequirements, ResumeMatchRequest
from services.validation_service import ValidationService

def test_resume_validation():
    """Test resume data validation"""
    print("Testing Resume Validation...")
    
    # Valid resume data
    valid_resume = {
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
    
    try:
        resume = ResumeData(**valid_resume)
        print("✓ Valid resume data passed validation")
    except Exception as e:
        print(f"✗ Valid resume data failed validation: {e}")
        return False
    
    # Test invalid resume data
    invalid_resume = {
        "name": "",  # Empty name
        "email": "not-an-email",  # Invalid email
        "skills": [],  # Empty skills array
        "experience": []  # Empty experience array
    }
    
    try:
        resume = ResumeData(**invalid_resume)
        print("✗ Invalid resume data should have failed validation")
        return False
    except Exception as e:
        print("✓ Invalid resume data correctly failed validation")
    
    return True

def test_job_requirements_validation():
    """Test job requirements validation"""
    print("\nTesting Job Requirements Validation...")
    
    # Valid job requirements
    valid_requirements = {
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
        "max_results": 25,
        "min_match_score": 0.4
    }
    
    try:
        requirements = JobRequirements(**valid_requirements)
        print("✓ Valid job requirements passed validation")
    except Exception as e:
        print(f"✗ Valid job requirements failed validation: {e}")
        return False
    
    # Test invalid job requirements
    invalid_requirements = {
        "required_skills": [],  # Empty required skills
        "experience_level": "invalid_level",  # Invalid enum value
        "min_match_score": 1.5  # Out of range
    }
    
    try:
        requirements = JobRequirements(**invalid_requirements)
        print("✗ Invalid job requirements should have failed validation")
        return False
    except Exception as e:
        print("✓ Invalid job requirements correctly failed validation")
    
    return True

def test_validation_service():
    """Test validation service with detailed error reporting"""
    print("\nTesting Validation Service...")
    
    validation_service = ValidationService()
    
    # Test with invalid resume match request
    invalid_request = {
        "resume": {
            "name": "",
            "email": "invalid-email",
            "skills": [],
            "experience": []
        }
    }
    
    validated_request, errors = validation_service.validate_resume_match_request(invalid_request)
    
    if validated_request is None and len(errors) > 0:
        print("✓ Validation service correctly identified errors")
        print(f"  Found {len(errors)} validation errors:")
        for error in errors[:3]:  # Show first 3 errors
            print(f"    - {error.field}: {error.message}")
    else:
        print("✗ Validation service should have found errors")
        return False
    
    return True

def test_enum_values():
    """Test enum value validation"""
    print("\nTesting Enum Values...")
    
    # Test skill levels
    valid_skill = {
        "name": "Python",
        "level": "advanced",
        "years_experience": 5
    }
    
    try:
        from schemas import Skill
        skill = Skill(**valid_skill)
        print("✓ Valid skill level enum passed")
    except Exception as e:
        print(f"✗ Valid skill level failed: {e}")
        return False
    
    # Test invalid skill level
    invalid_skill = {
        "name": "Python", 
        "level": "invalid_level",
        "years_experience": 5
    }
    
    try:
        skill = Skill(**invalid_skill)
        print("✗ Invalid skill level should have failed")
        return False
    except Exception as e:
        print("✓ Invalid skill level correctly failed")
    
    return True

def main():
    """Run all validation tests"""
    print("Running Schema Validation Tests")
    print("=" * 40)
    
    tests = [
        test_resume_validation,
        test_job_requirements_validation,
        test_validation_service,
        test_enum_values
    ]
    
    passed = 0
    total = len(tests)
    
    for test in tests:
        if test():
            passed += 1
    
    print("\n" + "=" * 40)
    print(f"Test Results: {passed}/{total} tests passed")
    
    if passed == total:
        print("✓ All schema validation tests passed!")
        return True
    else:
        print("✗ Some tests failed")
        return False

if __name__ == "__main__":
    main()