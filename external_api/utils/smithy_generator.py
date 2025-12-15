"""
Smithy schema generation and OpenAPI documentation utilities.

This module provides functionality to generate OpenAPI documentation from
Smithy IDL definitions and integrate it with the FastAPI application.
"""

import json
import os
import subprocess
import logging
from pathlib import Path
from typing import Dict, Any, Optional
from fastapi import FastAPI
from fastapi.openapi.utils import get_openapi

logger = logging.getLogger(__name__)

class SmithyGenerator:
    """Utility class for Smithy schema generation and OpenAPI integration"""
    
    def __init__(self, smithy_dir: str = "smithy", build_dir: str = "build"):
        """
        Initialize the Smithy generator.
        
        Args:
            smithy_dir: Directory containing Smithy IDL files
            build_dir: Directory for build outputs
        """
        self.smithy_dir = Path(smithy_dir)
        self.build_dir = Path(build_dir)
        self.openapi_spec: Optional[Dict[str, Any]] = None
        
    def check_smithy_cli(self) -> bool:
        """
        Check if Smithy CLI is available.
        
        Returns:
            True if Smithy CLI is available, False otherwise
        """
        try:
            result = subprocess.run(
                ["smithy", "--version"], 
                capture_output=True, 
                text=True, 
                timeout=10
            )
            return result.returncode == 0
        except (subprocess.TimeoutExpired, FileNotFoundError):
            return False
    
    def generate_openapi_from_smithy(self) -> Optional[Dict[str, Any]]:
        """
        Generate OpenAPI specification from Smithy IDL files.
        
        Returns:
            OpenAPI specification as dictionary, or None if generation fails
        """
        try:
            # Check if Smithy CLI is available
            if not self.check_smithy_cli():
                logger.warning("Smithy CLI not available, using fallback OpenAPI generation")
                return self._generate_fallback_openapi()
            
            # Run smithy build command
            build_config_path = Path("smithy-build.json")
            if not build_config_path.exists():
                logger.error("smithy-build.json not found")
                return self._generate_fallback_openapi()
            
            # Execute smithy build
            result = subprocess.run(
                ["smithy", "build"],
                cwd=Path.cwd(),
                capture_output=True,
                text=True,
                timeout=60
            )
            
            if result.returncode != 0:
                logger.error(f"Smithy build failed: {result.stderr}")
                return self._generate_fallback_openapi()
            
            # Look for generated OpenAPI file
            openapi_file = self.build_dir / "smithy" / "openapi" / "ExternalJobMatchingAPI.openapi.json"
            
            if openapi_file.exists():
                with open(openapi_file, 'r') as f:
                    self.openapi_spec = json.load(f)
                logger.info("Successfully generated OpenAPI from Smithy")
                return self.openapi_spec
            else:
                logger.warning("Generated OpenAPI file not found, using fallback")
                return self._generate_fallback_openapi()
                
        except subprocess.TimeoutExpired:
            logger.error("Smithy build timed out")
            return self._generate_fallback_openapi()
        except Exception as e:
            logger.error(f"Error generating OpenAPI from Smithy: {e}")
            return self._generate_fallback_openapi()
    
    def _generate_fallback_openapi(self) -> Dict[str, Any]:
        """
        Generate fallback OpenAPI specification when Smithy CLI is not available.
        
        Returns:
            Fallback OpenAPI specification
        """
        logger.info("Generating fallback OpenAPI specification")
        
        return {
            "openapi": "3.0.2",
            "info": {
                "title": "JobHelper External API",
                "description": "External API for third-party access to JobHelper's intelligent job matching capabilities. Provides resume matching, job search, and recommendation feedback functionality with comprehensive error handling and rate limiting.",
                "version": "1.0.0",
                "contact": {
                    "name": "JobHelper API Support",
                    "email": "api-support@jobhelper.com"
                },
                "license": {
                    "name": "Proprietary",
                    "url": "https://jobhelper.com/license"
                }
            },
            "servers": [
                {
                    "url": "https://api.jobhelper.com",
                    "description": "Production server"
                },
                {
                    "url": "https://staging-api.jobhelper.com",
                    "description": "Staging server"
                },
                {
                    "url": "http://localhost:8001",
                    "description": "Development server"
                }
            ],
            "security": [
                {
                    "ApiKeyAuth": []
                }
            ],
            "components": {
                "securitySchemes": {
                    "ApiKeyAuth": {
                        "type": "apiKey",
                        "in": "header",
                        "name": "X-API-Key",
                        "description": "API key for authentication. Contact support to obtain an API key."
                    }
                }
            },
            "tags": [
                {
                    "name": "matching",
                    "description": "Resume and job matching operations"
                },
                {
                    "name": "feedback",
                    "description": "Recommendation feedback and learning system"
                },
                {
                    "name": "async",
                    "description": "Asynchronous operation status tracking"
                },
                {
                    "name": "health",
                    "description": "Service health and monitoring"
                }
            ],
            "paths": {
                "/v1/match/resume": {
                    "post": {
                        "tags": ["matching"],
                        "summary": "Match resume to companies",
                        "description": "Match structured resume data against companies in the database and return ranked results with detailed explanations.",
                        "operationId": "MatchResumeToJobs",
                        "security": [{"ApiKeyAuth": []}],
                        "parameters": [
                            {
                                "name": "max_results",
                                "in": "query",
                                "description": "Maximum number of results to return (1-100)",
                                "schema": {
                                    "type": "integer",
                                    "minimum": 1,
                                    "maximum": 100,
                                    "default": 20
                                }
                            },
                            {
                                "name": "min_score_threshold",
                                "in": "query",
                                "description": "Minimum match score threshold (0.0-100.0)",
                                "schema": {
                                    "type": "number",
                                    "minimum": 0.0,
                                    "maximum": 100.0,
                                    "default": 30.0
                                }
                            }
                        ],
                        "requestBody": {
                            "required": True,
                            "content": {
                                "application/json": {
                                    "schema": {"$ref": "#/components/schemas/ResumeData"}
                                }
                            }
                        },
                        "responses": {
                            "200": {
                                "description": "Successful resume matching",
                                "content": {
                                    "application/json": {
                                        "schema": {"$ref": "#/components/schemas/ResumeMatchResponse"}
                                    }
                                }
                            },
                            "400": {"$ref": "#/components/responses/ValidationError"},
                            "401": {"$ref": "#/components/responses/AuthenticationError"},
                            "429": {"$ref": "#/components/responses/RateLimitError"},
                            "500": {"$ref": "#/components/responses/InternalServerError"}
                        }
                    }
                },
                "/v1/search/jobs": {
                    "post": {
                        "tags": ["matching"],
                        "summary": "Search companies by job requirements",
                        "description": "Search for companies based on specific job requirements and criteria.",
                        "operationId": "SearchJobsByRequirements",
                        "security": [{"ApiKeyAuth": []}],
                        "requestBody": {
                            "required": True,
                            "content": {
                                "application/json": {
                                    "schema": {"$ref": "#/components/schemas/JobSearchRequest"}
                                }
                            }
                        },
                        "responses": {
                            "200": {
                                "description": "Successful job search",
                                "content": {
                                    "application/json": {
                                        "schema": {"$ref": "#/components/schemas/JobSearchResponse"}
                                    }
                                }
                            },
                            "400": {"$ref": "#/components/responses/ValidationError"},
                            "401": {"$ref": "#/components/responses/AuthenticationError"},
                            "429": {"$ref": "#/components/responses/RateLimitError"},
                            "500": {"$ref": "#/components/responses/InternalServerError"}
                        }
                    }
                },
                "/v1/feedback": {
                    "post": {
                        "tags": ["feedback"],
                        "summary": "Provide feedback on recommendations",
                        "description": "Submit feedback on recommendation results to improve future matching quality.",
                        "operationId": "ProvideFeedback",
                        "security": [{"ApiKeyAuth": []}],
                        "requestBody": {
                            "required": True,
                            "content": {
                                "application/json": {
                                    "schema": {"$ref": "#/components/schemas/FeedbackRequest"}
                                }
                            }
                        },
                        "responses": {
                            "200": {
                                "description": "Feedback processed successfully",
                                "content": {
                                    "application/json": {
                                        "schema": {"$ref": "#/components/schemas/FeedbackResponse"}
                                    }
                                }
                            },
                            "400": {"$ref": "#/components/responses/ValidationError"},
                            "401": {"$ref": "#/components/responses/AuthenticationError"},
                            "404": {"$ref": "#/components/responses/NotFoundError"},
                            "429": {"$ref": "#/components/responses/RateLimitError"},
                            "500": {"$ref": "#/components/responses/InternalServerError"}
                        }
                    }
                },
                "/v1/status/{requestId}": {
                    "get": {
                        "tags": ["async"],
                        "summary": "Get async operation status",
                        "description": "Get the status of an asynchronous recommendation operation.",
                        "operationId": "GetRecommendationStatus",
                        "security": [{"ApiKeyAuth": []}],
                        "parameters": [
                            {
                                "name": "requestId",
                                "in": "path",
                                "required": True,
                                "description": "Unique request ID for async operation",
                                "schema": {"type": "string"}
                            }
                        ],
                        "responses": {
                            "200": {
                                "description": "Status retrieved successfully",
                                "content": {
                                    "application/json": {
                                        "schema": {"$ref": "#/components/schemas/AsyncStatusResponse"}
                                    }
                                }
                            },
                            "401": {"$ref": "#/components/responses/AuthenticationError"},
                            "404": {"$ref": "#/components/responses/NotFoundError"},
                            "429": {"$ref": "#/components/responses/RateLimitError"},
                            "500": {"$ref": "#/components/responses/InternalServerError"}
                        }
                    }
                },
                "/v1/feedback/stats": {
                    "get": {
                        "tags": ["feedback"],
                        "summary": "Get feedback statistics",
                        "description": "Get aggregated feedback statistics for the authenticated API key.",
                        "operationId": "GetFeedbackStatistics",
                        "security": [{"ApiKeyAuth": []}],
                        "responses": {
                            "200": {
                                "description": "Statistics retrieved successfully",
                                "content": {
                                    "application/json": {
                                        "schema": {"$ref": "#/components/schemas/FeedbackStatsResponse"}
                                    }
                                }
                            },
                            "401": {"$ref": "#/components/responses/AuthenticationError"},
                            "429": {"$ref": "#/components/responses/RateLimitError"},
                            "500": {"$ref": "#/components/responses/InternalServerError"}
                        }
                    }
                },
                "/health": {
                    "get": {
                        "tags": ["health"],
                        "summary": "Basic health check",
                        "description": "Basic health check endpoint for service monitoring.",
                        "operationId": "GetHealthStatus",
                        "responses": {
                            "200": {
                                "description": "Service is healthy",
                                "content": {
                                    "application/json": {
                                        "schema": {"$ref": "#/components/schemas/HealthResponse"}
                                    }
                                }
                            }
                        }
                    }
                },
                "/health/detailed": {
                    "get": {
                        "tags": ["health"],
                        "summary": "Detailed health check",
                        "description": "Detailed health check with individual service component status.",
                        "operationId": "GetDetailedHealthStatus",
                        "responses": {
                            "200": {
                                "description": "Detailed health status",
                                "content": {
                                    "application/json": {
                                        "schema": {"$ref": "#/components/schemas/DetailedHealthResponse"}
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }
    
    def get_openapi_spec(self) -> Dict[str, Any]:
        """
        Get the OpenAPI specification, generating it if necessary.
        
        Returns:
            OpenAPI specification dictionary
        """
        if self.openapi_spec is None:
            self.openapi_spec = self.generate_openapi_from_smithy()
        
        return self.openapi_spec or self._generate_fallback_openapi()
    
    def integrate_with_fastapi(self, app: FastAPI) -> None:
        """
        Integrate Smithy-generated OpenAPI spec with FastAPI application.
        
        Args:
            app: FastAPI application instance
        """
        try:
            # Get the Smithy-generated OpenAPI spec
            smithy_spec = self.get_openapi_spec()
            
            # Create a custom OpenAPI function that merges Smithy spec with FastAPI
            def custom_openapi():
                if app.openapi_schema:
                    return app.openapi_schema
                
                # Get FastAPI's auto-generated OpenAPI spec
                fastapi_spec = get_openapi(
                    title=smithy_spec.get("info", {}).get("title", "JobHelper External API"),
                    version=smithy_spec.get("info", {}).get("version", "1.0.0"),
                    description=smithy_spec.get("info", {}).get("description", ""),
                    routes=app.routes,
                )
                
                # Merge Smithy spec with FastAPI spec
                merged_spec = self._merge_openapi_specs(smithy_spec, fastapi_spec)
                
                app.openapi_schema = merged_spec
                return app.openapi_schema
            
            # Replace FastAPI's OpenAPI function with our custom one
            app.openapi = custom_openapi
            
            logger.info("Successfully integrated Smithy OpenAPI spec with FastAPI")
            
        except Exception as e:
            logger.error(f"Failed to integrate Smithy spec with FastAPI: {e}")
            # Fall back to default FastAPI OpenAPI generation
    
    def _merge_openapi_specs(self, smithy_spec: Dict[str, Any], fastapi_spec: Dict[str, Any]) -> Dict[str, Any]:
        """
        Merge Smithy-generated OpenAPI spec with FastAPI-generated spec.
        
        Args:
            smithy_spec: OpenAPI spec from Smithy
            fastapi_spec: OpenAPI spec from FastAPI
            
        Returns:
            Merged OpenAPI specification
        """
        # Start with Smithy spec as base (it has better structure and documentation)
        merged = smithy_spec.copy()
        
        # Merge components schemas from FastAPI (these are generated from Pydantic models)
        if "components" not in merged:
            merged["components"] = {}
        
        if "schemas" not in merged["components"]:
            merged["components"]["schemas"] = {}
        
        # Add FastAPI's Pydantic model schemas
        fastapi_schemas = fastapi_spec.get("components", {}).get("schemas", {})
        merged["components"]["schemas"].update(fastapi_schemas)
        
        # Add common error response schemas
        merged["components"]["schemas"].update({
            "ValidationError": {
                "type": "object",
                "properties": {
                    "error": {
                        "type": "object",
                        "properties": {
                            "code": {"type": "string", "example": "VALIDATION_ERROR"},
                            "message": {"type": "string"},
                            "details": {
                                "type": "object",
                                "properties": {
                                    "field_errors": {
                                        "type": "array",
                                        "items": {
                                            "type": "object",
                                            "properties": {
                                                "field": {"type": "string"},
                                                "message": {"type": "string"},
                                                "expected_format": {"type": "string"}
                                            }
                                        }
                                    },
                                    "correlation_id": {"type": "string"}
                                }
                            }
                        }
                    }
                }
            }
        })
        
        # Add common error responses
        merged["components"]["responses"] = {
            "ValidationError": {
                "description": "Validation error",
                "content": {
                    "application/json": {
                        "schema": {"$ref": "#/components/schemas/ValidationError"}
                    }
                }
            },
            "AuthenticationError": {
                "description": "Authentication failed",
                "content": {
                    "application/json": {
                        "schema": {
                            "type": "object",
                            "properties": {
                                "error": {
                                    "type": "object",
                                    "properties": {
                                        "code": {"type": "string", "example": "AUTHENTICATION_ERROR"},
                                        "message": {"type": "string"},
                                        "correlation_id": {"type": "string"}
                                    }
                                }
                            }
                        }
                    }
                }
            },
            "RateLimitError": {
                "description": "Rate limit exceeded",
                "content": {
                    "application/json": {
                        "schema": {
                            "type": "object",
                            "properties": {
                                "error": {
                                    "type": "object",
                                    "properties": {
                                        "code": {"type": "string", "example": "RATE_LIMIT_ERROR"},
                                        "message": {"type": "string"},
                                        "retry_after": {"type": "integer"},
                                        "correlation_id": {"type": "string"}
                                    }
                                }
                            }
                        }
                    }
                }
            },
            "NotFoundError": {
                "description": "Resource not found",
                "content": {
                    "application/json": {
                        "schema": {
                            "type": "object",
                            "properties": {
                                "error": {
                                    "type": "object",
                                    "properties": {
                                        "code": {"type": "string", "example": "NOT_FOUND_ERROR"},
                                        "message": {"type": "string"},
                                        "resource_type": {"type": "string"},
                                        "resource_id": {"type": "string"},
                                        "correlation_id": {"type": "string"}
                                    }
                                }
                            }
                        }
                    }
                }
            },
            "InternalServerError": {
                "description": "Internal server error",
                "content": {
                    "application/json": {
                        "schema": {
                            "type": "object",
                            "properties": {
                                "error": {
                                    "type": "object",
                                    "properties": {
                                        "code": {"type": "string", "example": "INTERNAL_SERVER_ERROR"},
                                        "message": {"type": "string"},
                                        "correlation_id": {"type": "string"}
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }
        
        return merged


# Global instance
smithy_generator = SmithyGenerator()


def setup_smithy_documentation(app: FastAPI) -> None:
    """
    Set up Smithy-based documentation for the FastAPI application.
    
    Args:
        app: FastAPI application instance
    """
    try:
        smithy_generator.integrate_with_fastapi(app)
        logger.info("Smithy documentation setup completed")
    except Exception as e:
        logger.error(f"Failed to setup Smithy documentation: {e}")


def get_smithy_openapi_spec() -> Dict[str, Any]:
    """
    Get the current Smithy-generated OpenAPI specification.
    
    Returns:
        OpenAPI specification dictionary
    """
    return smithy_generator.get_openapi_spec()