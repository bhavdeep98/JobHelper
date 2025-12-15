# Schema Reference

Complete data model documentation for the JobHelper External API.

## Resume Data Schema

### ResumeData

The main resume object containing all candidate information.

```json
{
  "name": "string (required, 1-100 chars)",
  "email": "string (required, valid email format)",
  "phone": "string (optional, international format preferred)",
  "location": "string (optional, city, state/country format)",
  "skills": [Skill] (required, min 1 item),
  "experience": [Experience] (required, min 1 item),
  "education": [Education] (optional),
  "preferences": CareerPreferences (optional)
}
```

### Skill

Individual skill with proficiency level and experience.

```json
{
  "name": "string (required, 1-50 chars)",
  "level": "SkillLevel (required)",
  "years_experience": "number (optional, >= 0, <= 50)"
}
```

**SkillLevel Enum:**
- `"beginner"` - 0-1 years experience
- `"intermediate"` - 1-3 years experience  
- `"advanced"` - 3-7 years experience
- `"expert"` - 7+ years experience

### Experience

Work experience entry with role details.

```json
{
  "title": "string (required, 1-100 chars)",
  "company": "string (required, 1-100 chars)",
  "duration": "string (required, e.g., '2 years', '6 months')",
  "description": "string (optional, max 1000 chars)",
  "technologies": ["string"] (optional, max 20 items),
  "achievements": ["string"] (optional, max 10 items)
}
```

### Education

Educational background information.

```json
{
  "degree": "string (optional, e.g., 'Bachelor of Science')",
  "institution": "string (optional, university/school name)",
  "year": "integer (optional, graduation year)",
  "field": "string (optional, field of study)"
}
```

### CareerPreferences

Candidate preferences for job matching.

```json
{
  "remote_work": "boolean (optional, default: false)",
  "company_stage": [CompanyStage] (optional),
  "industry_preferences": ["string"] (optional, max 10 items),
  "role_types": ["string"] (optional, max 5 items),
  "salary_range": SalaryRange (optional)
}
```

**CompanyStage Enum:**
- `"seed"` - Pre-seed and seed stage
- `"series-a"` - Series A funding
- `"series-b"` - Series B funding
- `"series-c"` - Series C funding
- `"series-d"` - Series D+ funding
- `"ipo"` - IPO stage
- `"public"` - Public company

### SalaryRange

Salary expectations with currency.

```json
{
  "min": "number (optional, >= 0)",
  "max": "number (optional, >= min)",
  "currency": "string (optional, default: 'USD', ISO 4217 format)"
}
```

## Job Requirements Schema

### JobRequirements

Job search criteria for finding matching companies.

```json
{
  "skills": [RequiredSkill] (required, min 1 item),
  "experience_level": "ExperienceLevel (required)",
  "company_preferences": CompanyPreferences (optional),
  "role_type": "string (optional, e.g., 'software-engineer')",
  "salary_range": SalaryRange (optional)
}
```

### RequiredSkill

Skill requirement with importance level.

```json
{
  "name": "string (required, 1-50 chars)",
  "importance": "SkillImportance (required)"
}
```

**SkillImportance Enum:**
- `"required"` - Must have this skill
- `"preferred"` - Strongly preferred
- `"nice-to-have"` - Bonus if present

**ExperienceLevel Enum:**
- `"junior"` - 0-2 years experience
- `"mid"` - 2-5 years experience
- `"senior"` - 5-8 years experience
- `"staff"` - 8-12 years experience
- `"principal"` - 12+ years experience

### CompanyPreferences

Preferences for company characteristics.

```json
{
  "stages": [CompanyStage] (optional),
  "industries": ["string"] (optional, max 10 items),
  "locations": ["string"] (optional, max 10 items),
  "company_size": [CompanySize] (optional),
  "remote_friendly": "boolean (optional)"
}
```

**CompanySize Enum:**
- `"1-10"` - Startup (1-10 employees)
- `"11-50"` - Small company (11-50 employees)
- `"51-200"` - Medium company (51-200 employees)
- `"201-500"` - Large company (201-500 employees)
- `"501-1000"` - Enterprise (501-1000 employees)
- `"1000+"` - Large enterprise (1000+ employees)

## Response Schemas

### CompanyMatch

Company match result with scoring and explanation.

```json
{
  "recommendation_id": "string (unique identifier for feedback)",
  "company": Company,
  "match_score": "number (0-100, overall match quality)",
  "confidence": "number (0-1, confidence in the match)",
  "explanation": MatchExplanation
}
```

### Company

Company information and details.

```json
{
  "id": "integer (unique company identifier)",
  "name": "string (company name)",
  "description": "string (company description)",
  "sector_primary": "string (primary industry sector)",
  "funding_stage": "CompanyStage",
  "hq_city": "string (headquarters city)",
  "hq_country": "string (headquarters country)",
  "remote_friendly": "boolean (supports remote work)",
  "company_size": "CompanySize",
  "website": "string (optional, company website URL)",
  "logo_url": "string (optional, company logo URL)"
}
```

### MatchExplanation

Detailed explanation of why a company was matched.

```json
{
  "summary": "string (brief explanation summary)",
  "skill_alignment": ["string"] (specific skill matches),
  "experience_match": "string (experience level alignment)",
  "preference_alignment": ["string"] (preference matches),
  "hiring_signals": ["string"] (active hiring indicators),
  "potential_concerns": ["string"] (optional, potential issues)
}
```

