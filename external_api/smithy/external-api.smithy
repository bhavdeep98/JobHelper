$version: "2"

namespace com.jobhelper.external.api

use aws.protocols#restJson1
use smithy.framework#ValidationException

/// External API service for JobHelper's intelligent job matching capabilities.
/// Provides third-party applications with access to resume matching, job search,
/// and recommendation feedback functionality.
@restJson1
service ExternalJobMatchingAPI {
    version: "2024-12-12"
    operations: [
        MatchResumeToJobs
        SearchJobsByRequirements
        ProvideFeedback
        GetRecommendationStatus
        GetFeedbackStatistics
        GetHealthStatus
        GetDetailedHealthStatus
    ]
    errors: [
        ValidationError
        AuthenticationError
        RateLimitError
        NotFoundError
        InternalServerError
        ServiceUnavailableError
    ]
}

/// Match resume data against companies in the database
@http(method: "POST", uri: "/v1/match/resume")
operation MatchResumeToJobs {
    input: ResumeMatchRequest
    output: ResumeMatchResponse
    errors: [
        ValidationError
        AuthenticationError
        RateLimitError
        InternalServerError
        ServiceUnavailableError
    ]
}

/// Search companies based on job requirements and criteria
@http(method: "POST", uri: "/v1/search/jobs")
operation SearchJobsByRequirements {
    input: JobSearchRequest
    output: JobSearchResponse
    errors: [
        ValidationError
        AuthenticationError
        RateLimitError
        InternalServerError
        ServiceUnavailableError
    ]
}

/// Submit feedback on recommendation results for learning system
@http(method: "POST", uri: "/v1/feedback")
operation ProvideFeedback {
    input: FeedbackRequest
    output: FeedbackResponse
    errors: [
        ValidationError
        AuthenticationError
        NotFoundError
        RateLimitError
        InternalServerError
    ]
}

/// Get status of asynchronous recommendation operations
@http(method: "GET", uri: "/v1/status/{requestId}")
operation GetRecommendationStatus {
    input: StatusRequest
    output: AsyncStatusResponse
    errors: [
        AuthenticationError
        NotFoundError
        RateLimitError
        InternalServerError
    ]
}

/// Get feedback statistics for the authenticated API key
@http(method: "GET", uri: "/v1/feedback/stats")
operation GetFeedbackStatistics {
    input: FeedbackStatsRequest
    output: FeedbackStatsResponse
    errors: [
        AuthenticationError
        RateLimitError
        InternalServerError
    ]
}

/// Basic health check endpoint
@http(method: "GET", uri: "/health")
operation GetHealthStatus {
    input: HealthRequest
    output: HealthResponse
}

/// Detailed health check with service status
@http(method: "GET", uri: "/health/detailed")
operation GetDetailedHealthStatus {
    input: DetailedHealthRequest
    output: DetailedHealthResponse
}

//
// Input Structures
//

structure ResumeMatchRequest {
    /// Structured resume data for matching
    @required
    resume: ResumeData
    
    /// Maximum number of results to return (1-100)
    @httpQuery("max_results")
    maxResults: Integer = 20
    
    /// Minimum match score threshold (0.0-100.0)
    @httpQuery("min_score_threshold")
    minScoreThreshold: Float = 30.0
}

structure JobSearchRequest {
    /// Job requirements and search criteria
    @required
    jobRequirements: JobRequirements
    
    /// Additional matching preferences
    matchingPreferences: MatchingPreferences
}

structure FeedbackRequest {
    /// Unique recommendation ID from match response
    @required
    recommendationId: String
    
    /// User's decision on the recommendation
    @required
    userDecision: UserDecision
    
    /// Optional context for the decision
    additionalContext: String
}

structure StatusRequest {
    /// Unique request ID for async operation
    @required
    @httpLabel
    requestId: String
}

structure FeedbackStatsRequest {
    // No additional parameters - uses authenticated API key
}

structure HealthRequest {
    // No parameters for basic health check
}

structure DetailedHealthRequest {
    // No parameters for detailed health check
}

//
// Output Structures
//

structure ResumeMatchResponse {
    /// List of matched companies
    @required
    matches: CompanyMatches
    
    /// Total number of matches found
    @required
    totalMatches: Integer
    
    /// Search metadata and parameters
    @required
    searchMetadata: Document
    
    /// Processing time in milliseconds
    @required
    processingTimeMs: Integer
    
    /// Recommendation model version used
    @required
    recommendationModelVersion: String
    
    /// Whether response was generated in degraded mode
    degradedMode: Boolean = false
    
    /// Reason for degraded mode if applicable
    degradationReason: String
    
    /// Warnings about service availability or data freshness
    warnings: StringList
}

