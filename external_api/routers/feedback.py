"""
Feedback API endpoints for learning system integration.

This module implements feedback collection endpoints that enable the
recommendation engine to learn from user decisions and improve over time.
"""

import logging
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Request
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
from models import APIKey, Recommendation, RecommendationFeedback
from schemas.resume import UserDecision
from schemas.responses import FeedbackResponse, ErrorResponse
from services.graceful_degradation import get_degradation_service
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/v1", tags=["feedback"])

class FeedbackRouter(ErrorHandlerMixin):
    """Router class with error handling capabilities"""
    pass

feedback_router = FeedbackRouter()


class FeedbackRequest(BaseModel):
    """Request model for recommendation feedback"""
    recommendation_id: str = Field(..., description="Unique recommendation ID from match response")
    user_decision: UserDecision = Field(..., description="User's decision on the recommendation")
    additional_context: Optional[str] = Field(
        None, 
        max_length=1000, 
        description="Optional context for the decision (e.g., rejection reasons)"
    )
    
    class Config:
        """Pydantic configuration"""
        use_enum_values = True
        schema_extra = {
            "example": {
                "recommendation_id": "rec_abc123def456",
                "user_decision": "applied",
                "additional_context": "Applied for Senior Frontend Developer position"
            }
        }


@router.post(
    "/feedback",
    response_model=FeedbackResponse,
    responses={
        400: {"model": ErrorResponse, "description": "Validation error"},
        401: {"model": ErrorResponse, "description": "Authentication failed"},
        404: {"model": ErrorResponse, "description": "Recommendation not found"},
        429: {"model": ErrorResponse, "description": "Rate limit exceeded"},
        500: {"model": ErrorResponse, "description": "Internal server error"}
    },
    summary="Provide feedback on recommendations",
    description="""
    Submit feedback on recommendation results to improve future matching quality.
    
    This endpoint allows clients to provide feedback when users make decisions
    about job recommendations. The feedback is used by the learning system to
    improve future recommendation accuracy and relevance.
    
    **Feedback Types:**
    - `accepted`: User showed interest in the recommendation
    - `rejected`: User explicitly rejected the recommendation
    - `applied`: User applied to the company/position
    - `interested`: User expressed interest but hasn't applied yet
    - `not_interested`: User indicated no interest
    
    **Learning Impact:**
    The system uses this feedback to:
    - Adjust skill matching weights based on successful applications
    - Learn user preferences from acceptance/rejection patterns
    - Improve company-candidate fit scoring
    - Enhance explanation quality and relevance
    
    **Privacy:**
    All feedback is associated with recommendation IDs rather than personal
    information, ensuring user privacy while enabling system learning.
    """
)
async def submit_recommendation_feedback(
    feedback_request: FeedbackRequest,
    request: Request,
    db: Session = Depends(get_db),
    api_key: APIKey = Depends(get_current_api_key)
) -> FeedbackResponse:
    """
    Submit feedback on a recommendation for learning system improvement.
    
    Args:
        feedback_request: Feedback data including recommendation ID and user decision
        db: Database session
        api_key: Authenticated API key
        
    Returns:
        FeedbackResponse confirming feedback processing
        
    Raises:
        HTTPException: For validation errors, missing recommendations, or server errors
    """
    try:
        # Get correlation ID for error tracking
        correlation_id = getattr(request.state, 'correlation_id', 'unknown')
        
        # Log the feedback request
        logger.info(
            f"Feedback submission from API key {api_key.client_name} "
            f"for recommendation {feedback_request.recommendation_id} "
            f"with decision '{feedback_request.user_decision}' "
            f"(correlation_id: {correlation_id})"
        )
        
        # Check circuit breakers for critical services
        check_circuit_breaker("database", request)
        
        # Find the original recommendation with graceful degradation
        degradation_service = get_degradation_service()
        
        def find_recommendation():
            return db.query(Recommendation).filter(
                Recommendation.recommendation_id == feedback_request.recommendation_id,
                Recommendation.api_key_id == api_key.id  # Ensure API key owns this recommendation
            ).first()
        
        recommendation = degradation_service.with_fallback(
            primary_func=find_recommendation,
            fallback_func=None,  # No fallback for database queries
            service_name="database",
            cache_key=None  # Don't cache database queries
        )
        
        if not recommendation:
            logger.warning(
                f"Recommendation not found: {feedback_request.recommendation_id} "
                f"for API key {api_key.client_name} "
                f"(correlation_id: {correlation_id})"
            )
            feedback_router.raise_not_found_error(
                resource_type="Recommendation",
                resource_id=feedback_request.recommendation_id,
                correlation_id=correlation_id
            )
        
        # Check if feedback already exists for this recommendation
        existing_feedback = db.query(RecommendationFeedback).filter(
            RecommendationFeedback.recommendation_id == feedback_request.recommendation_id
        ).first()
        
        if existing_feedback:
            # Update existing feedback
            existing_feedback.user_decision = feedback_request.user_decision
            existing_feedback.additional_context = feedback_request.additional_context
            logger.info(
                f"Updated existing feedback for recommendation {feedback_request.recommendation_id} "
                f"(correlation_id: {getattr(request.state, 'correlation_id', 'unknown')})"
            )
        else:
            # Create new feedback record
            feedback = RecommendationFeedback(
                recommendation_id=feedback_request.recommendation_id,
                user_decision=feedback_request.user_decision,
                additional_context=feedback_request.additional_context
            )
            db.add(feedback)
            logger.info(
                f"Created new feedback for recommendation {feedback_request.recommendation_id} "
                f"(correlation_id: {getattr(request.state, 'correlation_id', 'unknown')})"
            )
        
        # Commit the feedback with graceful degradation
        def commit_feedback():
            db.commit()
            return True
        
        degradation_service.with_fallback(
            primary_func=commit_feedback,
            fallback_func=None,  # No fallback for database commits
            service_name="database",
            cache_key=None
        )
        
        # Generate learning impact description
        learning_impact = _generate_learning_impact_description(
            feedback_request.user_decision,
            recommendation.explanation_factors
        )
        
        # Record success for circuit breaker
        record_service_success("database")
        
        # Log successful feedback processing
        logger.info(
            f"Feedback processed successfully for recommendation {feedback_request.recommendation_id} "
            f"(correlation_id: {correlation_id})"
        )
        
        return FeedbackResponse(
            success=True,
            message="Feedback received and processed successfully",
            recommendation_id=feedback_request.recommendation_id,
            learning_impact=learning_impact
        )
        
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
        record_service_failure("database")
        # All other exceptions are handled by the global exception handler
        raise


