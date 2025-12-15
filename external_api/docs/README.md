# JobHelper External API

The JobHelper External API provides intelligent job matching capabilities for third-party applications. This REST API accepts resume data or job requirements and returns ranked company matches with detailed explanations.

## 🚀 Quick Start

### Base URL
```
Production: https://api.jobhelper.com/v1
Staging: https://staging-api.jobhelper.com/v1
```

### Authentication
All API requests require an API key in the header:
```http
Authorization: Bearer YOUR_API_KEY
```

### Basic Example
```bash
curl -X POST "https://api.jobhelper.com/v1/match/resume" \
  -H "Authorization: Bearer YOUR_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "resume": {
      "name": "John Doe",
      "email": "john@example.com",
      "skills": [
        {"name": "Python", "level": "advanced", "years_experience": 5},
        {"name": "Machine Learning", "level": "intermediate", "years_experience": 3}
      ],
      "experience": [
        {
          "title": "Software Engineer",
          "company": "Tech Corp",
          "duration": "3 years",
          "description": "Built ML-powered applications"
        }
      ]
    }
  }'
```

## 📚 Documentation

- [**Getting Started Guide**](./getting-started.md) - Complete setup and first API call
- [**API Reference**](./api-reference.md) - Detailed endpoint documentation
- [**Authentication Guide**](./authentication.md) - API key setup and security
- [**Schema Reference**](./schemas.md) - Complete data model documentation
- [**Integration Examples**](./examples/) - Code samples in multiple languages
- [**Error Handling**](./error-handling.md) - Error codes and troubleshooting
- [**Rate Limits**](./rate-limits.md) - Usage limits and best practices
- [**Changelog**](./changelog.md) - API version history

## 🔗 Quick Links

| Resource | Description |
|----------|-------------|
| [Interactive API Docs](https://api.jobhelper.com/docs) | Swagger UI for testing |
| [OpenAPI Spec](https://api.jobhelper.com/openapi.json) | Machine-readable API spec |
| [Postman Collection](./postman/JobHelper-API.json) | Ready-to-use Postman collection |
| [SDK Downloads](./sdks/) | Client libraries for popular languages |

## 🎯 Core Features

### Resume Matching
Submit resume data and get ranked company matches with explanations:
- **Skill-based matching** - Intelligent keyword and technology matching
- **Experience alignment** - Match seniority levels and career progression
- **Company preferences** - Filter by stage, industry, location, culture
- **Explainable results** - Detailed reasoning for each match

### Job Search
Search companies by specific job requirements:
- **Role-based search** - Find companies hiring for specific positions
- **Technology stack** - Match companies using specific technologies
- **Company criteria** - Filter by funding stage, size, location
- **Hiring signals** - Identify companies actively hiring

### Learning & Feedback
Improve recommendations through user feedback:
- **Decision tracking** - Learn from user application decisions
- **Preference learning** - Adapt to user preferences over time
- **Quality metrics** - Track recommendation accuracy and relevance

## 🏗️ Architecture

The External API is built with:
- **FastAPI** - High-performance Python web framework
- **Pydantic** - Data validation and serialization
- **PostgreSQL** - Primary data storage
- **Redis** - Caching and rate limiting
- **Smithy** - API contract definition and documentation

## 🔒 Security & Compliance

- **API Key Authentication** - Secure token-based access control
- **Rate Limiting** - Prevent abuse with configurable limits
- **Data Privacy** - GDPR-compliant data handling
- **Audit Logging** - Complete request/response audit trail
- **Input Validation** - Comprehensive data sanitization

## 📊 Performance

- **Sub-second response times** - Optimized matching algorithms
- **High availability** - 99.9% uptime SLA
- **Scalable architecture** - Handles thousands of concurrent requests
- **Global CDN** - Low-latency access worldwide

## 🆘 Support

- **Documentation**: Complete guides and references
- **Community**: [GitHub Discussions](https://github.com/jobhelper/external-api/discussions)
- **Issues**: [GitHub Issues](https://github.com/jobhelper/external-api/issues)
- **Email**: api-support@jobhelper.com
- **Status Page**: [status.jobhelper.com](https://status.jobhelper.com)

## 📄 License

This API is provided under the JobHelper API Terms of Service. See [LICENSE](./LICENSE.md) for details.

---

**Ready to get started?** Check out our [Getting Started Guide](./getting-started.md) or jump straight to the [API Reference](./api-reference.md).