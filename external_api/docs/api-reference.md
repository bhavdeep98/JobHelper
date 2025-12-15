# API Reference

Complete reference for all JobHelper External API endpoints.

## Base URL

```
Production: https://api.jobhelper.com/v1
Staging: https://staging-api.jobhelper.com/v1
```

## Authentication

All API requests require an API key in the Authorization header:

```http
Authorization: Bearer YOUR_API_KEY
```

## Endpoints

### Resume Matching

#### POST /v1/match/resume

Match a resume against available companies and return ranked results.

**Request Body:**
```json
{
  "resume": {
    "name": "string (required)",
    "email": "string (required, valid email)",
    "phone": "string (optional)",
    "location": "string (optional)",
    "skills": [
      {
        "name": "string (required)",
        "level": "beginner|intermediate|advanced|expert (required)",
        "years_experience": "number (optional, >= 0)"
      }
    ],
    "experience": [
      {
        "title": "string (required)",
        "company": "string (required)",
        "duration": "string (required)",
        "description": "string (optional)",
        "technologies": ["string"] (optional),
        "achievements": ["string"] (optional)
      }
    ],
    "education": [
      {
        "degree": "string (optional)",
        "institution": "string (optional)",
        "year": "integer (optional)",
        "field": "string (optional)"
      }
    ],
    "preferences": {
      "remote_work": "boolean (optional)",
      "company_stage": ["seed|series-a|series-b|series-c|series-d|ipo|public"] (optional),
      "industry_preferences": ["string"] (optional),
      "role_types": ["string"] (optional),
      "salary_range": {
        "min": "number (optional)",
        "max": "number (optional)",
        "currency": "string (optional, default: USD)"
      }
    }
  },
  "options": {
    "max_results": "integer (optional, default: 10, max: 50)",
    "min_score": "number (optional, default: 0.5, range: 0-1)",
    "include_explanations": "boolean (optional, default: true)"
  }
}
```

**Response (200 OK):**
```json
{
  "matches": [
    {
      "recommendation_id": "string",
      "company": {
        "id": "integer",
        "name": "string",
        "description": "string",
        "sector_primary": "string",
        "funding_stage": "string",
        "hq_city": "string",
        "hq_country": "string",
        "remote_friendly": "boolean",
        "company_size": "string",
        "website": "string",
        "logo_url": "string"
      },
      "match_score": "number (0-100)",
      "confidence": "number (0-1)",
      "explanation": {
        "summary": "string",
        "skill_alignment": ["string"],
        "experience_match": "string",
        "preference_alignment": ["string"],
        "hiring_signals": ["string"],
        "potential_concerns": ["string"]
      }
    }
  ],
  "total_matches": "integer",
  "processing_time_ms": "integer",
  "request_id": "string"
}
```

**Response (202 Accepted - Async Processing):**
```json
{
  "status": "processing",
  "request_id": "string",
  "estimated_completion": "ISO 8601 timestamp",
  "status_url": "string"
}
```

### Job Requirements Search

#### POST /v1/search/jobs

Search for companies based on specific job requirements.

**Request Body:**
```json
{
  "requirements": {
    "skills": [
      {
        "name": "string (required)",
        "importance": "required|preferred|nice-to-have (required)"
      }
    ],
    "experience_level": "junior|mid|senior|staff|principal (required)",
    "company_preferences": {
      "stages": ["seed|series-a|series-b|series-c|series-d|ipo|public"] (optional),
      "industries": ["string"] (optional),
      "locations": ["string"] (optional),
      "company_size": ["1-10|11-50|51-200|201-500|501-1000|1000+"] (optional),
      "remote_friendly": "boolean (optional)"
    },
    "role_type": "string (optional)",
    "salary_range": {
      "min": "number (optional)",
      "max": "number (optional)",
      "currency": "string (optional, default: USD)"
    }
  },
  "options": {
    "max_results": "integer (optional, default: 20, max: 100)",
    "include_job_postings": "boolean (optional, default: false)"
  }
}
```

**Response (200 OK):**
```json
{
  "companies": [
    {
      "company": {
        "id": "integer",
        "name": "string",
        "description": "string",
        "sector_primary": "string",
        "funding_stage": "string",
        "hq_city": "string",
        "hq_country": "string",
        "remote_friendly": "boolean",
        "company_size": "string"
      },
      "relevance_score": "number (0-100)",
      "matching_criteria": {
        "skill_matches": ["string"],
        "experience_level_match": "boolean",
        "preference_matches": ["string"]
      },
      "job_postings": [
        {
          "title": "string",
          "department": "string",
          "posted_date": "ISO 8601 date",
          "job_url": "string"
        }
      ]
    }
  ],
  "total_results": "integer",
  "processing_time_ms": "integer",
  "request_id": "string"
}
```

### Feedback Collection

#### POST /v1/feedback

Provide feedback on recommendations to improve future results.