structure JobSearchResponse {
    /// List of matched companies
    @required
    matches: CompanyMatches
    
    /// Total number of matches found
    @required
    totalMatches: Integer
    
    /// Applied search criteria
    @required
    searchCriteria: Document
    
    /// Processing time in milliseconds
    @required
    processingTimeMs: Integer
    
    /// Recommendation model version used
    @required
    recommendationModelVersion: String
    
    /// Whether response was generated in degraded mode
    degradedMode: Boolean = false
    
    /// Reason for degraded mode if applicable
    degradationReason: String
    
    /// Warnings about service availability or data freshness
    warnings: StringList
}

structure FeedbackResponse {
    /// Whether feedback was processed successfully
    @required
    success: Boolean
    
    /// Response message
    @required
    message: String
    
    /// Recommendation ID that received feedback
    @required
    recommendationId: String
    
    /// Description of learning impact
    learningImpact: String
}

structure AsyncStatusResponse {
    /// Unique request ID
    @required
    requestId: String
    
    /// Current status
    @required
    status: AsyncStatus
    
    /// Progress percentage (0.0-1.0)
    progress: Float
    
    /// Estimated completion time
    estimatedCompletion: Timestamp
    
    /// Result data if completed
    result: Document
    
    /// Error message if failed
    errorMessage: String
}

structure FeedbackStatsResponse {
    /// Total recommendations generated
    @required
    totalRecommendations: Integer
    
    /// Total feedback received
    @required
    totalFeedbackReceived: Integer
    
    /// Feedback rate percentage
    @required
    feedbackRate: Float
    
    /// Breakdown by decision type
    @required
    decisionBreakdown: Document
    
    /// Conversion rate percentage
    @required
    conversionRate: Float
    
    /// API key client name
    @required
    apiKeyClient: String
    
    /// Whether statistics are in degraded mode
    degradedMode: Boolean = false
}

structure HealthResponse {
    /// Service health status
    @required
    status: String
    
    /// Current timestamp
    @required
    timestamp: Timestamp
    
    /// Service version
    @required
    version: String
}

structure DetailedHealthResponse {
    /// Overall service health status
    @required
    status: String
    
    /// Current timestamp
    @required
    timestamp: Timestamp
    
    /// Service version
    @required
    version: String
    
    /// Individual service component statuses
    @required
    services: ServiceHealthMap
    
    /// System metrics
    metrics: Document
}

//
// Core Data Structures
//

structure ResumeData {
    /// Full name (required)
    @required
    name: String
    
    /// Email address (required)
    @required
    email: String
    
    /// Skills and proficiencies (required, min 1 item)
    @required
    skills: SkillList
    
    /// Work experience (required, min 1 item)
    @required
    experience: ExperienceList
    
    /// Phone number (optional)
    phone: String
    
    /// Location (optional)
    location: String
    
    /// Education history (optional)
    education: EducationList
    
    /// Career preferences (optional)
    preferences: CareerPreferences
}

structure JobRequirements {
    /// Required skills with importance weights (required, min 1 item)
    @required
    requiredSkills: RequiredSkillList
    
    /// Desired experience level
    experienceLevel: ExperienceLevel
    
    /// Minimum years of total experience
    minYearsExperience: Float
    
    /// Preferred company funding stages
    companyStages: CompanyStageList
    
    /// Preferred company sizes
    companySizes: CompanySizeList
    
    /// Preferred industries
    industries: StringList
    
    /// Preferred role titles or keywords
    roleTitles: StringList
    
    /// Preferred role types
    roleTypes: StringList
    
    /// Location and remote work preferences
    locationPreferences: LocationPreference
    
    /// Salary and compensation requirements
    salaryRequirements: SalaryRequirement
    
    /// Companies to exclude from results
    excludeCompanies: StringList
    
    /// Required benefits or perks
    mustHaveBenefits: StringList
    
    /// Maximum number of results to return (1-100)
    maxResults: Integer = 20
    
    /// Minimum match score threshold (0.0-1.0)
    minMatchScore: Float = 0.3
}

structure MatchingPreferences {
    /// Prioritize companies with recent funding
    prioritizeRecentFunding: Boolean = false
    
    /// Prioritize companies in growth stage
    prioritizeGrowthStage: Boolean = false
    
    /// Include companies in stealth mode
    includeSteathCompanies: Boolean = true
    
    /// Prioritize companies with diversity initiatives
    diversityFocus: Boolean = false
    
    /// Level of detail in match explanations
    explanationDetailLevel: ExplanationDetailLevel = "standard"
}

