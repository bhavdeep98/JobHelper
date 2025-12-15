#!/usr/bin/env python3
"""
Integration validation script for JobHelper system integration.

This script validates that the external API integration is properly set up
and can work with the existing JobHelper system.
"""

import sys
import os
from unittest.mock import Mock
from typing import Dict, Any

# Add paths for imports
sys.path.append(os.path.dirname(__file__))
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'backend'))

def validate_imports() -> Dict[str, Any]:
    """Validate that all required imports work correctly."""
    results = {"status": "success", "imports": {}, "errors": []}
    
    try:
        # Test JobHelper integration service import
        from services.jobhelper_integration import JobHelperIntegrationService
        results["imports"]["jobhelper_integration"] = "success"
    except Exception as e:
        results["imports"]["jobhelper_integration"] = f"failed: {e}"
        results["errors"].append(f"JobHelper integration import failed: {e}")
    
    try:
        # Test recommendation engine import
        from services.recommendation_engine import RecommendationEngine
        results["imports"]["recommendation_engine"] = "success"
    except Exception as e:
        results["imports"]["recommendation_engine"] = f"failed: {e}"
        results["errors"].append(f"Recommendation engine import failed: {e}")
    
    try:
        # Test backend models import
        import models as backend_models
        if hasattr(backend_models, 'PortfolioCompany'):
            results["imports"]["backend_models"] = "success"
        else:
            results["imports"]["backend_models"] = "partial - missing PortfolioCompany"
    except Exception as e:
        results["imports"]["backend_models"] = f"failed: {e}"
        results["errors"].append(f"Backend models import failed: {e}")
    
    try:
        # Test schema imports
        from schemas.resume import ResumeData, Skill, Experience
        from schemas.responses import CompanyMatch, MatchExplanation
        results["imports"]["schemas"] = "success"
    except Exception as e:
        results["imports"]["schemas"] = f"failed: {e}"
        results["errors"].append(f"Schema imports failed: {e}")
    
    if results["errors"]:
        results["status"] = "error"
    
    return results


def validate_integration_logic() -> Dict[str, Any]:
    """Validate integration logic without database connection."""
    results = {"status": "success", "tests": {}, "errors": []}
    
    try:
        from services.jobhelper_integration import JobHelperIntegrationService
        from schemas.resume import ResumeData, Skill, Experience, CareerPreferences
        
        # Create mock database session
        mock_db = Mock()
        service = JobHelperIntegrationService(mock_db)
        
        # Test resume adaptation
        sample_resume = ResumeData(
            name="Test User",
            email="test@example.com",
            skills=[
                Skill(name="Python", level="advanced", years_experience=3),
                Skill(name="React", level="intermediate", years_experience=2)
            ],
            experience=[
                Experience(
                    title="Software Engineer",
                    company="TechCorp",
                    duration="2 years",
                    description="Built web applications"
                )
            ],
            preferences=CareerPreferences(
                remote_work=True,
                company_stage=["series-a"],
                industry_preferences=["Tech"]
            )
        )
        
        user_data = service.adapt_resume_to_user_format(sample_resume)
        
        # Validate conversion
        if user_data["email"] == "test@example.com":
            results["tests"]["resume_adaptation"] = "success"
        else:
            results["tests"]["resume_adaptation"] = "failed - email mismatch"
            results["errors"].append("Resume adaptation failed")
        
        if user_data["skills"] == ["Python", "React"]:
            results["tests"]["skill_conversion"] = "success"
        else:
            results["tests"]["skill_conversion"] = "failed - skill conversion error"
            results["errors"].append("Skill conversion failed")
        
        if user_data["preferences"]["remote"] == True:
            results["tests"]["preference_conversion"] = "success"
        else:
            results["tests"]["preference_conversion"] = "failed - preference conversion error"
            results["errors"].append("Preference conversion failed")
        
    except Exception as e:
        results["status"] = "error"
        results["errors"].append(f"Integration logic validation failed: {e}")
    
    if results["errors"]:
        results["status"] = "error"
    
    return results


