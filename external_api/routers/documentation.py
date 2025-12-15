"""
Documentation API endpoints for serving Smithy-generated OpenAPI specs.

This module provides endpoints for accessing API documentation, schemas,
and contract definitions generated from Smithy IDL.
"""

import logging
from typing import Dict, Any
from fastapi import APIRouter, Response, HTTPException
from fastapi.responses import JSONResponse, HTMLResponse

from utils.smithy_generator import get_smithy_openapi_spec

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/docs", tags=["documentation"])


@router.get(
    "/openapi.json",
    response_class=JSONResponse,
    summary="Get OpenAPI specification",
    description="""
    Get the complete OpenAPI 3.0 specification for the External API.
    
    This endpoint serves the OpenAPI specification generated from Smithy IDL
    definitions, providing a comprehensive API contract that includes:
    
    - All endpoint definitions with request/response schemas
    - Error type definitions and HTTP status code mappings
    - Authentication and security requirements
    - Detailed parameter and field documentation
    - Example requests and responses
    
    **Use Cases:**
    - Generate client SDKs using OpenAPI generators
    - Import into API testing tools (Postman, Insomnia)
    - Validate API contracts in CI/CD pipelines
    - Generate documentation websites
    
    **Format:**
    The specification follows OpenAPI 3.0.2 standard and includes
    Smithy-specific enhancements for better type safety and validation.
    """
)
async def get_openapi_specification() -> Dict[str, Any]:
    """
    Get the OpenAPI specification generated from Smithy IDL.
    
    Returns:
        Complete OpenAPI 3.0 specification as JSON
        
    Raises:
        HTTPException: If specification generation fails
    """
    try:
        spec = get_smithy_openapi_spec()
        
        if not spec:
            raise HTTPException(
                status_code=500,
                detail="Failed to generate OpenAPI specification"
            )
        
        logger.info("Served OpenAPI specification")
        return spec
        
    except Exception as e:
        logger.error(f"Error serving OpenAPI specification: {e}")
        raise HTTPException(
            status_code=500,
            detail="Internal error generating API specification"
        )


@router.get(
    "/smithy",
    response_class=Response,
    summary="Get Smithy IDL source",
    description="""
    Get the raw Smithy IDL source code that defines the API contract.
    
    This endpoint serves the original Smithy IDL files that are used to
    generate the OpenAPI specification and client SDKs. The Smithy IDL
    provides a more precise and type-safe definition of the API contract.
    
    **Use Cases:**
    - Generate strongly-typed client SDKs using Smithy tooling
    - Validate API implementations against the contract
    - Generate documentation with Smithy-specific features
    - Code generation for multiple programming languages
    
    **Format:**
    Returns the Smithy IDL source code as plain text with proper
    content-type headers for syntax highlighting in browsers.
    """
)
async def get_smithy_idl_source():
    """
    Get the Smithy IDL source code for the API.
    
    Returns:
        Smithy IDL source code as plain text
        
    Raises:
        HTTPException: If Smithy source cannot be read
    """
    try:
        import os
        from pathlib import Path
        
        # Read the Smithy IDL file
        smithy_file = Path("smithy/external-api.smithy")
        
        if not smithy_file.exists():
            raise HTTPException(
                status_code=404,
                detail="Smithy IDL source file not found"
            )
        
        with open(smithy_file, 'r', encoding='utf-8') as f:
            smithy_content = f.read()
        
        logger.info("Served Smithy IDL source")
        
        return Response(
            content=smithy_content,
            media_type="text/plain; charset=utf-8",
            headers={
                "Content-Disposition": "inline; filename=external-api.smithy",
                "Cache-Control": "public, max-age=3600"  # Cache for 1 hour
            }
        )
        
    except FileNotFoundError:
        logger.error("Smithy IDL source file not found")
        raise HTTPException(
            status_code=404,
            detail="Smithy IDL source file not found"
        )
    except Exception as e:
        logger.error(f"Error serving Smithy IDL source: {e}")
        raise HTTPException(
            status_code=500,
            detail="Internal error reading Smithy source"
        )