structure CompanyMatch {
    /// Unique recommendation ID for tracking
    @required
    recommendationId: String
    
    /// Company information
    @required
    company: CompanyInfo
    
    /// Detailed match explanation
    @required
    explanation: MatchExplanation
    
    /// Rank in the result set
    @required
    rank: Integer
}

structure CompanyInfo {
    /// Company ID
    @required
    id: Long
    
    /// Company name
    @required
    name: String
    
    /// Company description
    description: String
    
    /// Company website
    website: String
    
    /// Primary industry
    industry: String
    
    /// Funding stage
    stage: String
    
    /// Company size
    size: String
    
    /// Company location
    location: String
    
    /// Remote work policy
    remotePolicy: String
}

structure MatchExplanation {
    /// Overall match score (0-100)
    @required
    overallScore: Float
    
    /// Confidence level of the match
    @required
    confidence: MatchConfidence
    
    /// Detailed skill alignment analysis
    skillAlignments: SkillAlignmentList
    
    /// Experience level alignment
    experienceAlignment: ExperienceAlignment
    
    /// Skills match score (0-100)
    @required
    skillScore: Float
    
    /// Experience match score (0-100)
    @required
    experienceScore: Float
    
    /// Preference alignment score (0-100)
    @required
    preferenceScore: Float
    
    /// Key strengths of this match
    strengths: StringList
    
    /// Potential concerns or gaps
    concerns: StringList
    
    /// Recent hiring signals from the company
    hiringSignals: StringList
    
    /// Cultural fit indicators
    culturalFitIndicators: StringList
}

structure Skill {
    /// Skill name
    @required
    name: String
    
    /// Proficiency level
    @required
    level: SkillLevel
    
    /// Years of experience with this skill
    yearsExperience: Float
}

structure Experience {
    /// Job title
    @required
    title: String
    
    /// Company name
    @required
    company: String
    
    /// Duration description
    @required
    duration: String
    
    /// Job description
    description: String
    
    /// Technologies used in this role
    technologies: StringList
    
    /// Key achievements in this role
    achievements: StringList
}

structure Education {
    /// Degree name
    degree: String
    
    /// Institution name
    institution: String
    
    /// Graduation year
    year: Integer
    
    /// Field of study
    field: String
}

structure CareerPreferences {
    /// Remote work preference
    remoteWork: Boolean
    
    /// Preferred company stages
    companyStage: StringList
    
    /// Preferred industries
    industryPreferences: StringList
    
    /// Preferred role types
    roleTypes: StringList
    
    /// Salary expectations
    salaryRange: SalaryRange
}

structure SalaryRange {
    /// Minimum salary
    min: Float
    
    /// Maximum salary
    max: Float
    
    /// Currency code
    @required
    currency: String = "USD"
}

structure RequiredSkill {
    /// Skill name
    @required
    name: String
    
    /// Importance weight (0.1-10.0)
    importance: Float = 1.0
    
    /// Minimum years of experience required
    minYears: Float
}

structure LocationPreference {
    /// Preferred cities
    cities: StringList
    
    /// Preferred states/provinces
    states: StringList
    
    /// Preferred countries
    countries: StringList
    
    /// Remote work policy preference
    remotePolicy: RemotePolicy
}

structure SalaryRequirement {
    /// Minimum acceptable salary
    minSalary: Float
    
    /// Maximum expected salary
    maxSalary: Float
    
    /// Currency code
    @required
    currency: String = "USD"
    
    /// Whether equity compensation is acceptable
    equityAcceptable: Boolean
}

structure SkillAlignment {
    /// Name of the skill
    @required
    skillName: String
    
    /// User's proficiency level
    @required
    userLevel: String
    
    /// Required proficiency level
    requiredLevel: String
    
    /// Match strength (0.0-1.0)
    @required
    matchStrength: Float
    
    /// Explanation of the match
    @required
    explanation: String
}

structure ExperienceAlignment {
    /// User's years of experience
    @required
    userYears: Float
    
    /// Required years of experience
    requiredYears: Float
    
    /// Whether experience level matches
    @required
    levelMatch: Boolean
    
    /// Explanation of the experience match
    @required
    explanation: String
}

//
// Enumerations
//

enum SkillLevel {
    BEGINNER = "beginner"
    INTERMEDIATE = "intermediate"
    ADVANCED = "advanced"
    EXPERT = "expert"
}

enum ExperienceLevel {
    ENTRY = "entry"
    JUNIOR = "junior"
    MID = "mid"
    SENIOR = "senior"
    STAFF = "staff"
    PRINCIPAL = "principal"
    EXECUTIVE = "executive"
}

