# External API Integration Design Document

## Overview

The External API Integration feature provides a comprehensive REST API service that enables third-party applications (specifically Me.Inc) to access JobHelper's intelligent job matching capabilities. The API accepts structured resume data or job requirements and returns ranked company matches with detailed explanations using an explainable recommendation engine that learns and improves over time.

The system is designed as a read-only service with sophisticated backend processing, featuring rate limiting, exponential backoff, comprehensive error handling, and API contracts defined using Amazon Smithy IDL. The architecture emphasizes scalability, reliability, and transparency in recommendation explanations.

## Architecture

### High-Level Architecture

```mermaid
flowchart TB
    subgraph "External Clients"
        MeInc[Me.Inc Application]
        OtherClients[Other Third-party Apps]
    end
    
    subgraph "API Gateway Layer"
        Gateway[API Gateway]
        RateLimit[Rate Limiter]
        Auth[API Key Auth]
    end
    
    subgraph "External API Service"
        Router[FastAPI Router]
        Validation[Schema Validation]
        RecommendationEngine[Explainable Recommendation Engine]
        LearningModule[Learning Module]
    end
    
    subgraph "Core JobHelper"
        ExistingAPI[Existing JobHelper API]
        Database[(PostgreSQL)]
        CompanyData[Company Data]
        UserData[User Data]
    end
    
    subgraph "Background Services"
        Scraper[Company Scraper]
        Cache[Redis Cache]
        JobQueue[Background Jobs]
    end
    
    MeInc --> Gateway
    OtherClients --> Gateway
    Gateway --> RateLimit
    RateLimit --> Auth
    Auth --> Router
    Router --> Validation
    Validation --> RecommendationEngine
    RecommendationEngine --> LearningModule
    RecommendationEngine --> ExistingAPI
    ExistingAPI --> Database
    RecommendationEngine --> Cache
    LearningModule --> Database
    JobQueue --> Scraper
    Scraper --> Database
```

### Service Integration Pattern

The External API will be implemented as a separate FastAPI service that integrates with the existing JobHelper backend through:

1. **Shared Database Access**: Direct access to the same PostgreSQL database for company and user data
2. **Service Composition**: Reusing existing business logic from the current JobHelper API
3. **Independent Deployment**: Separate service that can be scaled independently
4. **Shared Models**: Using the same SQLAlchemy models for data consistency

## Components and Interfaces

### 1. API Gateway Layer

**Rate Limiter Component**
- Implements token bucket algorithm for rate limiting
- Configurable limits per API key (e.g., 100 requests/minute, 1000 requests/hour)
- Exponential backoff recommendations in response headers
- Redis-backed for distributed rate limiting

**Authentication Component**
- Simple API key-based authentication
- API key validation and client identification
- Request logging and audit trail
- Support for different client tiers with varying rate limits

### 2. Schema Validation Component

**Resume Schema Validator**
- JSON Schema validation for structured resume data
- Required fields: name, email, skills[], experience[]
- Optional fields: education[], certifications[], projects[], preferences{}
- Detailed validation error responses with field-specific guidance

**Job Requirements Validator**
- Validation for job search criteria
- Support for skills, experience level, company stage, location preferences
- Flexible query structure for different search patterns

### 3. Explainable Recommendation Engine

**Core Matching Algorithm (MVP - Simplified)**
- Keyword-based scoring system combining:
  - Skill keyword matching between resume skills and company descriptions
  - Experience level matching (junior/mid/senior based on years)
  - Company stage preference filtering
  - Basic relevance scoring based on match count
  - Builds upon existing JobHelper matching logic for consistency

**Explanation Generator**
- Transparent reasoning for each match
- Confidence scores for different matching factors
- Specific examples of alignment (e.g., "React experience matches 3 open positions")
- Risk factors and potential concerns

**Learning Integration**
- Feedback incorporation mechanism
- Model weight adjustment based on user interactions
- A/B testing framework for recommendation improvements
- Performance tracking and metrics collection

### 4. Learning Module

**Feedback Exchange Mechanism**
- Each recommendation includes a unique `recommendation_id` for tracking
- Me.Inc can optionally send feedback when users make decisions about job postings
- Feedback includes user decision (accepted/rejected/applied/interested/not_interested)
- System correlates feedback with original recommendation factors for targeted learning

**Feedback Processing**
- Stores user feedback on recommendations with decision outcomes
- Links feedback to specific match factors that influenced the original recommendation
- Aggregates feedback patterns across users and companies to identify successful matching patterns
- Tracks conversion rates from recommendations to actual applications/acceptances

