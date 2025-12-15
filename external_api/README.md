# JobHelper External API

A production-ready REST API service that provides intelligent job matching capabilities for third-party applications like Me.Inc. Built with FastAPI, this API offers resume-to-company matching, job search functionality, and a learning system that improves recommendations over time.

## 🚀 Quick Start

### For API Users (Integration)

**Want to integrate with our API?** Check out our comprehensive documentation:

📚 **[Complete Documentation](./docs/README.md)** - Start here for integration guides

🏃 **[Getting Started Guide](./docs/getting-started.md)** - Your first API call in 5 minutes

📖 **[API Reference](./docs/api-reference.md)** - Complete endpoint documentation

🔧 **[Integration Examples](./docs/examples/)** - Code samples in Python, JavaScript, Java, and more

### For Developers (Running the API)

**Setting up the API service locally:**

## 🎯 Core Features

### Intelligent Job Matching
- **Resume-to-Company Matching** - AI-powered matching with explainable results
- **Skill-Based Scoring** - Advanced keyword and technology matching
- **Experience Alignment** - Match seniority levels and career progression
- **Preference Filtering** - Company stage, industry, location, culture fit

### Job Search & Discovery
- **Requirements-Based Search** - Find companies by specific job criteria
- **Technology Stack Matching** - Match companies using specific technologies
- **Hiring Signal Detection** - Identify companies actively hiring
- **Real-Time Company Data** - Up-to-date company information and job postings

### Learning & Optimization
- **Feedback Learning** - Improve recommendations through user decisions
- **Preference Adaptation** - Learn user preferences over time
- **Quality Metrics** - Track recommendation accuracy and relevance
- **A/B Testing Framework** - Continuous improvement of matching algorithms

### Enterprise-Grade Infrastructure
- **High Performance** - Sub-second response times with caching
- **Scalable Architecture** - Handle thousands of concurrent requests
- **Comprehensive Security** - API key authentication, rate limiting, input validation
- **Production Monitoring** - Health checks, metrics, structured logging

## Quick Start

1. **Prerequisites**
   - Python 3.9+
   - PostgreSQL database
   - Redis server (for caching and rate limiting)

2. **Installation**
   ```bash
   git clone <repository-url>
   cd external_api
   pip install -r requirements.txt
   ```

3. **Configuration**
   ```bash
   cp .env.example .env
   # Edit .env with your database and Redis configurations
   ```

4. **Database Setup**
   ```bash
   alembic upgrade head
   ```

5. **Start the Server**
   ```bash
   uvicorn main:app --host 0.0.0.0 --port 8000
   ```

6. **Verify Installation**
   - API Health: http://localhost:8000/health
   - Interactive Docs: http://localhost:8000/docs
   - OpenAPI Spec: http://localhost:8000/openapi.json

## 📊 API Overview

### Core Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/v1/match/resume` | POST | Match resume against available companies |
| `/v1/search/jobs` | POST | Search companies by job requirements |
| `/v1/feedback` | POST | Provide feedback for learning system |
| `/v1/status/{id}` | GET | Check async operation status |

### Authentication & Monitoring

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/health` | GET | Basic API health check |
| `/v1/health/auth` | GET | Authenticated health check |
| `/v1/health/detailed` | GET | Detailed system health |
| `/docs` | GET | Interactive API documentation |

## 🔧 Example Usage

### Resume Matching (Python)

```python
import requests

# Initialize client
headers = {
    "Authorization": "Bearer YOUR_API_KEY",
    "Content-Type": "application/json"
}

# Sample resume data
resume_data = {
    "resume": {
        "name": "Sarah Chen",
        "email": "sarah@example.com",
        "skills": [
            {"name": "React", "level": "advanced", "years_experience": 4},
            {"name": "Python", "level": "intermediate", "years_experience": 3}
        ],
        "experience": [
            {
                "title": "Frontend Developer",
                "company": "TechStart Inc",
                "duration": "2 years",
                "description": "Built React-based SaaS platform"
            }
        ],
        "preferences": {
            "remote_work": True,
            "company_stage": ["series-a", "series-b"],
            "industry_preferences": ["fintech", "healthtech"]
        }
    }
}

# Make API call
response = requests.post(
    "https://api.jobhelper.com/v1/match/resume",
    headers=headers,
    json=resume_data
)

# Process results
matches = response.json()
print(f"Found {len(matches['matches'])} company matches")

for match in matches['matches']:
    company = match['company']
    print(f"• {company['name']} - Score: {match['match_score']}/100")
    print(f"  {match['explanation']['summary']}")