def validate_recommendation_engine_integration() -> Dict[str, Any]:
    """Validate recommendation engine integration."""
    results = {"status": "success", "tests": {}, "errors": []}
    
    try:
        from services.recommendation_engine import RecommendationEngine
        from models import APIKey
        
        # Create mock objects
        mock_db = Mock()
        mock_api_key = Mock()
        mock_api_key.id = 1
        
        # Test engine initialization
        engine = RecommendationEngine(mock_db, mock_api_key)
        
        if hasattr(engine, 'integration_service'):
            results["tests"]["integration_service_init"] = "success"
        else:
            results["tests"]["integration_service_init"] = "failed - no integration service"
            results["errors"].append("Integration service not initialized in recommendation engine")
        
        # Test conversion method exists
        if hasattr(engine, '_convert_jobhelper_match_to_api_format'):
            results["tests"]["conversion_method"] = "success"
        else:
            results["tests"]["conversion_method"] = "failed - missing conversion method"
            results["errors"].append("JobHelper match conversion method missing")
        
    except Exception as e:
        results["status"] = "error"
        results["errors"].append(f"Recommendation engine integration validation failed: {e}")
    
    if results["errors"]:
        results["status"] = "error"
    
    return results


def validate_api_endpoints() -> Dict[str, Any]:
    """Validate API endpoint integration."""
    results = {"status": "success", "tests": {}, "errors": []}
    
    try:
        from routers.integration import router
        
        # Check that integration router exists
        if router:
            results["tests"]["integration_router"] = "success"
        else:
            results["tests"]["integration_router"] = "failed - router not found"
            results["errors"].append("Integration router not found")
        
        # Check router has expected endpoints
        route_paths = [route.path for route in router.routes]
        expected_paths = [
            "/v1/integration/health",
            "/v1/integration/companies/{company_id}/enrichment",
            "/v1/integration/validation/data-consistency"
        ]
        
        missing_paths = []
        for path in expected_paths:
            if not any(path in route_path for route_path in route_paths):
                missing_paths.append(path)
        
        if not missing_paths:
            results["tests"]["endpoint_coverage"] = "success"
        else:
            results["tests"]["endpoint_coverage"] = f"failed - missing: {missing_paths}"
            results["errors"].append(f"Missing integration endpoints: {missing_paths}")
        
    except Exception as e:
        results["status"] = "error"
        results["errors"].append(f"API endpoint validation failed: {e}")
    
    if results["errors"]:
        results["status"] = "error"
    
    return results


def main():
    """Run all validation tests."""
    print("🔍 Validating JobHelper Integration...")
    print("=" * 50)
    
    # Run validation tests
    import_results = validate_imports()
    logic_results = validate_integration_logic()
    engine_results = validate_recommendation_engine_integration()
    api_results = validate_api_endpoints()
    
    # Print results
    print("\n📦 Import Validation:")
    for module, status in import_results["imports"].items():
        status_icon = "✅" if "success" in status else "❌"
        print(f"  {status_icon} {module}: {status}")
    
    print("\n🔧 Integration Logic Validation:")
    for test, status in logic_results["tests"].items():
        status_icon = "✅" if "success" in status else "❌"
        print(f"  {status_icon} {test}: {status}")
    
    print("\n🤖 Recommendation Engine Integration:")
    for test, status in engine_results["tests"].items():
        status_icon = "✅" if "success" in status else "❌"
        print(f"  {status_icon} {test}: {status}")
    
    print("\n🌐 API Endpoint Integration:")
    for test, status in api_results["tests"].items():
        status_icon = "✅" if "success" in status else "❌"
        print(f"  {status_icon} {test}: {status}")
    
    # Overall status
    all_results = [import_results, logic_results, engine_results, api_results]
    overall_errors = []
    for result in all_results:
        overall_errors.extend(result.get("errors", []))
    
    print("\n" + "=" * 50)
    if not overall_errors:
        print("🎉 All integration validations passed!")
        print("\n✅ The external API is properly integrated with JobHelper system")
        print("✅ Resume data conversion works correctly")
        print("✅ Recommendation engine uses JobHelper matching logic")
        print("✅ Integration endpoints are available")
        return 0
    else:
        print("❌ Integration validation failed!")
        print("\nErrors found:")
        for error in overall_errors:
            print(f"  • {error}")
        return 1


if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)