**Model Adaptation**
- Adjusts recommendation weights based on real user decisions (not just implicit feedback)
- Implements online learning algorithms that prioritize factors leading to acceptances/applications
- Maintains model versioning for rollback capabilities
- Tracks recommendation accuracy and conversion rates over time
- Uses reinforcement learning principles where user acceptances are positive rewards

## Data Models

### External API Specific Models

```python
class APIKey(Base):
    __tablename__ = "api_keys"
    id = Column(Integer, primary_key=True)
    key_hash = Column(String, unique=True, index=True)
    client_name = Column(String)
    tier = Column(String, default="standard")  # standard, premium, enterprise
    rate_limit_per_minute = Column(Integer, default=100)
    rate_limit_per_hour = Column(Integer, default=1000)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    last_used_at = Column(DateTime(timezone=True))

class RecommendationFeedback(Base):
    __tablename__ = "recommendation_feedback"
    id = Column(Integer, primary_key=True)
    api_key_id = Column(Integer, ForeignKey("api_keys.id"))
    company_id = Column(Integer, ForeignKey("portfolio_company.id"))
    resume_hash = Column(String)  # Hash of resume data for privacy
    feedback_type = Column(String)  # positive, negative, applied, rejected
    match_score = Column(Float)
    explanation_factors = Column(JSON)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

class RecommendationLog(Base):
    __tablename__ = "recommendation_logs"
    id = Column(Integer, primary_key=True)
    api_key_id = Column(Integer, ForeignKey("api_keys.id"))
    request_type = Column(String)  # resume_match, job_search
    input_hash = Column(String)
    results_count = Column(Integer)
    processing_time_ms = Column(Integer)
    model_version = Column(String)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
```

### Resume Data Schema

```json
{
  "type": "object",
  "required": ["name", "email", "skills", "experience"],
  "properties": {
    "name": {"type": "string", "minLength": 1},
    "email": {"type": "string", "format": "email"},
    "phone": {"type": "string"},
    "location": {"type": "string"},
    "skills": {
      "type": "array",
      "items": {
        "type": "object",
        "required": ["name", "level"],
        "properties": {
          "name": {"type": "string"},
          "level": {"type": "string", "enum": ["beginner", "intermediate", "advanced", "expert"]},
          "years_experience": {"type": "number", "minimum": 0}
        }
      }
    },
    "experience": {
      "type": "array",
      "items": {
        "type": "object",
        "required": ["title", "company", "duration"],
        "properties": {
          "title": {"type": "string"},
          "company": {"type": "string"},
          "duration": {"type": "string"},
          "description": {"type": "string"},
          "technologies": {"type": "array", "items": {"type": "string"}},
          "achievements": {"type": "array", "items": {"type": "string"}}
        }
      }
    },
    "education": {
      "type": "array",
      "items": {
        "type": "object",
        "properties": {
          "degree": {"type": "string"},
          "institution": {"type": "string"},
          "year": {"type": "integer"},
          "field": {"type": "string"}
        }
      }
    },
    "preferences": {
      "type": "object",
      "properties": {
        "remote_work": {"type": "boolean"},
        "company_stage": {"type": "array", "items": {"type": "string"}},
        "industry_preferences": {"type": "array", "items": {"type": "string"}},
        "role_types": {"type": "array", "items": {"type": "string"}},
        "salary_range": {
          "type": "object",
          "properties": {
            "min": {"type": "number"},
            "max": {"type": "number"},
            "currency": {"type": "string", "default": "USD"}
          }
        }
      }
    }
  }
}
```

## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system-essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

Based on the prework analysis, I'll focus on the most critical properties that provide unique validation value:

**Property 1: Resume schema validation completeness**
*For any* resume data submission, the validation process should accept all data that conforms to the defined JSON schema and reject all data that violates required field constraints or format specifications
**Validates: Requirements 1.1, 9.1, 9.2**

**Property 2: Match result structure consistency**
*For any* successful matching operation, all returned match objects should contain normalized scores (0-100), detailed explanations with specific reasoning factors, and confidence indicators
**Validates: Requirements 1.3, 7.1, 7.2**

**Property 3: Authentication and rate limiting enforcement**
*For any* API request, valid API keys should be accepted and invalid keys rejected with 401 status, and requests exceeding rate limits should return 429 status with exponential backoff headers
**Validates: Requirements 3.1, 3.2, 3.3, 3.4**