```

### Job Search (JavaScript)

```javascript
const searchJobs = async (requirements) => {
    const response = await fetch('https://api.jobhelper.com/v1/search/jobs', {
        method: 'POST',
        headers: {
            'Authorization': 'Bearer YOUR_API_KEY',
            'Content-Type': 'application/json'
        },
        body: JSON.stringify({
            requirements: {
                skills: [
                    { name: 'React', importance: 'required' },
                    { name: 'TypeScript', importance: 'preferred' }
                ],
                experience_level: 'senior',
                company_preferences: {
                    stages: ['series-a', 'series-b'],
                    remote_friendly: true
                }
            }
        })
    });
    
    const results = await response.json();
    console.log(`Found ${results.total_results} companies`);
    return results;
};
```

## 🏗️ Architecture

### Technology Stack
- **FastAPI** - High-performance Python web framework
- **Pydantic** - Data validation and serialization
- **SQLAlchemy** - Database ORM with PostgreSQL
- **Redis** - Caching and rate limiting
- **Smithy** - API contract definition and documentation
- **Alembic** - Database migrations

### System Components

```
┌─────────────────┐    ┌──────────────────┐    ┌─────────────────┐
│   API Gateway   │    │  External API    │    │  JobHelper Core │
│                 │    │                  │    │                 │
│ • Rate Limiting │───▶│ • Resume Match   │───▶│ • Company Data  │
│ • Auth          │    │ • Job Search     │    │ • User Profiles │
│ • Load Balance  │    │ • Feedback       │    │ • Matching Logic│
└─────────────────┘    └──────────────────┘    └─────────────────┘
                                │                        │
                       ┌────────▼────────┐    ┌─────────▼─────────┐
                       │     Redis       │    │   PostgreSQL      │
                       │                 │    │                   │
                       │ • Caching       │    │ • Company Data    │
                       │ • Rate Limits   │    │ • User Data       │
                       │ • Sessions      │    │ • Analytics       │
                       └─────────────────┘    └───────────────────┘
```

### Key Directories

```
external_api/
├── docs/                   # 📚 Complete API documentation
│   ├── README.md          # Documentation overview
│   ├── getting-started.md # Quick start guide
│   ├── api-reference.md   # Complete API reference
│   ├── schemas.md         # Data model documentation
│   └── examples/          # Code samples in multiple languages
├── routers/               # 🛣️ API endpoint definitions
├── services/              # 🧠 Business logic and recommendation engine
├── middleware/            # 🔒 Authentication, rate limiting, logging
├── schemas/               # 📋 Pydantic data models
├── models/                # 🗄️ SQLAlchemy database models
├── utils/                 # 🔧 Utility functions and helpers
└── tests/                 # 🧪 Comprehensive test suite
```

## 🔒 Security & Performance

### Authentication & Rate Limiting
- **API Key Authentication** - Secure token-based access control
- **Tiered Rate Limiting** - Standard (100/min), Premium (1000/min), Enterprise (custom)
- **Request Validation** - Comprehensive input sanitization and validation
- **Audit Logging** - Complete request/response audit trail

### Performance Optimization
- **Redis Caching** - API keys, company data, recommendation results
- **Database Optimization** - Connection pooling, query optimization
- **Async Processing** - Background jobs for expensive operations
- **Circuit Breakers** - Prevent cascade failures

### Monitoring & Observability
- **Health Checks** - Multi-level health monitoring
- **Structured Logging** - JSON logs with correlation IDs
- **Performance Metrics** - Response times, error rates, throughput
- **Real-Time Alerts** - Proactive issue detection

## 📈 Production Deployment

### Docker Deployment

```bash
# Build and run with Docker
docker build -t jobhelper-external-api .
docker run -p 8000:8000 \
  -e DATABASE_URL=postgresql://... \
  -e REDIS_URL=redis://... \
  jobhelper-external-api
```

### Environment Configuration

```bash
# Production environment variables
DATABASE_URL=postgresql://user:pass@localhost/jobhelper
REDIS_URL=redis://localhost:6379
API_KEY_SALT=your-secret-salt
LOG_LEVEL=INFO
CORS_ORIGINS=["https://yourdomain.com"]
```

### Production Checklist
- ✅ Use production WSGI server (Gunicorn + Uvicorn)
- ✅ Configure proper logging and monitoring
- ✅ Set up health checks and alerts
- ✅ Configure rate limiting for your use case
- ✅ Use environment-specific configuration
- ✅ Set up SSL/TLS termination
- ✅ Configure backup and disaster recovery

## 🧪 Testing

### Run Test Suite

```bash
# All tests
pytest

