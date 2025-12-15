# Getting Started with JobHelper External API

This guide will help you make your first API call and integrate JobHelper's intelligent job matching into your application.

## 1. Get Your API Key

Contact our team to get your API key:
- **Email**: api-access@jobhelper.com
- **Subject**: "API Access Request"
- **Include**: Company name, use case, expected volume

You'll receive:
- API key for authentication
- Rate limit tier (Standard: 100/min, Premium: 1000/min, Enterprise: Custom)
- Access to staging environment for testing

## 2. Test Your Connection

### Health Check
First, verify the API is accessible:

```bash
curl -X GET "https://api.jobhelper.com/health"
```

Expected response:
```json
{
  "status": "healthy",
  "timestamp": "2024-12-15T21:30:00Z",
  "version": "1.0.0"
}
```

### Authentication Test
Test your API key:

```bash
curl -X GET "https://api.jobhelper.com/v1/health/auth" \
  -H "Authorization: Bearer YOUR_API_KEY"
```

Expected response:
```json
{
  "authenticated": true,
  "client_name": "your-company",
  "rate_limit": {
    "requests_per_minute": 100,
    "requests_per_hour": 1000
  }
}
```

## 3. Your First Resume Match

### Basic Resume Matching

```bash
curl -X POST "https://api.jobhelper.com/v1/match/resume" \
  -H "Authorization: Bearer YOUR_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "resume": {
      "name": "Sarah Chen",
      "email": "sarah.chen@email.com",
      "skills": [
        {
          "name": "React",
          "level": "advanced",
          "years_experience": 4
        },
        {
          "name": "Node.js",
          "level": "intermediate",
          "years_experience": 3
        },
        {
          "name": "TypeScript",
          "level": "advanced",
          "years_experience": 3
        }
      ],
      "experience": [
        {
          "title": "Senior Frontend Developer",
          "company": "TechStart Inc",
          "duration": "2 years",
          "description": "Led frontend development for React-based SaaS platform",
          "technologies": ["React", "TypeScript", "Redux", "Jest"]
        },
        {
          "title": "Frontend Developer",
          "company": "WebCorp",
          "duration": "2 years",
          "description": "Built responsive web applications using modern JavaScript",
          "technologies": ["JavaScript", "React", "CSS3", "Webpack"]
        }
      ],
      "preferences": {
        "remote_work": true,
        "company_stage": ["series-a", "series-b"],
        "industry_preferences": ["fintech", "healthtech", "edtech"],
        "role_types": ["frontend", "fullstack"],
        "salary_range": {
          "min": 120000,
          "max": 180000,
          "currency": "USD"
        }
      }
    }
  }'
```

### Expected Response

```json
{
  "matches": [
    {
      "recommendation_id": "rec_abc123def456",
      "company": {
        "id": 1234,
        "name": "FinTech Innovations",
        "description": "Series A fintech startup building React-based trading platform",
        "sector_primary": "Financial Technology",
        "funding_stage": "series-a",
        "hq_city": "San Francisco",
        "hq_country": "USA",
        "remote_friendly": true,
        "company_size": "51-100"
      },
      "match_score": 87,
      "confidence": 0.85,
      "explanation": {
        "summary": "Strong match based on React expertise and fintech preference",
        "skill_alignment": [
          "React (advanced, 4 years) matches 3 open frontend positions",
          "TypeScript (advanced, 3 years) matches senior role requirements",
          "Node.js (intermediate, 3 years) aligns with fullstack opportunities"
        ],
        "experience_match": "Senior level (4+ years) matches available Senior Frontend Developer role",
        "preference_alignment": [
          "Series A stage matches company funding status",
          "Fintech industry matches company sector",
          "Remote work available",
          "Salary range ($120k-$180k) aligns with company budget ($130k-$170k)"
        ],
        "hiring_signals": [
          "Posted 2 React developer positions in last 30 days",
          "Actively hiring frontend team lead",
          "Recent $15M Series A funding"
        ]
      }
    },
    {
      "recommendation_id": "rec_def456ghi789",
      "company": {
        "id": 5678,
        "name": "HealthTech Solutions",
        "description": "Series B healthtech company building patient management platform",
        "sector_primary": "Healthcare Technology",
        "funding_stage": "series-b",
        "hq_city": "Austin",
        "hq_country": "USA",
        "remote_friendly": true,
        "company_size": "101-250"
      },
      "match_score": 78,
      "confidence": 0.79,
      "explanation": {
        "summary": "Good match with healthtech focus and React skills",
        "skill_alignment": [
          "React (advanced, 4 years) matches frontend platform development",
          "TypeScript (advanced, 3 years) used in current tech stack"
        ],
        "experience_match": "Senior level experience fits team lead opportunities",
        "preference_alignment": [
          "Series B stage matches company status",
          "Healthtech industry matches preference",
          "Remote work supported"
        ],
        "hiring_signals": [
          "Expanding engineering team by 40%",
          "Recent $25M Series B funding"
        ]
      }
    }
  ],
  "total_matches": 2,
  "processing_time_ms": 245,
  "request_id": "req_789abc012def"
}
```

