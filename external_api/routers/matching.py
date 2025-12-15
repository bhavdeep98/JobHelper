"""
Matching API endpoints for resume and job requirements matching.

This module implements the core API endpoints for:
- POST /v1/match/resume - Match resume data against companies
- POST /v1/search/jobs - Search companies by job requirements
"""

import logging
from typing import Dict, Any
from fastapi import APIRouter, Depends, HTTPException, Request, BackgroundTasks
from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError

from database import get_db
from middleware.auth import get_current_api_key
from middleware.exception_handlers import (
    ErrorHandlerMixin, 
    check_circuit_breaker, 
    record_service_success, 
    record_service_failure
)
from models import APIKey
from schemas.resume import ResumeData
from schemas.job_requirements import JobRequirements, MatchingPreferences
from schemas.responses import ResumeMatchResponse, JobSearchResponse, ErrorResponse
from services.recommendation_engine import RecommendationEngine
from services.graceful_degradation import get_degradation_service

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/v1", tags=["matching"])

class MatchingRouter(ErrorHandlerMixin):
    """Router class with error handling capabilities"""
    pass

matching_router = MatchingRouter()


@router.post(
    "/match/resume",
    response_model=ResumeMatchResponse,
    responses={
        400: {"model": ErrorResponse, "description": "Validation error"},
        401: {"model": ErrorResponse, "description": "Authentication failed"},
        429: {"model": ErrorResponse, "description": "Rate limit exceeded"},
        500: {"model": ErrorResponse, "description": "Internal server error"}
    },
    summary="Match resume to companies",
    description="""
    Match structured resume data against companies in the database.
    
    This endpoint accepts resume data including skills, experience, education,
    and preferences, then returns a ranked list of matching companies with
    detailed explanations for each match.
    
    **Features:**
    - Skill-based matching using keyword overlap
    - Experience level alignment (junior/mid/senior)
    - Company stage and preference filtering
    - Detailed match explanations with confidence scores
    - Unique recommendation IDs for feedback tracking
    
    **Rate Limits:**
    - Standard tier: 100 requests/minute, 1000 requests/hour
    - Premium tier: 500 requests/minute, 5000 requests/hour
    - Enterprise tier: Custom limits
    """
)
async def match_resume_to_companies(
    resume_data: ResumeData,
    request: Request,
    background_tasks: BackgroundTasks,
    max_results: int = 20,
    min_score_threshold: float = 30.0,
    db: Session = Depends(get_db),
    api_key: APIKey = Depends(get_current_api_key)
) -> ResumeMatchResponse:
    """
    Match resume data against companies and return ranked results.
    
    Args:
        resume_data: Structured resume information
        max_results: Maximum number of results to return (1-100)
        min_score_threshold: Minimum match score threshold (0-100)
        db: Database session
        api_key: Authenticated API key
        
    Returns:
        ResumeMatchResponse with ranked company matches
        
    Raises:
        HTTPException: For validation errors, authentication failures, or server errors
    """
    try:
        # Get correlation ID for error tracking
        correlation_id = getattr(request.state, 'correlation_id', 'unknown')
        
        # Validate query parameters
        if not 1 <= max_results <= 100:
            matching_router.raise_validation_error(
                message="max_results must be between 1 and 100",
                field="max_results",
                value=max_results,
                correlation_id=correlation_id
            )
        
        if not 0.0 <= min_score_threshold <= 100.0:
            matching_router.raise_validation_error(
                message="min_score_threshold must be between 0.0 and 100.0",
                field="min_score_threshold",
                value=min_score_threshold,
                correlation_id=correlation_id
            )
        
        # Check circuit breakers for critical services
        check_circuit_breaker("database", request)
        check_circuit_breaker("recommendation_engine", request)
        
        # Log the request
        logger.info(
            f"Resume matching request from API key {api_key.client_name} "
            f"(correlation_id: {getattr(request.state, 'correlation_id', 'unknown')})"
        )
        
        # Initialize recommendation engine with graceful degradation
        degradation_service = get_degradation_service()
        
        def perform_matching():
            engine = RecommendationEngine(db=db, api_key=api_key)
            return engine.match_resume_to_companies(
                resume_data=resume_data,
                max_results=max_results,
                min_score_threshold=min_score_threshold
            )
        
        def fallback_matching():
            # Provide minimal fallback response when recommendation engine fails
            logger.warning(f"Using fallback matching for resume (correlation_id: {correlation_id})")
            return ResumeMatchResponse(
                matches=[],
                total_matches=0,
                processing_time_ms=0,
                recommendation_model_version="fallback-v1.0",
                degraded_mode=True,
                degradation_reason="Recommendation engine temporarily unavailable"
            )
        
        # Perform matching with graceful degradation
        result = degradation_service.with_fallback(
            primary_func=perform_matching,
            fallback_func=fallback_matching,
            service_name="recommendation_engine",
            cache_key=f"resume_match_{hash(str(resume_data.dict()))}_{max_results}_{min_score_threshold}",
            cache_duration=None  # Don't cache resume matches due to privacy
        )
        
        # Record success for circuit breaker
        record_service_success("recommendation_engine")
        record_service_success("database")
        
        # Log successful response
        logger.info(
            f"Resume matching completed: {len(result.matches)} matches found "
            f"in {result.processing_time_ms}ms "
            f"(correlation_id: {correlation_id})"
        )
        
        return result
        
    except HTTPException:
        # Re-raise HTTP exceptions as-is (these are handled by our exception handlers)
        raise
    except SQLAlchemyError as e:
        # Record database failure for circuit breaker
        record_service_failure("database")
        # SQLAlchemy errors are handled by the global exception handler
        raise
    except Exception as e:
        # Record general failure for circuit breaker
        record_service_failure("recommendation_engine")
        # All other exceptions are handled by the global exception handler
        raise