# Specific test categories
pytest test_validation.py              # Schema validation tests
pytest test_recommendation_engine.py   # Matching algorithm tests
pytest test_auth_rate_limit_property.py # Property-based auth tests

# With coverage report
pytest --cov=. --cov-report=html
```

### Test Categories
- **Unit Tests** - Individual component testing
- **Integration Tests** - End-to-end workflow testing
- **Property-Based Tests** - Hypothesis-driven testing
- **Performance Tests** - Load and stress testing

## 📚 Documentation

### For API Users
- **[Getting Started](./docs/getting-started.md)** - Complete setup guide with examples
- **[API Reference](./docs/api-reference.md)** - Detailed endpoint documentation
- **[Schema Reference](./docs/schemas.md)** - Complete data model documentation
- **[Integration Examples](./docs/examples/)** - Code samples in Python, JavaScript, Java
- **[Error Handling](./docs/error-handling.md)** - Error codes and troubleshooting
- **[Rate Limits](./docs/rate-limits.md)** - Usage limits and best practices

### For Developers
- **[Architecture Guide](./docs/architecture.md)** - System design and components
- **[Development Setup](./docs/development.md)** - Local development environment
- **[Testing Guide](./docs/testing.md)** - Testing strategies and best practices
- **[Deployment Guide](./docs/deployment.md)** - Production deployment instructions

## Database Models

### APIKey
- Manages API keys for client authentication
- Supports different client tiers with varying rate limits
- Tracks usage and last access times

### RecommendationLog
- Logs all API requests for analytics and monitoring
- Tracks processing times and result counts
- Includes correlation IDs for request tracing

### Recommendation
- Stores individual recommendations with unique IDs
- Links to companies and includes match scores
- Contains detailed explanation factors for transparency

### RecommendationFeedback
- Collects user feedback on recommendations
- Supports learning system for continuous improvement
- Tracks user decisions and additional context

### ModelParameters
- Stores learning model parameters
- Supports versioning for model updates
- Enables continuous learning and improvement

## Development

### Running Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=external_api
```

### Database Migrations

```bash
# Create new migration
alembic revision --autogenerate -m "Description"

# Apply migrations
alembic upgrade head

# Rollback migration
alembic downgrade -1
```

### Code Quality

```bash
# Format code
black external_api/

# Lint code
flake8 external_api/

# Type checking
mypy external_api/
```

## Deployment

### Docker

```bash
# Build image
docker build -t jobhelper-external-api .

# Run container
docker run -p 8001:8001 --env-file .env jobhelper-external-api
```

### Production Considerations

- Use a production WSGI server (e.g., Gunicorn)
- Set up proper logging and monitoring
- Configure SSL/TLS certificates
- Set up database connection pooling
- Configure Redis for high availability
- Set up proper backup and disaster recovery

## API Endpoints

### Health Checks
- `GET /health` - Basic health check
- `GET /health/detailed` - Detailed health check with dependencies

### Matching (Coming Soon)
- `POST /v1/match/resume` - Match resume to companies
- `POST /v1/search/jobs` - Search companies by job requirements
- `GET /v1/status/{request_id}` - Check async operation status

### Feedback (Coming Soon)
- `POST /v1/feedback` - Provide recommendation feedback

## Security

- API key authentication for all endpoints
- Rate limiting with exponential backoff
- CORS configuration for allowed origins
- Input validation and sanitization
- Structured error responses without sensitive data
- Request correlation IDs for security monitoring

## Monitoring and Observability

- Structured JSON logging with correlation IDs
- Request/response logging with sanitized data
- Performance metrics collection
- Health check endpoints for all dependencies
- Error tracking and alerting capabilities

## 🤝 Support & Community

### Getting Help
- **📖 Documentation**: Complete guides and API reference
- **🐛 Issues**: [GitHub Issues](https://github.com/jobhelper/external-api/issues) for bug reports
- **💬 Discussions**: [GitHub Discussions](https://github.com/jobhelper/external-api/discussions) for questions
- **📧 Email**: api-support@jobhelper.com for integration support
- **📊 Status**: [status.jobhelper.com](https://status.jobhelper.com) for service status

### Contributing
1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Make your changes with tests
4. Run the test suite (`pytest`)
5. Submit a pull request

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

**Ready to integrate?** Start with our [Getting Started Guide](./docs/getting-started.md) or explore the [API Reference](./docs/api-reference.md) for detailed documentation.