enum CompanyStage {
    PRE_SEED = "pre-seed"
    SEED = "seed"
    SERIES_A = "series-a"
    SERIES_B = "series-b"
    SERIES_C = "series-c"
    SERIES_D = "series-d"
    SERIES_E = "series-e"
    GROWTH = "growth"
    IPO = "ipo"
    PUBLIC = "public"
}

enum CompanySize {
    STARTUP = "startup"
    SMALL = "small"
    MEDIUM = "medium"
    LARGE = "large"
    ENTERPRISE = "enterprise"
}

enum RemotePolicy {
    REMOTE_ONLY = "remote-only"
    REMOTE_FIRST = "remote-first"
    HYBRID = "hybrid"
    OFFICE_ONLY = "office-only"
    FLEXIBLE = "flexible"
}

enum UserDecision {
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    APPLIED = "applied"
    INTERESTED = "interested"
    NOT_INTERESTED = "not_interested"
}

enum MatchConfidence {
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    VERY_HIGH = "very_high"
}

enum AsyncStatus {
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
}

enum ExplanationDetailLevel {
    MINIMAL = "minimal"
    STANDARD = "standard"
    DETAILED = "detailed"
}

//
// Lists and Maps
//

list SkillList {
    member: Skill
}

list ExperienceList {
    member: Experience
}

list EducationList {
    member: Education
}

list RequiredSkillList {
    member: RequiredSkill
}

list CompanyStageList {
    member: CompanyStage
}

list CompanySizeList {
    member: CompanySize
}

list StringList {
    member: String
}

list CompanyMatches {
    member: CompanyMatch
}

list SkillAlignmentList {
    member: SkillAlignment
}

map ServiceHealthMap {
    key: String
    value: ServiceHealth
}

structure ServiceHealth {
    /// Service status
    @required
    status: String
    
    /// Response time in milliseconds
    responseTimeMs: Integer
    
    /// Last check timestamp
    lastCheck: Timestamp
    
    /// Error message if unhealthy
    errorMessage: String
}

//
// Error Structures
//

/// Validation error for invalid input data
@error("client")
@httpError(400)
structure ValidationError {
    /// Error code
    @required
    code: String = "VALIDATION_ERROR"
    
    /// Error message
    @required
    message: String
    
    /// Detailed validation errors
    details: ValidationErrorDetails
}

structure ValidationErrorDetails {
    /// Field-specific validation errors
    fieldErrors: FieldErrorList
    
    /// Request correlation ID
    correlationId: String
}

structure FieldError {
    /// Field that failed validation
    @required
    field: String
    
    /// Error message
    @required
    message: String
    
    /// Invalid value provided
    invalidValue: String
    
    /// Expected format or example
    expectedFormat: String
}

list FieldErrorList {
    member: FieldError
}

/// Authentication error for invalid or missing API keys
@error("client")
@httpError(401)
structure AuthenticationError {
    /// Error code
    @required
    code: String = "AUTHENTICATION_ERROR"
    
    /// Error message
    @required
    message: String
    
    /// Request correlation ID
    correlationId: String
}

/// Rate limiting error when request limits are exceeded
@error("client")
@httpError(429)
structure RateLimitError {
    /// Error code
    @required
    code: String = "RATE_LIMIT_ERROR"
    
    /// Error message
    @required
    message: String
    
    /// Seconds to wait before retrying
    retryAfter: Integer
    
    /// Request correlation ID
    correlationId: String
}

/// Resource not found error
@error("client")
@httpError(404)
structure NotFoundError {
    /// Error code
    @required
    code: String = "NOT_FOUND_ERROR"
    
    /// Error message
    @required
    message: String
    
    /// Resource type that was not found
    resourceType: String
    
    /// Resource ID that was not found
    resourceId: String
    
    /// Request correlation ID
    correlationId: String
}

/// Internal server error for unexpected failures
@error("server")
@httpError(500)
structure InternalServerError {
    /// Error code
    @required
    code: String = "INTERNAL_SERVER_ERROR"
    
    /// Error message
    @required
    message: String
    
    /// Request correlation ID
    correlationId: String
}

/// Service unavailable error for temporary outages
@error("server")
@httpError(503)
structure ServiceUnavailableError {
    /// Error code
    @required
    code: String = "SERVICE_UNAVAILABLE_ERROR"
    
    /// Error message
    @required
    message: String
    
    /// Seconds to wait before retrying
    retryAfter: Integer
    
    /// Request correlation ID
    correlationId: String
}