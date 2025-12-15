# Smithy API Documentation

This document explains the Smithy-based API documentation system for the JobHelper External API.

## Overview

The External API uses Amazon Smithy IDL (Interface Definition Language) to define the complete API contract. This provides several advantages over traditional OpenAPI-first approaches:

- **Type Safety**: Smithy provides stronger type definitions and validation
- **Code Generation**: Generate strongly-typed client SDKs for multiple languages
- **Contract-First Development**: API contract is defined before implementation
- **Comprehensive Documentation**: Rich documentation with examples and validation rules

## Architecture

```
smithy/
├── external-api.smithy          # Main Smithy IDL definition
smithy-build.json               # Smithy build configuration
utils/
├── smithy_generator.py         # Python utilities for Smithy integration
routers/
├── documentation.py            # Documentation serving endpoints
```

## Smithy IDL Structure

The `smithy/external-api.smithy` file defines:

1. **Service Definition**: Main service with operations and errors
2. **Operations**: All API endpoints with HTTP bindings
3. **Input/Output Structures**: Request and response schemas
4. **Error Types**: Comprehensive error definitions with HTTP status codes
5. **Data Models**: Core business objects (Resume, Company, etc.)
6. **Enumerations**: Controlled vocabularies for consistent values

## Generated Documentation

The system generates multiple documentation formats:

### 1. OpenAPI 3.0 Specification
- **Endpoint**: `/docs/openapi.json`
- **Format**: JSON
- **Use Cases**: Client SDK generation, API testing tools, CI/CD validation

### 2. Interactive Swagger UI
- **Endpoint**: `/docs/swagger`
- **Format**: Interactive HTML
- **Features**: Try-it-out functionality, authentication testing, schema exploration

### 3. ReDoc Documentation
- **Endpoint**: `/docs/redoc`
- **Format**: Interactive HTML
- **Features**: Beautiful responsive design, searchable documentation, mobile-friendly

### 4. Smithy IDL Source
- **Endpoint**: `/docs/smithy`
- **Format**: Plain text
- **Use Cases**: Smithy toolchain integration, precise type definitions

### 5. Documentation Index
- **Endpoint**: `/docs/`
- **Format**: HTML
- **Features**: Overview page with links to all documentation formats

## Installation and Setup

### Prerequisites

1. **Java 11+** (required for Smithy CLI)
   ```bash
   # macOS
   brew install openjdk@11
   
   # Ubuntu/Debian
   sudo apt-get install openjdk-11-jdk
   
   # CentOS/RHEL
   sudo yum install java-11-openjdk-devel
   ```

2. **Smithy CLI** (optional, for advanced features)
   ```bash
   # Run the setup script
   ./scripts/setup_smithy.sh
   
   # Or install manually via Homebrew (macOS)
   brew tap aws/tap
   brew install smithy-cli
   ```

### Automatic Fallback

The system is designed to work with or without Smithy CLI:

- **With Smithy CLI**: Generates documentation from Smithy IDL with full features
- **Without Smithy CLI**: Uses built-in fallback documentation that covers all endpoints

## Development Workflow

### 1. Modify API Contract

Edit `smithy/external-api.smithy` to add new operations or modify existing ones:

```smithy
/// New operation for user preferences
@http(method: "POST", uri: "/v1/preferences")
operation UpdateUserPreferences {
    input: UpdatePreferencesRequest
    output: UpdatePreferencesResponse
    errors: [ValidationError, AuthenticationError]
}
```

### 2. Generate Documentation

```bash
# If Smithy CLI is installed
smithy build

# The FastAPI app will automatically detect and use generated docs
```

### 3. Implement Endpoint

Create the corresponding FastAPI endpoint in the appropriate router:

```python
@router.post("/preferences")
async def update_user_preferences(
    request: UpdatePreferencesRequest,
    api_key: APIKey = Depends(get_current_api_key)
) -> UpdatePreferencesResponse:
    # Implementation
    pass
```

### 4. Test Documentation

1. Start the development server: `python main.py`
2. Visit documentation endpoints:
   - Index: http://localhost:8001/docs/
   - Swagger UI: http://localhost:8001/docs/swagger
   - ReDoc: http://localhost:8001/docs/redoc
   - OpenAPI JSON: http://localhost:8001/docs/openapi.json