**Property 4: Error handling consistency**
*For any* error condition (validation failures, internal errors, service unavailability), the API should return appropriate HTTP status codes with structured error responses containing detailed, actionable information
**Validates: Requirements 1.5, 4.1, 4.5, 9.5**

**Property 5: Learning system feedback integration**
*For any* feedback provided on recommendations using valid recommendation_id, the system should store the user decision with proper associations and incorporate it into future recommendation generation, resulting in measurable improvements to recommendation quality for similar profiles
**Validates: Requirements 8.1, 8.2, 8.3**

**Property 6: Recommendation explanation transparency**
*For any* generated recommendation, the explanation should include specific skill alignments, experience matches, confidence levels, and contributing factors that allow users to understand why the match was suggested
**Validates: Requirements 7.2, 8.4**

**Property 7: Async processing and status tracking**
*For any* expensive operation that requires background processing, the system should return 202 Accepted immediately with status tracking endpoints and handle the operation asynchronously without blocking the client
**Validates: Requirements 4.4, 10.3**

**Property 8: Concurrent request handling**
*For any* set of concurrent requests within rate limits, the system should process them efficiently without degradation and maintain response quality regardless of load
**Validates: Requirements 10.1, 10.5**

## Error Handling

### Error Response Structure

All API errors follow a consistent structure:

```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Resume data validation failed",
    "details": {
      "field_errors": [
        {
          "field": "skills",
          "message": "Required field missing",
          "expected_format": "Array of skill objects with name and level"
        }
      ],
      "correlation_id": "req_123456789"
    }
  }
}
```

### Error Categories

1. **Validation Errors (400)**
   - Schema validation failures
   - Missing required fields
   - Invalid data formats
   - Business rule violations

2. **Authentication Errors (401)**
   - Invalid API key
   - Expired API key
   - Missing authentication header

3. **Rate Limiting Errors (429)**
   - Request rate exceeded
   - Quota limits reached
   - Exponential backoff required

4. **Server Errors (500, 502, 503)**
   - Internal processing errors
   - Database connection failures
   - External service unavailability
   - Circuit breaker activation

### Retry and Backoff Strategy

- **Exponential Backoff**: Base delay of 1 second, multiplier of 2, max delay of 60 seconds
- **Jitter**: Random variation (±25%) to prevent thundering herd
- **Circuit Breaker**: Open after 5 consecutive failures, half-open after 30 seconds
- **Retry Headers**: `Retry-After` header with recommended delay

## Testing Strategy

### Unit Testing Approach

Unit tests will focus on:
- Schema validation logic with valid and invalid inputs
- Recommendation algorithm components in isolation
- Rate limiting and authentication mechanisms
- Error handling and response formatting
- Learning module feedback processing

### Property-Based Testing Approach

The system will use **Hypothesis** (Python) as the property-based testing library, configured to run a minimum of 100 iterations per property test.

Property-based tests will verify:

1. **Schema Validation Properties**
   - Generate random valid resume data and verify acceptance
   - Generate random invalid data and verify rejection with proper errors
   - Test edge cases like empty arrays, null values, and boundary conditions

2. **Recommendation Engine Properties**
   - Generate random resume/company combinations and verify consistent scoring
   - Test that explanations always contain required reasoning components
   - Verify score normalization remains within 0-100 range

3. **Rate Limiting Properties**
   - Generate request patterns and verify rate limiting behavior
   - Test exponential backoff calculation accuracy
   - Verify different client tiers receive appropriate limits

4. **Learning System Properties**
   - Generate feedback patterns and verify model adaptation
   - Test that feedback incorporation produces measurable changes
   - Verify recommendation consistency with learned preferences

Each property-based test will be tagged with comments explicitly referencing the correctness property:
- **Feature: external-api-integration, Property 1: Resume schema validation completeness**
- **Feature: external-api-integration, Property 2: Match result structure consistency**
- And so forth for all properties

### Integration Testing

Integration tests will verify:
- End-to-end API workflows from request to response
- Database integration and transaction handling
- External service integration (scraping, caching)
- Background job processing and status tracking

### Performance Testing

Performance tests will validate:
- Response times under various load conditions
- Concurrent request handling capabilities
- Memory usage and resource consumption
- Rate limiting accuracy under high load

## Simplified MVP Approach

### Recommendation Engine Simplification

For the MVP, we'll implement a simplified but effective recommendation engine that:

