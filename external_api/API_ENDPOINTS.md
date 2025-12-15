# External API Endpoints

This document provides an overview of the implemented API endpoints for the JobHelper External API.

## Core Matching Endpoints

### POST /v1/match/resume
**Summary:** Match resume to companies  
**Description:** Match structured resume data against companies in the database and return ranked results with detailed explanations.

**Features:**
- Skill-based matching using keyword overlap
- Experience level alignment (junior/mid/senior)
- Company stage and preference filtering
- Detailed match explanations with confidence scores
- Unique recommendation IDs for feedback tracking

**Parameters:**
- `max_results`: Maximum number of results (1-100, default: 20)
- `min_score_threshold`: Minimum match score (0-100, default: 30.0)

### POST /v1/search/jobs
**Summary:** Search companies by job requirements  
**Description:** Search for companies based on specific job requirements and criteria.

**Features:**
- Skill requirement matching with importance weighting
- Experience level and years filtering
- Company stage, size, and industry filtering
- Location and remote work preferences
- Salary range considerations

## Feedback and Learning

### POST /v1/feedback
**Summary:** Provide feedback on recommendations  
**Description:** Submit feedback when users make decisions about job recommendations to improve future matching quality.

**Feedback Types:**
- `accepted`: User showed interest
- `rejected`: User explicitly rejected
- `applied`: User applied to company/position
- `interested`: User expressed interest but hasn't applied
- `not_interested`: User indicated no interest

### GET /v1/feedback/stats
**Summary:** Get feedback statistics  
**Description:** Get aggregated feedback statistics including conversion rates and decision breakdowns.

## Async Operations

### GET /v1/status/{request_id}
**Summary:** Get async operation status  
**Description:** Check the progress and results of long-running operations.

**Status Values:**
- `pending`: Operation queued but not started
- `processing`: Currently being processed
- `completed`: Completed successfully, result available
- `failed`: Operation failed, error message available

### DELETE /v1/status/{request_id}
**Summary:** Cancel async operation  
**Description:** Cancel pending or processing async operations.

## Health and Monitoring

### GET /health
**Summary:** Basic health check  
**Description:** Quick service availability check for load balancers and basic monitoring.

### GET /health/detailed
**Summary:** Detailed health check  
**Description:** Comprehensive health check of all system dependencies including database, Redis, and recommendation engine.

### GET /health/readiness
**Summary:** Readiness check  
**Description:** Verify service is ready to handle requests (for Kubernetes readiness probes).

### GET /health/liveness
**Summary:** Liveness check  
**Description:** Verify service process is alive and responding (for Kubernetes liveness probes).

## Root Endpoint

### GET /
**Summary:** API root  
**Description:** Basic API information and endpoint discovery.

## Authentication

All endpoints except health checks require API key authentication using the `Authorization: Bearer <api_key>` header.

## Rate Limiting

Rate limits are enforced based on API key tier:
- **Standard**: 100 requests/minute, 1000 requests/hour
- **Premium**: 500 requests/minute, 5000 requests/hour  
- **Enterprise**: Custom limits

## Error Handling

All endpoints return structured error responses with:
- Error code and message
- Detailed error information
- Correlation ID for request tracing
- Suggestions for resolution

## Documentation

Interactive API documentation is available at:
- **Swagger UI**: `/docs`
- **ReDoc**: `/redoc`
- **OpenAPI Schema**: `/openapi.json`

## Implementation Status

✅ **Completed:**
- All core API endpoints implemented
- Request/response schemas defined
- Authentication and rate limiting integration
- Comprehensive error handling
- Health check endpoints
- Async operation tracking
- OpenAPI documentation generation

The API is ready for integration testing and client development.