## 4. Job Requirements Search

Search for companies by specific job requirements:

```bash
curl -X POST "https://api.jobhelper.com/v1/search/jobs" \
  -H "Authorization: Bearer YOUR_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "requirements": {
      "skills": [
        {"name": "Python", "importance": "required"},
        {"name": "Machine Learning", "importance": "required"},
        {"name": "TensorFlow", "importance": "preferred"}
      ],
      "experience_level": "senior",
      "company_preferences": {
        "stages": ["series-a", "series-b", "series-c"],
        "industries": ["ai-ml", "fintech", "healthtech"],
        "locations": ["san-francisco", "new-york", "remote"],
        "company_size": ["51-200", "201-500"]
      },
      "role_type": "machine-learning-engineer"
    }
  }'
```

## 5. Provide Feedback (Optional)

Help improve recommendations by providing feedback:

```bash
curl -X POST "https://api.jobhelper.com/v1/feedback" \
  -H "Authorization: Bearer YOUR_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "recommendation_id": "rec_abc123def456",
    "user_decision": "applied",
    "additional_context": "Applied for Senior Frontend Developer position"
  }'
```

## 6. Handle Async Operations

For large requests, the API may return async responses:

```bash
# Initial request returns 202 Accepted
curl -X POST "https://api.jobhelper.com/v1/match/resume" \
  -H "Authorization: Bearer YOUR_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{ ... large resume data ... }'

# Response:
{
  "status": "processing",
  "request_id": "req_789abc012def",
  "estimated_completion": "2024-12-15T21:35:00Z",
  "status_url": "/v1/status/req_789abc012def"
}

# Check status
curl -X GET "https://api.jobhelper.com/v1/status/req_789abc012def" \
  -H "Authorization: Bearer YOUR_API_KEY"

# When complete:
{
  "status": "completed",
  "result": { ... match results ... }
}
```

## 7. Error Handling

The API uses standard HTTP status codes and structured error responses:

```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Resume data validation failed",
    "details": {
      "field_errors": [
        {
          "field": "skills",
          "message": "At least one skill is required",
          "expected_format": "Array of skill objects with name and level"
        }
      ],
      "correlation_id": "req_123456789"
    }
  }
}
```

Common error codes:
- `400` - Validation errors, malformed requests
- `401` - Authentication failed, invalid API key
- `429` - Rate limit exceeded
- `500` - Internal server error
- `503` - Service temporarily unavailable

## 8. Rate Limiting

Monitor your usage with response headers:

```http
X-RateLimit-Limit: 100
X-RateLimit-Remaining: 95
X-RateLimit-Reset: 1640995200
Retry-After: 60
```

## Next Steps

1. **Explore the [API Reference](./api-reference.md)** for complete endpoint documentation
2. **Review [Schema Reference](./schemas.md)** for detailed data models
3. **Check [Integration Examples](./examples/)** for language-specific code samples
4. **Set up [Error Handling](./error-handling.md)** for production use
5. **Implement [Rate Limit Handling](./rate-limits.md)** for optimal performance

## Need Help?

- **Documentation Issues**: [GitHub Issues](https://github.com/jobhelper/external-api/issues)
- **Integration Support**: api-support@jobhelper.com
- **Feature Requests**: [GitHub Discussions](https://github.com/jobhelper/external-api/discussions)

---

**Ready for production?** Review our [Best Practices Guide](./best-practices.md) and [Security Guidelines](./security.md).