"""
Test script for Smithy integration functionality.

This script tests the Smithy documentation generation and integration
with FastAPI to ensure all components are working correctly.
"""

import sys
import json
from pathlib import Path

# Add external_api to path
sys.path.insert(0, str(Path(__file__).parent))

from utils.smithy_generator import smithy_generator, get_smithy_openapi_spec
from routers.documentation import router as doc_router
from main import app


def test_smithy_generator():
    """Test the Smithy generator functionality"""
    print("🧪 Testing Smithy Generator...")
    
    # Test OpenAPI spec generation
    spec = smithy_generator.get_openapi_spec()
    
    assert spec is not None, "OpenAPI spec should not be None"
    assert "openapi" in spec, "Spec should have openapi version"
    assert "info" in spec, "Spec should have info section"
    assert "paths" in spec, "Spec should have paths section"
    
    # Check required paths
    required_paths = [
        "/v1/match/resume",
        "/v1/search/jobs", 
        "/v1/feedback",
        "/v1/status/{requestId}",
        "/v1/feedback/stats",
        "/health",
        "/health/detailed"
    ]
    
    for path in required_paths:
        assert path in spec["paths"], f"Path {path} should be in OpenAPI spec"
    
    print(f"✅ OpenAPI spec generated with {len(spec['paths'])} paths")
    return spec


def test_documentation_router():
    """Test the documentation router"""
    print("🧪 Testing Documentation Router...")
    
    # Check that router has expected routes
    routes = doc_router.routes
    route_paths = [route.path for route in routes]
    
    expected_routes = [
        "/docs/",
        "/docs/openapi.json",
        "/docs/smithy",
        "/docs/redoc",
        "/docs/swagger"
    ]
    
    for expected_route in expected_routes:
        assert expected_route in route_paths, f"Route {expected_route} should exist"
    
    print(f"✅ Documentation router has {len(routes)} routes")
    return routes


def test_fastapi_integration():
    """Test FastAPI integration with Smithy"""
    print("🧪 Testing FastAPI Integration...")
    
    # Check that app has all expected routes
    all_routes = app.routes
    route_paths = [getattr(route, 'path', str(route)) for route in all_routes]
    
    # Check for documentation routes
    doc_routes = [path for path in route_paths if path.startswith('/docs')]
    assert len(doc_routes) >= 5, f"Should have at least 5 documentation routes, got {len(doc_routes)}"
    
    # Check for API routes
    api_routes = [path for path in route_paths if path.startswith('/v1')]
    assert len(api_routes) >= 5, f"Should have at least 5 API routes, got {len(api_routes)}"
    
    print(f"✅ FastAPI app has {len(all_routes)} total routes")
    print(f"   - {len(doc_routes)} documentation routes")
    print(f"   - {len(api_routes)} API routes")
    
    return all_routes


def test_openapi_spec_content():
    """Test the content of the generated OpenAPI spec"""
    print("🧪 Testing OpenAPI Spec Content...")
    
    spec = get_smithy_openapi_spec()
    
    # Test info section
    info = spec.get("info", {})
    assert info.get("title") == "JobHelper External API", "Title should match"
    assert info.get("version") == "1.0.0", "Version should match"
    assert "description" in info, "Should have description"
    
    # Test security
    assert "security" in spec, "Should have security definitions"
    security_schemes = spec.get("components", {}).get("securitySchemes", {})
    assert "ApiKeyAuth" in security_schemes, "Should have API key authentication"
    
    # Test tags
    tags = spec.get("tags", [])
    tag_names = [tag["name"] for tag in tags]
    expected_tags = ["matching", "feedback", "async", "health"]
    for expected_tag in expected_tags:
        assert expected_tag in tag_names, f"Should have {expected_tag} tag"
    
    # Test servers
    servers = spec.get("servers", [])
    assert len(servers) >= 1, "Should have at least one server"
    
    print("✅ OpenAPI spec content validation passed")
    return spec


def test_smithy_file_exists():
    """Test that Smithy IDL file exists and is readable"""
    print("🧪 Testing Smithy IDL File...")
    
    smithy_file = Path(__file__).parent / "smithy" / "external-api.smithy"
    assert smithy_file.exists(), f"Smithy file should exist at {smithy_file}"
    
    # Read and basic validation
    content = smithy_file.read_text()
    assert "$version" in content, "Should have version declaration"
    assert "namespace com.jobhelper.external.api" in content, "Should have correct namespace"
    assert "service ExternalJobMatchingAPI" in content, "Should have service definition"
    
    print(f"✅ Smithy IDL file exists and is valid ({len(content)} characters)")
    return content


def test_smithy_build_config():
    """Test that Smithy build configuration exists"""
    print("🧪 Testing Smithy Build Config...")
    
    build_file = Path(__file__).parent / "smithy-build.json"
    assert build_file.exists(), f"Smithy build config should exist at {build_file}"
    
    # Parse and validate
    config = json.loads(build_file.read_text())
    assert "version" in config, "Should have version"
    assert "sources" in config, "Should have sources"
    assert "plugins" in config, "Should have plugins"
    assert "openapi" in config["plugins"], "Should have OpenAPI plugin"
    
    print("✅ Smithy build configuration is valid")
    return config


def main():
    """Run all tests"""
    print("🚀 Starting Smithy Integration Tests...\n")
    
    try:
        # Run all tests
        test_smithy_file_exists()
        test_smithy_build_config()
        test_smithy_generator()
        test_documentation_router()
        test_fastapi_integration()
        test_openapi_spec_content()
        
        print("\n🎉 All Smithy integration tests passed!")
        print("\n📋 Summary:")
        print("   ✅ Smithy IDL file is valid")
        print("   ✅ Smithy build configuration is correct")
        print("   ✅ OpenAPI generation works (with fallback)")
        print("   ✅ Documentation router is functional")
        print("   ✅ FastAPI integration is working")
        print("   ✅ Generated OpenAPI spec is valid")
        
        print("\n🔗 Available Documentation Endpoints:")
        print("   📖 Documentation Index: /docs/")
        print("   🔧 Swagger UI: /docs/swagger")
        print("   📚 ReDoc: /docs/redoc")
        print("   📄 OpenAPI JSON: /docs/openapi.json")
        print("   ⚙️ Smithy IDL: /docs/smithy")
        
        return True
        
    except Exception as e:
        print(f"\n❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)