def _generate_learning_impact_description(
    user_decision: str, 
    explanation_factors: dict
) -> str:
    """
    Generate a description of how the feedback will impact future recommendations.
    
    Args:
        user_decision: The user's decision (accepted, rejected, etc.)
        explanation_factors: The original match explanation factors
        
    Returns:
        Human-readable description of learning impact
    """
    try:
        # Extract key factors from the explanation
        skill_alignments = explanation_factors.get('skill_alignments', [])
        strengths = explanation_factors.get('strengths', [])
        
        if user_decision in ['accepted', 'applied', 'interested']:
            # Positive feedback - strengthen matching factors
            if skill_alignments:
                primary_skills = [sa.get('skill_name') for sa in skill_alignments[:2] if sa.get('skill_name')]
                if primary_skills:
                    skills_text = ', '.join(primary_skills)
                    return f"Positive feedback on {skills_text} skill matching will strengthen similar recommendations"
            
            return "Positive feedback will strengthen the matching factors that led to this recommendation"
        
        elif user_decision in ['rejected', 'not_interested']:
            # Negative feedback - weaken matching factors
            if skill_alignments:
                primary_skills = [sa.get('skill_name') for sa in skill_alignments[:2] if sa.get('skill_name')]
                if primary_skills:
                    skills_text = ', '.join(primary_skills)
                    return f"Feedback will help refine {skills_text} skill matching for better future recommendations"
            
            return "Feedback will help refine the matching algorithm to avoid similar mismatches"
        
        else:
            return "Feedback will contribute to overall recommendation quality improvements"
            
    except Exception:
        # Fallback if explanation parsing fails
        return "Feedback will contribute to continuous improvement of recommendation quality"


@router.get(
    "/feedback/stats",
    summary="Get feedback statistics",
    description="""
    Get aggregated feedback statistics for the API key.
    
    This endpoint provides insights into recommendation performance including:
    - Total feedback received
    - Breakdown by decision type
    - Conversion rates
    - Recent feedback trends
    
    **Note:** This endpoint is optional and primarily for analytics purposes.
    """
)
async def get_feedback_statistics(
    request: Request,
    db: Session = Depends(get_db),
    api_key: APIKey = Depends(get_current_api_key)
) -> dict:
    """
    Get feedback statistics for the authenticated API key.
    
    Args:
        db: Database session
        api_key: Authenticated API key
        
    Returns:
        Dictionary with feedback statistics
    """
    try:
        # Get correlation ID for error tracking
        correlation_id = getattr(request.state, 'correlation_id', 'unknown')
        
        # Check circuit breakers for critical services
        check_circuit_breaker("database", request)
        
        # Get statistics with graceful degradation
        degradation_service = get_degradation_service()
        
        def get_statistics():
            # Get all recommendations for this API key
            recommendations = db.query(Recommendation).filter(
                Recommendation.api_key_id == api_key.id
            ).all()
            
            # Get feedback for these recommendations
            recommendation_ids = [r.recommendation_id for r in recommendations]
            feedback_records = db.query(RecommendationFeedback).filter(
                RecommendationFeedback.recommendation_id.in_(recommendation_ids)
            ).all()
            
            return recommendations, feedback_records
        
        def fallback_statistics():
            # Return empty statistics if database is unavailable
            logger.warning(f"Using fallback statistics (correlation_id: {correlation_id})")
            return [], []
        
        recommendations, feedback_records = degradation_service.with_fallback(
            primary_func=get_statistics,
            fallback_func=fallback_statistics,
            service_name="database",
            cache_key=f"feedback_stats_{api_key.id}",
            cache_duration=None  # Don't cache statistics
        )
        
        # Calculate statistics
        total_recommendations = len(recommendations)
        total_feedback = len(feedback_records)
        
        # Breakdown by decision type
        decision_counts = {}
        for feedback in feedback_records:
            decision = feedback.user_decision
            decision_counts[decision] = decision_counts.get(decision, 0) + 1
        
        # Calculate conversion rates
        positive_decisions = decision_counts.get('applied', 0) + decision_counts.get('accepted', 0)
        conversion_rate = (positive_decisions / total_feedback * 100) if total_feedback > 0 else 0
        
        # Record success for circuit breaker
        record_service_success("database")
        
        return {
            "total_recommendations": total_recommendations,
            "total_feedback_received": total_feedback,
            "feedback_rate": (total_feedback / total_recommendations * 100) if total_recommendations > 0 else 0,
            "decision_breakdown": decision_counts,
            "conversion_rate": round(conversion_rate, 2),
            "api_key_client": api_key.client_name,
            "degraded_mode": len(recommendations) == 0 and len(feedback_records) == 0
        }
        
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
        record_service_failure("database")
        # All other exceptions are handled by the global exception handler
        raise