### FeedbackRequest

User feedback on recommendations for learning.

```json
{
  "recommendation_id": "string (required, from match response)",
  "user_decision": "UserDecision (required)",
  "company_id": "integer (optional, for additional context)",
  "additional_context": "string (optional, max 500 chars)"
}
```

**UserDecision Enum:**
- `"accepted"` - User accepted the recommendation
- `"rejected"` - User rejected the recommendation
- `"applied"` - User applied to the company
- `"interested"` - User showed interest but didn't apply
- `"not_interested"` - User explicitly not interested

## Validation Rules

### General Rules

1. **String Length**: All strings have minimum and maximum length constraints
2. **Required Fields**: Fields marked as required must be present and non-empty
3. **Email Format**: Email addresses must be valid RFC 5322 format
4. **Numeric Ranges**: Numbers must be within specified ranges
5. **Array Limits**: Arrays have minimum and maximum item constraints
6. **Enum Values**: Enum fields must use exact values from allowed lists

### Business Rules

1. **Skills Validation**:
   - At least one skill required in resume
   - Skill names must be unique within a resume
   - Years of experience should align with skill level

2. **Experience Validation**:
   - At least one experience entry required
   - Duration should be reasonable (not negative or excessive)
   - Technologies should be relevant to the role

3. **Salary Range Validation**:
   - Maximum salary must be greater than minimum
   - Salary values must be positive
   - Currency codes must be valid ISO 4217

4. **Company Preferences**:
   - Industry preferences should use standard industry codes
   - Location preferences should use city, state/country format
   - Company stages should reflect actual funding stages

### Custom Validators

The API includes custom validators for:

- **Email Domain Validation**: Rejects placeholder domains (example.com, test.com)
- **Skill Level Consistency**: Warns if years of experience doesn't match skill level
- **Experience Duration Parsing**: Validates duration format and reasonableness
- **Technology Name Normalization**: Standardizes technology names (e.g., "JS" → "JavaScript")
- **Location Format**: Validates and normalizes location strings

## Error Response Schema

### ValidationError

Detailed validation error with field-specific information.

```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "string (human-readable error message)",
    "details": {
      "field_errors": [FieldError],
      "correlation_id": "string (for debugging)"
    }
  }
}
```

### FieldError

Specific field validation error.

```json
{
  "field": "string (field path, e.g., 'skills[0].name')",
  "message": "string (specific error message)",
  "invalid_value": "any (the invalid value provided)",
  "expected_format": "string (description of expected format)"
}
```

## Example Payloads

### Complete Resume Example

```json
{
  "resume": {
    "name": "Alex Johnson",
    "email": "alex.johnson@email.com",
    "phone": "+1-555-123-4567",
    "location": "San Francisco, CA, USA",
    "skills": [
      {
        "name": "Python",
        "level": "advanced",
        "years_experience": 5
      },
      {
        "name": "Machine Learning",
        "level": "intermediate",
        "years_experience": 3
      },
      {
        "name": "TensorFlow",
        "level": "intermediate",
        "years_experience": 2
      },
      {
        "name": "Docker",
        "level": "advanced",
        "years_experience": 4
      }
    ],
    "experience": [
      {
        "title": "Senior Data Scientist",
        "company": "AI Innovations Inc",
        "duration": "2 years",
        "description": "Led ML model development for recommendation systems",
        "technologies": ["Python", "TensorFlow", "Kubernetes", "AWS"],
        "achievements": [
          "Improved model accuracy by 25%",
          "Reduced inference time by 40%"
        ]
      },
      {
        "title": "Data Scientist",
        "company": "DataCorp",
        "duration": "3 years",
        "description": "Built predictive models for customer analytics",
        "technologies": ["Python", "Scikit-learn", "PostgreSQL"],
        "achievements": [
          "Deployed 5 production ML models",
          "Mentored 2 junior data scientists"
        ]
      }
    ],
    "education": [
      {
        "degree": "Master of Science",
        "institution": "Stanford University",
        "year": 2019,
        "field": "Computer Science"
      }
    ],
    "preferences": {
      "remote_work": true,
      "company_stage": ["series-a", "series-b", "series-c"],
      "industry_preferences": ["ai-ml", "fintech", "healthtech"],
      "role_types": ["data-scientist", "ml-engineer", "ai-researcher"],
      "salary_range": {
        "min": 150000,
        "max": 220000,
        "currency": "USD"
      }
    }
  }
}
```

### Job Requirements Example

```json
{
  "requirements": {
    "skills": [
      {
        "name": "React",
        "importance": "required"
      },
      {
        "name": "TypeScript",
        "importance": "required"
      },
      {
        "name": "Node.js",
        "importance": "preferred"
      },
      {
        "name": "GraphQL",
        "importance": "nice-to-have"
      }
    ],
    "experience_level": "senior",
    "company_preferences": {
      "stages": ["series-a", "series-b"],
      "industries": ["fintech", "edtech", "healthtech"],
      "locations": ["san-francisco", "new-york", "remote"],
      "company_size": ["51-200", "201-500"],
      "remote_friendly": true
    },
    "role_type": "senior-frontend-engineer",
    "salary_range": {
      "min": 140000,
      "max": 200000,
      "currency": "USD"
    }
  }
}
```

---

**Need implementation help?** Check out our [Integration Examples](./examples/) for language-specific code samples.