**Request Body:**
```json
{
  "recommendation_id": "string (required)",
  "user_decision": "accepted|rejected|applied|interested|not_interested (required)",
  "company_id": "integer (optional)",
  "additional_context": "string (optional, max 500 chars)"
}
```

**Response (200 OK):**
```json
{
  "success": true,
  "message": "Feedback recorded successfully",
  "learning_impact": "string (description of how this affects future recommendations)"
}
```

### Status Tracking

#### GET /v1/status/{request_id}

Check the status of an asynchronous operation.

**Path Parameters:**
- `request_id`: The request ID returned from an async operation

**Response (200 OK - Processing):**
```json
{
  "status": "processing",
  "progress": "number (0-100)",
  "estimated_completion": "ISO 8601 timestamp",
  "message": "string"
}
```

**Response (200 OK - Completed):**
```json
{
  "status": "completed",
  "result": {
    // Original response data (matches, companies, etc.)
  },
  "completed_at": "ISO 8601 timestamp"
}
```

**Response (200 OK - Failed):**
```json
{
  "status": "failed",
  "error": {
    "code": "string",
    "message": "string",
    "details": {}
  },
  "failed_at": "ISO 8601 timestamp"
}
```

### Health Checks

#### GET /health

Basic health check for the API service.

**Response (200 OK):**
```json
{
  "status": "healthy",
  "timestamp": "ISO 8601 timestamp",
  "version": "string"
}
```

#### GET /v1/health/auth

Authenticated health check that validates API key.

**Response (200 OK):**
```json
{
  "authenticated": true,
  "client_name": "string",
  "rate_limit": {
    "requests_per_minute": "integer",
    "requests_per_hour": "integer",
    "current_usage": {
      "minute": "integer",
      "hour": "integer"
    }
  }
}
```

#### GET /v1/health/detailed

Detailed health check including service dependencies.

**Response (200 OK):**
```json
{
  "status": "healthy",
  "services": {
    "database": "healthy|degraded|unhealthy",
    "cache": "healthy|degraded|unhealthy",
    "recommendation_engine": "healthy|degraded|unhealthy"
  },
  "performance": {
    "avg_response_time_ms": "number",
    "requests_per_second": "number"
  },
  "timestamp": "ISO 8601 timestamp"
}
```

## Error Responses

All endpoints may return the following error responses:

### 400 Bad Request
```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Request validation failed",
    "details": {
      "field_errors": [
        {
          "field": "string",
          "message": "string",
          "invalid_value": "any",
          "expected_format": "string"
        }
      ],
      "correlation_id": "string"
    }
  }
}
```

### 401 Unauthorized
```json
{
  "error": {
    "code": "AUTHENTICATION_ERROR",
    "message": "Invalid or missing API key",
    "details": {
      "correlation_id": "string"
    }
  }
}
```

### 429 Too Many Requests
```json
{
  "error": {
    "code": "RATE_LIMIT_EXCEEDED",
    "message": "Rate limit exceeded",
    "details": {
      "limit": "integer",
      "window": "string",
      "retry_after": "integer (seconds)",
      "correlation_id": "string"
    }
  }
}
```

### 500 Internal Server Error
```json
{
  "error": {
    "code": "INTERNAL_ERROR",
    "message": "An internal error occurred",
    "details": {
      "correlation_id": "string"
    }
  }
}
```

### 503 Service Unavailable
```json
{
  "error": {
    "code": "SERVICE_UNAVAILABLE",
    "message": "Service temporarily unavailable",
    "details": {
      "retry_after": "integer (seconds)",
      "correlation_id": "string"
    }
  }
}
```

## Response Headers

All responses include these headers:

```http
X-Request-ID: string (correlation ID for debugging)
X-RateLimit-Limit: integer (requests per window)
X-RateLimit-Remaining: integer (remaining requests)
X-RateLimit-Reset: integer (unix timestamp when limit resets)
X-Response-Time: integer (processing time in milliseconds)
```

Rate limited responses also include:
```http
Retry-After: integer (seconds to wait before retrying)
```

## OpenAPI Specification

The complete OpenAPI 3.0 specification is available at:
- **Interactive Docs**: https://api.jobhelper.com/docs
- **JSON Spec**: https://api.jobhelper.com/openapi.json
- **YAML Spec**: https://api.jobhelper.com/openapi.yaml

## SDKs and Code Generation

Use the OpenAPI specification to generate client libraries:

```bash
# Generate Python client
openapi-generator generate -i https://api.jobhelper.com/openapi.json -g python -o ./jobhelper-python-client

# Generate JavaScript client
openapi-generator generate -i https://api.jobhelper.com/openapi.json -g javascript -o ./jobhelper-js-client

# Generate Java client
openapi-generator generate -i https://api.jobhelper.com/openapi.json -g java -o ./jobhelper-java-client
```

---

**Need more details?** Check out our [Schema Reference](./schemas.md) for complete data model documentation.