1. **Reuses Existing Logic**: Builds upon the current JobHelper matching system in `backend/main.py` which already implements keyword-based matching
2. **Simple Skill Matching**: Compares resume skills array against company descriptions using keyword overlap
3. **Experience Level Mapping**: Maps years of experience to levels (0-2 years = Junior, 3-5 = Mid, 6+ = Senior)
4. **Basic Scoring**: Simple additive scoring where each matched skill adds points, experience level match adds bonus
5. **Clear Explanations**: Plain language explanations like "React skill matches company description" and "5 years experience aligns with Senior level positions"

This approach provides:
- **Fast Implementation**: Leverages existing, tested matching logic
- **Explainable Results**: Clear, understandable reasoning for matches
- **Good Performance**: Simple algorithms that scale well
- **Foundation for Growth**: Easy to enhance with more sophisticated algorithms later

### Example Simplified Scoring
```python
def calculate_match_score(resume_skills, company_description, experience_years):
    score = 0
    explanations = []
    
    # Skill matching (simple keyword overlap)
    for skill in resume_skills:
        if skill.lower() in company_description.lower():
            score += 10
            explanations.append(f"{skill} skill matches company description")
    
    # Experience level matching
    experience_level = get_experience_level(experience_years)
    if experience_level in company_description.lower():
        score += 20
        explanations.append(f"{experience_years} years experience matches {experience_level} level")
    
    return min(score, 100), explanations  # Cap at 100
```

## Implementation Architecture

### Smithy Service Definition

The API will be defined using Amazon Smithy IDL for type safety and automatic documentation generation:

```smithy
$version: "2"

namespace com.jobhelper.external.api

use aws.protocols#restJson1

@restJson1
service ExternalJobMatchingAPI {
    version: "2024-01-01"
    operations: [
        MatchResumeToJobs
        SearchJobsByRequirements
        ProvideFeedback
        GetRecommendationStatus
    ]
}

@http(method: "POST", uri: "/v1/match/resume")
operation MatchResumeToJobs {
    input: ResumeMatchRequest
    output: JobMatchResponse
    errors: [ValidationError, AuthenticationError, RateLimitError]
}

@http(method: "POST", uri: "/v1/feedback")
operation ProvideFeedback {
    input: FeedbackRequest
    output: FeedbackResponse
    errors: [ValidationError, AuthenticationError]
}

structure ResumeMatchRequest {
    @required
    resume: ResumeData
    
    preferences: MatchingPreferences
}

structure ResumeData {
    @required
    name: String
    
    @required
    email: String
    
    @required
    skills: SkillList
    
    @required
    experience: ExperienceList
    
    education: EducationList
    preferences: CareerPreferences
}

structure FeedbackRequest {
    @required
    recommendation_id: String
    
    @required
    user_decision: UserDecision
    
    company_id: Long
    additional_context: String
}

structure FeedbackResponse {
    success: Boolean
    message: String
    learning_impact: String
}

enum UserDecision {
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    APPLIED = "applied"
    INTERESTED = "interested"
    NOT_INTERESTED = "not_interested"
}
```

### Service Layer Architecture

```python
# External API Service Structure
external_api/
├── main.py                 # FastAPI application entry point
├── routers/
│   ├── matching.py         # Resume and job matching endpoints
│   ├── feedback.py         # Learning feedback endpoints
│   └── health.py          # Health check and status endpoints
├── services/
│   ├── recommendation_engine.py  # Core recommendation logic
│   ├── learning_service.py       # Feedback processing and learning
│   ├── validation_service.py     # Schema validation
│   └── rate_limiting.py          # Rate limiting implementation
├── models/
│   ├── external_models.py  # External API specific models
│   └── schemas.py         # Pydantic schemas for validation
├── middleware/
│   ├── auth.py            # API key authentication
│   ├── rate_limit.py      # Rate limiting middleware
│   └── logging.py         # Request/response logging
└── utils/
    ├── smithy_generator.py # Smithy schema generation
    └── error_handlers.py  # Centralized error handling
```

### Database Integration

The external API will extend the existing JobHelper database with additional tables:

