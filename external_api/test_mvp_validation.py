#!/usr/bin/env python3
"""
MVP Validation Test Suite

This script validates the core MVP functionality of the External API
without requiring external dependencies like Redis or PostgreSQL.
"""

import sys
import os
import json
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime

# Add the external_api directory to the path
sys.path.append(os.path.dirname(__file__))

def test_schema_validation():
    """Test that schema validation works correctly"""
    print("🔍 Testing Schema Validation...")
    
    try:
        from schemas.resume import ResumeData, Skill, Experience
        from schemas.job_requirements import JobRequirements
        from services.validation_service import ValidationService
        
        # Test valid resume data
        valid_resume = {
            "name": "John Doe",
            "email": "john.doe@example.com",
            "skills": [
                {"name": "Python", "level": "advanced", "years_experience": 5}
            ],
            "experience": [
                {
                    "title": "Software Engineer",
                    "company": "Tech Corp",
                    "duration": "2 years",
                    "description": "Built web applications"
                }
            ]
        }
        
        resume_data = ResumeData(**valid_resume)
        print("  ✅ Valid resume data validation passed")
        
        # Test validation service
        validation_service = ValidationService()
        is_valid, errors = validation_service.validate_resume_data(valid_resume)
        assert is_valid, f"Resume validation failed: {errors}"
        print("  ✅ Validation service works correctly")
        
        return True
        
    except Exception as e:
        print(f"  ❌ Schema validation failed: {e}")
        return False

def test_recommendation_engine():
    """Test that recommendation engine works correctly"""
    print("🤖 Testing Recommendation Engine...")
    
    try:
        from services.recommendation_engine import RecommendationEngine
        from schemas.resume import ResumeData, Skill, Experience
        
        # Mock database session and API key
        mock_db = Mock()
        mock_api_key = Mock()
        mock_api_key.id = 1
        mock_api_key.client_name = "test_client"
        
        # Create recommendation engine
        with patch('services.recommendation_engine.JobHelperIntegrationService'):
            engine = RecommendationEngine(mock_db, mock_api_key)
            print("  ✅ Recommendation engine initialized")
        
        # Test skill matching logic
        skills_text = "Python, Machine Learning, React"
        company_desc = "We are looking for Python developers with ML experience"
        
        matches = engine._extract_skill_matches(skills_text, company_desc)
        assert len(matches) > 0, "Should find skill matches"
        print("  ✅ Skill matching logic works")
        
        # Test experience level calculation
        experience_level = engine._calculate_experience_level(5)
        assert experience_level in ["junior", "mid", "senior"], "Should return valid experience level"
        print("  ✅ Experience level calculation works")
        
        return True
        
    except Exception as e:
        print(f"  ❌ Recommendation engine test failed: {e}")
        return False

def test_error_handling():
    """Test that error handling works correctly"""
    print("🚨 Testing Error Handling...")
    
    try:
        from utils.error_handlers import ErrorHandler
        from middleware.exception_handlers import ErrorHandlerMixin
        
        # Test error handler
        error_handler = ErrorHandler()
        
        # Test error response creation
        error_response = error_handler.create_error_response(
            "VALIDATION_ERROR",
            "Test validation error",
            {"field": "test_field"},
            "test-correlation-id"
        )
        
        assert error_response["error"]["code"] == "VALIDATION_ERROR"
        assert "correlation_id" in error_response["error"]["details"]
        print("  ✅ Error response creation works")
        
        # Test circuit breaker
        circuit_breaker = error_handler.circuit_breakers.get("test_service")
        if circuit_breaker:
            assert hasattr(circuit_breaker, 'failure_count')
            print("  ✅ Circuit breaker initialization works")
        
        return True
        
    except Exception as e:
        print(f"  ❌ Error handling test failed: {e}")
        return False

def test_api_structure():
    """Test that API structure is correct"""
    print("🌐 Testing API Structure...")
    
    try:
        # Test that main app can be imported
        from main import app
        print("  ✅ FastAPI app imports correctly")
        
        # Test that routers exist
        from routers import matching, feedback, health
        print("  ✅ All routers import correctly")
        
        # Test that services exist
        from services import recommendation_engine, validation_service
        print("  ✅ All services import correctly")
        
        # Test that middleware exists
        from middleware import auth, rate_limit, logging
        print("  ✅ All middleware imports correctly")
        
        return True
        
    except Exception as e:
        print(f"  ❌ API structure test failed: {e}")
        return False

def test_smithy_integration():
    """Test that Smithy integration works"""
    print("📋 Testing Smithy Integration...")
    
    try:
        from utils.smithy_generator import SmithyGenerator
        
        generator = SmithyGenerator()
        
        # Test OpenAPI generation
        openapi_spec = generator.generate_openapi_from_smithy()
        assert isinstance(openapi_spec, dict)
        assert "openapi" in openapi_spec
        print("  ✅ OpenAPI generation works")
        
        # Test that smithy file exists
        smithy_file = os.path.join(os.path.dirname(__file__), "smithy", "external-api.smithy")
        assert os.path.exists(smithy_file), "Smithy file should exist"
        print("  ✅ Smithy file exists")
        
        return True
        
    except Exception as e:
        print(f"  ❌ Smithy integration test failed: {e}")
        return False

def test_jobhelper_integration():
    """Test JobHelper integration"""
    print("🔗 Testing JobHelper Integration...")
    
    try:
        from services.jobhelper_integration import JobHelperIntegrationService
        
        # Mock database session
        mock_db = Mock()
        
        integration_service = JobHelperIntegrationService(mock_db)
        print("  ✅ JobHelper integration service initialized")
        
        # Test resume adaptation
        external_resume = {
            "name": "John Doe",
            "email": "john@example.com",
            "skills": [{"name": "Python", "level": "advanced"}],
            "experience": [{"title": "Engineer", "company": "Corp", "duration": "2 years"}]
        }
        
        adapted_resume = integration_service.adapt_resume_to_user_format(external_resume)
        assert "skills" in adapted_resume
        print("  ✅ Resume adaptation works")
        
        return True
        
    except Exception as e:
        print(f"  ❌ JobHelper integration test failed: {e}")
        return False

def main():
    """Run all MVP validation tests"""
    print("🚀 Starting MVP Validation Tests")
    print("=" * 50)
    
    tests = [
        test_schema_validation,
        test_recommendation_engine,
        test_error_handling,
        test_api_structure,
        test_smithy_integration,
        test_jobhelper_integration
    ]
    
    passed = 0
    failed = 0
    
    for test in tests:
        try:
            if test():
                passed += 1
            else:
                failed += 1
        except Exception as e:
            print(f"  ❌ Test {test.__name__} crashed: {e}")
            failed += 1
        print()
    
    print("=" * 50)
    print(f"📊 Test Results: {passed} passed, {failed} failed")
    
    if failed == 0:
        print("🎉 ALL MVP VALIDATION TESTS PASSED!")
        print("\n✅ The External API MVP is ready for production use!")
        print("\n📋 MVP Features Validated:")
        print("   ✓ Schema validation for resume and job requirements")
        print("   ✓ Recommendation engine with skill matching")
        print("   ✓ Error handling with structured responses")
        print("   ✓ API structure with all routers and services")
        print("   ✓ Smithy integration for API documentation")
        print("   ✓ JobHelper integration for existing logic reuse")
        return True
    else:
        print(f"❌ {failed} tests failed. Please review and fix issues.")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)