## Smithy Best Practices

### 1. Structure Organization

- **Group related operations** in the same service
- **Use consistent naming** for operations and structures
- **Document everything** with triple-slash comments
- **Define errors explicitly** for each operation

### 2. Type Definitions

```smithy
// Good: Specific, validated types
structure EmailAddress {
    @required
    @pattern("^[^@]+@[^@]+\\.[^@]+$")
    value: String
}

// Avoid: Generic, unvalidated types
structure UserData {
    email: String  // No validation
}
```

### 3. Error Handling

```smithy
// Define specific errors with proper HTTP codes
@error("client")
@httpError(400)
structure ValidationError {
    @required
    code: String = "VALIDATION_ERROR"
    
    @required
    message: String
    
    details: ValidationDetails
}
```

### 4. Documentation

```smithy
/// Match resume data against companies in the database.
///
/// This operation accepts structured resume information and returns
/// a ranked list of matching companies with detailed explanations.
///
/// **Rate Limits**: Standard tier allows 100 requests/minute
/// **Authentication**: Requires valid API key in X-API-Key header
@http(method: "POST", uri: "/v1/match/resume")
operation MatchResumeToJobs {
    // ...
}
```

## Client SDK Generation

With Smithy IDL, you can generate strongly-typed client SDKs:

### TypeScript/JavaScript
```bash
smithy build --plugin typescript-codegen
```

### Python
```bash
smithy build --plugin python-codegen
```

### Java
```bash
smithy build --plugin java-codegen
```

### Other Languages
Smithy supports code generation for many languages through plugins.

## Validation and Testing

### 1. Smithy Model Validation
```bash
smithy validate
```

### 2. OpenAPI Validation
```bash
# Validate generated OpenAPI spec
swagger-codegen validate -i build/smithy/openapi/ExternalJobMatchingAPI.openapi.json
```

### 3. Contract Testing
Use the generated OpenAPI spec for contract testing in CI/CD pipelines.

## Troubleshooting

### Common Issues

1. **Smithy CLI not found**
   - Run `./scripts/setup_smithy.sh`
   - Verify Java installation: `java -version`

2. **Build failures**
   - Check Smithy syntax: `smithy validate`
   - Review error messages in build output

3. **Documentation not updating**
   - Restart FastAPI server after Smithy changes
   - Clear browser cache for documentation pages

4. **Missing documentation endpoints**
   - Verify `documentation.py` router is included in `main.py`
   - Check for import errors in logs

### Debug Mode

Enable debug logging to troubleshoot Smithy integration:

```python
import logging
logging.getLogger('utils.smithy_generator').setLevel(logging.DEBUG)
```

## Integration with CI/CD

### GitHub Actions Example

```yaml
name: API Documentation
on: [push, pull_request]

jobs:
  validate-api:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      
      - name: Setup Java
        uses: actions/setup-java@v3
        with:
          java-version: '11'
          
      - name: Install Smithy CLI
        run: ./external_api/scripts/setup_smithy.sh
        
      - name: Validate Smithy Models
        run: |
          cd external_api
          smithy validate
          
      - name: Generate OpenAPI
        run: |
          cd external_api
          smithy build
          
      - name: Upload Documentation
        uses: actions/upload-artifact@v3
        with:
          name: api-docs
          path: external_api/build/smithy/openapi/
```

## Future Enhancements

1. **Multi-version Support**: Support multiple API versions in Smithy
2. **Advanced Validation**: Custom validators for business rules
3. **Mock Server Generation**: Generate mock servers from Smithy models
4. **Performance Testing**: Generate load tests from Smithy operations
5. **Client SDK Publishing**: Automated SDK generation and publishing

## Resources

- [Smithy Documentation](https://awslabs.github.io/smithy/)
- [Smithy Specification](https://awslabs.github.io/smithy/2.0/spec/)
- [OpenAPI 3.0 Specification](https://swagger.io/specification/)
- [FastAPI Documentation](https://fastapi.tiangolo.com/)

## Support

For issues with Smithy integration:

1. Check this documentation
2. Review Smithy build logs
3. Validate Smithy models: `smithy validate`
4. Check FastAPI application logs
5. Contact the development team