@router.post(
    "/search/jobs",
    response_model=JobSearchResponse,
    responses={
        400: {"model": ErrorResponse, "description": "Validation error"},
        401: {"model": ErrorResponse, "description": "Authentication failed"},
        429: {"model": ErrorResponse, "description": "Rate limit exceeded"},
        500: {"model": ErrorResponse, "description": "Internal server error"}
    },
    summary="Search companies by job requirements",
    description="""
    Search for companies based on specific job requirements and criteria.
    
    This endpoint accepts structured job requirements including required skills,
    experience level, company preferences, and location criteria, then returns
    matching companies that align with those requirements.
    
    **Features:**
    - Skill requirement matching with importance weighting
    - Experience level and years filtering
    - Company stage, size, and industry filtering
    - Location and remote work preferences
    - Salary range considerations
    - Detailed match scoring and explanations
    
    **Use Cases:**
    - Finding companies hiring for specific roles
    - Discovering opportunities matching skill sets
    - Filtering by company characteristics (stage, size, industry)
    - Location-based job searching
    """
)
async def search_companies_by_job_requirements(
    job_requirements: JobRequirements,
    matching_preferences: MatchingPreferences = None,
    request: Request = None,
    background_tasks: BackgroundTasks = None,
    db: Session = Depends(get_db),
    api_key: APIKey = Depends(get_current_api_key)
) -> JobSearchResponse:
    """
    Search companies based on job requirements and return ranked results.
    
    Args:
        job_requirements: Structured job requirements and criteria
        matching_preferences: Additional matching algorithm preferences
        db: Database session
        api_key: Authenticated API key
        
    Returns:
        JobSearchResponse with ranked company matches
        
    Raises:
        HTTPException: For validation errors, authentication failures, or server errors
    """
    try:
        # Get correlation ID for error tracking
        correlation_id = getattr(request.state, 'correlation_id', 'unknown')
        
        # Log the request
        logger.info(
            f"Job search request from API key {api_key.client_name} "
            f"with {len(job_requirements.required_skills)} required skills "
            f"(correlation_id: {correlation_id})"
        )
        
        # Check circuit breakers for critical services
        check_circuit_breaker("database", request)
        check_circuit_breaker("recommendation_engine", request)
        
        # Initialize recommendation engine with graceful degradation
        degradation_service = get_degradation_service()
        
        def perform_job_search():
            engine = RecommendationEngine(db=db, api_key=api_key)
            return engine.match_job_requirements_to_companies(job_requirements)
        
        def fallback_job_search():
            # Provide minimal fallback response when recommendation engine fails
            logger.warning(f"Using fallback job search (correlation_id: {correlation_id})")
            return ResumeMatchResponse(  # Reusing the same response structure
                matches=[],
                total_matches=0,
                processing_time_ms=0,
                recommendation_model_version="fallback-v1.0",
                degraded_mode=True,
                degradation_reason="Job search service temporarily unavailable"
            )
        
        # Perform job search with graceful degradation
        result = degradation_service.with_fallback(
            primary_func=perform_job_search,
            fallback_func=fallback_job_search,
            service_name="recommendation_engine",
            cache_key=f"job_search_{hash(str(job_requirements.dict()))}",
            cache_duration=None  # Don't cache job searches due to dynamic nature
        )
        
        # Convert to JobSearchResponse format
        job_search_response = JobSearchResponse(
            matches=result.matches,
            total_matches=result.total_matches,
            search_criteria={
                "required_skills": [skill.name for skill in job_requirements.required_skills],
                "experience_level": job_requirements.experience_level,
                "company_stages": job_requirements.company_stages,
                "company_sizes": job_requirements.company_sizes,
                "industries": job_requirements.industries,
                "location_preferences": job_requirements.location_preferences.dict() if job_requirements.location_preferences else None,
                "salary_requirements": job_requirements.salary_requirements.dict() if job_requirements.salary_requirements else None,
                "max_results": job_requirements.max_results,
                "min_match_score": job_requirements.min_match_score
            },
            processing_time_ms=result.processing_time_ms,
            recommendation_model_version=result.recommendation_model_version
        )
        
        # Record success for circuit breaker
        record_service_success("recommendation_engine")
        record_service_success("database")
        
        # Log successful response
        logger.info(
            f"Job search completed: {len(job_search_response.matches)} matches found "
            f"in {job_search_response.processing_time_ms}ms "
            f"(correlation_id: {correlation_id})"
        )
        
        return job_search_response
        
    except HTTPException:
        # Re-raise HTTP exceptions as-is (these are handled by our exception handlers)
        raise
    except SQLAlchemyError as e:
        # Record database failure for circuit breaker
        record_service_failure("database")
        # SQLAlchemy errors are handled by the global exception handler
        raise
    except Exception as e:
        # Record general failure for circuit breaker
        record_service_failure("recommendation_engine")
        # All other exceptions are handled by the global exception handler
        raise