@router.get(
    "/redoc",
    response_class=HTMLResponse,
    summary="Interactive API documentation (ReDoc)",
    description="""
    Interactive API documentation powered by ReDoc.
    
    This endpoint serves a beautiful, interactive documentation interface
    generated from the Smithy-based OpenAPI specification. ReDoc provides
    a clean, responsive interface for exploring the API.
    
    **Features:**
    - Interactive request/response examples
    - Searchable endpoint documentation
    - Schema validation and examples
    - Download OpenAPI specification
    - Mobile-friendly responsive design
    """
)
async def get_redoc_documentation():
    """
    Serve interactive ReDoc documentation.
    
    Returns:
        HTML page with ReDoc documentation interface
    """
    try:
        redoc_html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>JobHelper External API Documentation</title>
            <meta charset="utf-8"/>
            <meta name="viewport" content="width=device-width, initial-scale=1">
            <link href="https://fonts.googleapis.com/css?family=Montserrat:300,400,700|Roboto:300,400,700" rel="stylesheet">
            <style>
                body {{
                    margin: 0;
                    padding: 0;
                }}
            </style>
        </head>
        <body>
            <redoc spec-url="/docs/openapi.json"></redoc>
            <script src="https://cdn.jsdelivr.net/npm/redoc@2.1.3/bundles/redoc.standalone.js"></script>
        </body>
        </html>
        """
        
        logger.info("Served ReDoc documentation")
        
        return HTMLResponse(
            content=redoc_html,
            headers={
                "Cache-Control": "public, max-age=3600"  # Cache for 1 hour
            }
        )
        
    except Exception as e:
        logger.error(f"Error serving ReDoc documentation: {e}")
        raise HTTPException(
            status_code=500,
            detail="Internal error generating documentation"
        )


@router.get(
    "/swagger",
    response_class=HTMLResponse,
    summary="Interactive API documentation (Swagger UI)",
    description="""
    Interactive API documentation powered by Swagger UI.
    
    This endpoint serves the classic Swagger UI interface for exploring
    and testing the API directly from the browser. Swagger UI provides
    an interactive interface for making API calls.
    
    **Features:**
    - Try-it-out functionality for all endpoints
    - Request/response validation
    - Authentication testing
    - Schema exploration
    - Export to various formats
    """
)
async def get_swagger_documentation():
    """
    Serve interactive Swagger UI documentation.
    
    Returns:
        HTML page with Swagger UI documentation interface
    """
    try:
        swagger_html = f"""
        <!DOCTYPE html>
        <html lang="en">
        <head>
            <meta charset="UTF-8">
            <title>JobHelper External API - Swagger UI</title>
            <link rel="stylesheet" type="text/css" href="https://unpkg.com/swagger-ui-dist@5.9.0/swagger-ui.css" />
            <style>
                html {{
                    box-sizing: border-box;
                    overflow: -moz-scrollbars-vertical;
                    overflow-y: scroll;
                }}
                *, *:before, *:after {{
                    box-sizing: inherit;
                }}
                body {{
                    margin:0;
                    background: #fafafa;
                }}
            </style>
        </head>
        <body>
            <div id="swagger-ui"></div>
            <script src="https://unpkg.com/swagger-ui-dist@5.9.0/swagger-ui-bundle.js"></script>
            <script src="https://unpkg.com/swagger-ui-dist@5.9.0/swagger-ui-standalone-preset.js"></script>
            <script>
                window.onload = function() {{
                    const ui = SwaggerUIBundle({{
                        url: '/docs/openapi.json',
                        dom_id: '#swagger-ui',
                        deepLinking: true,
                        presets: [
                            SwaggerUIBundle.presets.apis,
                            SwaggerUIStandalonePreset
                        ],
                        plugins: [
                            SwaggerUIBundle.plugins.DownloadUrl
                        ],
                        layout: "StandaloneLayout",
                        tryItOutEnabled: true,
                        requestInterceptor: function(request) {{
                            // Add API key header if available
                            const apiKey = localStorage.getItem('jobhelper_api_key');
                            if (apiKey) {{
                                request.headers['X-API-Key'] = apiKey;
                            }}
                            return request;
                        }}
                    }});
                    
                    // Add API key input functionality
                    setTimeout(function() {{
                        const topbar = document.querySelector('.topbar');
                        if (topbar) {{
                            const apiKeyInput = document.createElement('input');
                            apiKeyInput.type = 'text';
                            apiKeyInput.placeholder = 'Enter API Key';
                            apiKeyInput.style.marginLeft = '20px';
                            apiKeyInput.style.padding = '5px';
                            apiKeyInput.value = localStorage.getItem('jobhelper_api_key') || '';
                            
                            apiKeyInput.addEventListener('change', function() {{
                                localStorage.setItem('jobhelper_api_key', this.value);
                            }});
                            
                            topbar.appendChild(apiKeyInput);
                        }}
                    }}, 1000);
                }};
            </script>
        </body>
        </html>
        """
        
        logger.info("Served Swagger UI documentation")
        
        return HTMLResponse(
            content=swagger_html,
            headers={
                "Cache-Control": "public, max-age=3600"  # Cache for 1 hour
            }
        )
        
    except Exception as e:
        logger.error(f"Error serving Swagger UI documentation: {e}")
        raise HTTPException(
            status_code=500,
            detail="Internal error generating documentation"
        )


@router.get(
    "/",
    response_class=HTMLResponse,
    summary="Documentation index page",
    description="""
    Documentation index page with links to all available documentation formats.
    
    This page provides an overview of the available documentation options
    and quick links to access different documentation interfaces.
    """
)
async def get_documentation_index():
    """
    Serve documentation index page.
    
    Returns:
        HTML page with documentation overview and links
    """
    try:
        index_html = """
        <!DOCTYPE html>
        <html lang="en">
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>JobHelper External API Documentation</title>
            <style>
                body {
                    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
                    line-height: 1.6;
                    color: #333;
                    max-width: 800px;
                    margin: 0 auto;
                    padding: 20px;
                    background: #f8f9fa;
                }
                .header {
                    text-align: center;
                    margin-bottom: 40px;
                    padding: 20px;
                    background: white;
                    border-radius: 8px;
                    box-shadow: 0 2px 4px rgba(0,0,0,0.1);
                }
                .header h1 {
                    color: #2c3e50;
                    margin-bottom: 10px;
                }
                .header p {
                    color: #7f8c8d;
                    font-size: 1.1em;
                }
                .docs-grid {
                    display: grid;
                    grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
                    gap: 20px;
                    margin-bottom: 40px;
                }
                .doc-card {
                    background: white;
                    padding: 20px;
                    border-radius: 8px;
                    box-shadow: 0 2px 4px rgba(0,0,0,0.1);
                    transition: transform 0.2s;
                }
                .doc-card:hover {
                    transform: translateY(-2px);
                    box-shadow: 0 4px 8px rgba(0,0,0,0.15);
                }
                .doc-card h3 {
                    color: #2c3e50;
                    margin-top: 0;
                }
                .doc-card p {
                    color: #7f8c8d;
                    margin-bottom: 15px;
                }
                .doc-link {
                    display: inline-block;
                    padding: 10px 20px;
                    background: #3498db;
                    color: white;
                    text-decoration: none;
                    border-radius: 4px;
                    transition: background 0.2s;
                }
                .doc-link:hover {
                    background: #2980b9;
                }
                .api-info {
                    background: white;
                    padding: 20px;
                    border-radius: 8px;
                    box-shadow: 0 2px 4px rgba(0,0,0,0.1);
                }
                .api-info h3 {
                    color: #2c3e50;
                    margin-top: 0;
                }
                .endpoint-list {
                    list-style: none;
                    padding: 0;
                }
                .endpoint-list li {
                    padding: 8px 0;
                    border-bottom: 1px solid #ecf0f1;
                }
                .endpoint-list li:last-child {
                    border-bottom: none;
                }
                .method {
                    display: inline-block;
                    padding: 2px 8px;
                    border-radius: 3px;
                    font-size: 0.8em;
                    font-weight: bold;
                    margin-right: 10px;
                }
                .method.post { background: #27ae60; color: white; }
                .method.get { background: #3498db; color: white; }
            </style>
        </head>
        <body>
            <div class="header">
                <h1>JobHelper External API Documentation</h1>
                <p>Comprehensive API documentation for third-party integration with JobHelper's intelligent job matching capabilities</p>
            </div>
            
            <div class="docs-grid">
                <div class="doc-card">
                    <h3>🔧 Swagger UI</h3>
                    <p>Interactive API explorer with try-it-out functionality. Perfect for testing endpoints and understanding request/response formats.</p>
                    <a href="/docs/swagger" class="doc-link">Open Swagger UI</a>
                </div>
                
                <div class="doc-card">
                    <h3>📚 ReDoc</h3>
                    <p>Beautiful, responsive API documentation with detailed schemas and examples. Great for comprehensive API reference.</p>
                    <a href="/docs/redoc" class="doc-link">Open ReDoc</a>
                </div>
                
                <div class="doc-card">
                    <h3>📄 OpenAPI Spec</h3>
                    <p>Raw OpenAPI 3.0 specification in JSON format. Use this for generating client SDKs and importing into tools.</p>
                    <a href="/docs/openapi.json" class="doc-link">Download JSON</a>
                </div>
                
                <div class="doc-card">
                    <h3>⚙️ Smithy IDL</h3>
                    <p>Original Smithy IDL source code that defines the API contract. Provides the most precise type definitions.</p>
                    <a href="/docs/smithy" class="doc-link">View Source</a>
                </div>
            </div>
            
            <div class="api-info">
                <h3>API Endpoints Overview</h3>
                <ul class="endpoint-list">
                    <li><span class="method post">POST</span> <code>/v1/match/resume</code> - Match resume data to companies</li>
                    <li><span class="method post">POST</span> <code>/v1/search/jobs</code> - Search companies by job requirements</li>
                    <li><span class="method post">POST</span> <code>/v1/feedback</code> - Provide recommendation feedback</li>
                    <li><span class="method get">GET</span> <code>/v1/status/{requestId}</code> - Get async operation status</li>
                    <li><span class="method get">GET</span> <code>/v1/feedback/stats</code> - Get feedback statistics</li>
                    <li><span class="method get">GET</span> <code>/health</code> - Basic health check</li>
                    <li><span class="method get">GET</span> <code>/health/detailed</code> - Detailed health status</li>
                </ul>
                
                <h4>Authentication</h4>
                <p>All API endpoints (except health checks) require authentication using an API key in the <code>X-API-Key</code> header.</p>
                
                <h4>Rate Limits</h4>
                <p>Rate limits vary by client tier: Standard (100/min), Premium (500/min), Enterprise (custom).</p>
            </div>
        </body>
        </html>
        """
        
        logger.info("Served documentation index page")
        
        return HTMLResponse(
            content=index_html,
            headers={
                "Cache-Control": "public, max-age=3600"  # Cache for 1 hour
            }
        )
        
    except Exception as e:
        logger.error(f"Error serving documentation index: {e}")
        raise HTTPException(
            status_code=500,
            detail="Internal error generating documentation index"
        )