```sql
-- API Keys and Authentication
CREATE TABLE api_keys (
    id SERIAL PRIMARY KEY,
    key_hash VARCHAR(255) UNIQUE NOT NULL,
    client_name VARCHAR(255) NOT NULL,
    tier VARCHAR(50) DEFAULT 'standard',
    rate_limit_per_minute INTEGER DEFAULT 100,
    rate_limit_per_hour INTEGER DEFAULT 1000,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    last_used_at TIMESTAMP WITH TIME ZONE
);

-- Recommendation Tracking
CREATE TABLE recommendations (
    id SERIAL PRIMARY KEY,
    recommendation_id VARCHAR(255) UNIQUE NOT NULL,
    api_key_id INTEGER REFERENCES api_keys(id),
    company_id INTEGER REFERENCES portfolio_company(id),
    resume_hash VARCHAR(255) NOT NULL,
    match_score FLOAT NOT NULL,
    explanation_factors JSONB NOT NULL,
    model_version VARCHAR(50) NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Recommendation Feedback for Learning
CREATE TABLE recommendation_feedback (
    id SERIAL PRIMARY KEY,
    recommendation_id VARCHAR(255) REFERENCES recommendations(recommendation_id),
    user_decision VARCHAR(50) NOT NULL, -- accepted, rejected, applied, interested, not_interested
    additional_context TEXT,
    feedback_received_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Request Logging and Analytics
CREATE TABLE recommendation_logs (
    id SERIAL PRIMARY KEY,
    api_key_id INTEGER REFERENCES api_keys(id),
    request_type VARCHAR(50) NOT NULL,
    input_hash VARCHAR(255) NOT NULL,
    results_count INTEGER,
    processing_time_ms INTEGER,
    model_version VARCHAR(50),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Learning Model Parameters
CREATE TABLE model_parameters (
    id SERIAL PRIMARY KEY,
    parameter_name VARCHAR(255) NOT NULL,
    parameter_value JSONB NOT NULL,
    model_version VARCHAR(50) NOT NULL,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);
```

### Feedback Learning Workflow

**Step 1: Recommendation Generation**
1. Me.Inc sends resume data to `/v1/match/resume`
2. System generates recommendations with unique `recommendation_id` for each match
3. Each recommendation is stored in the database with match factors and scores
4. Response includes `recommendation_id` for each company match

**Step 2: User Decision Tracking (Optional)**
1. User reviews recommendations in Me.Inc application
2. User makes decisions: applies to job, shows interest, or rejects
3. Me.Inc optionally sends feedback to `/v1/feedback` with:
   - `recommendation_id` from original response
   - `user_decision` (accepted/rejected/applied/interested/not_interested)
   - Optional `additional_context` for rejection reasons

**Step 3: Learning Integration**
1. System correlates feedback with original recommendation factors
2. Positive decisions (accepted/applied) strengthen matching factors that contributed
3. Negative decisions (rejected/not_interested) weaken those factors
4. Learning algorithm adjusts weights for future recommendations
5. System tracks conversion rates and recommendation quality metrics

**Example Response with Tracking IDs**:
```json
{
  "matches": [
    {
      "recommendation_id": "rec_abc123def456",
      "company": {
        "id": 1234,
        "name": "TechStartup Inc",
        "description": "AI-powered analytics platform"
      },
      "match_score": 87,
      "explanation": {
        "skill_alignment": "React (expert) matches 3 open positions",
        "experience_match": "5 years backend experience aligns with Senior role",
        "confidence": 0.85
      }
    }
  ]
}
```

**Example Feedback Request**:
```json
{
  "recommendation_id": "rec_abc123def456",
  "user_decision": "applied",
  "additional_context": "Applied for Senior Frontend Developer position"
}
```

### Caching Strategy

**Redis Integration**:
- Rate limiting counters (TTL-based)
- Company data caching (1 hour TTL)
- Recommendation results caching (30 minutes TTL)
- API key validation caching (5 minutes TTL)

**Cache Keys**:
```
rate_limit:{api_key}:{window}
company_data:{company_id}
recommendations:{resume_hash}:{preferences_hash}
api_key_valid:{key_hash}
```

### Monitoring and Observability

**Metrics Collection**:
- Request rate and response times per endpoint
- Error rates by error type and client
- Recommendation quality metrics (click-through rates, feedback scores)
- Cache hit/miss ratios
- Database query performance

**Logging Strategy**:
- Structured JSON logging with correlation IDs
- Request/response logging with sanitized data
- Error logging with stack traces and context
- Performance logging for slow operations

**Health Checks**:
- Database connectivity
- Redis availability
- External service dependencies
- Model performance metrics
- Rate limiting system status

This design provides a robust, scalable, and maintainable external API that integrates seamlessly with the existing JobHelper platform while providing the advanced features required by Me.Inc and other potential clients.