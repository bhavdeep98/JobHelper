"""
Integration endpoints for testing JobHelper system integration.

These endpoints provide utilities for validating and testing the integration
between the external API and the existing JobHelper system.
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import Dict, Any, List
import logging

from database import get_db
from services.jobhelper_integration import JobHelperIntegrationService
from middleware.auth import get_current_api_key
from models import APIKey

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/v1/integration", tags=["integration"])


@router.get("/health")
async def integration_health_check(
    db: Session = Depends(get_db),
    api_key: APIKey = Depends(get_current_api_key)
) -> Dict[str, Any]:
    """
    Check the health of JobHelper system integration.
    
    This endpoint validates that the external API can properly
    connect to and interact with the existing JobHelper system.
    """
    try:
        integration_service = JobHelperIntegrationService(db)
        
        # Validate data consistency
        consistency_results = integration_service.validate_data_consistency()
        
        # Check database transaction consistency
        db_consistency = integration_service.ensure_database_transaction_consistency()
        
        # Get basic statistics
        health_info = {
            "status": "healthy" if db_consistency else "error",
            "database_consistency": db_consistency,
            "data_validation": consistency_results,
            "integration_service": "operational",
            "timestamp": "2024-12-12T00:00:00Z"
        }
        
        if not db_consistency or consistency_results["status"] == "error":
            health_info["status"] = "error"
        elif consistency_results["status"] == "warning":
            health_info["status"] = "warning"
        
        return health_info
        
    except Exception as e:
        logger.error(f"Integration health check failed: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Integration health check failed: {str(e)}"
        )


@router.get("/companies/{company_id}/enrichment")
async def get_company_enrichment_status(
    company_id: int,
    db: Session = Depends(get_db),
    api_key: APIKey = Depends(get_current_api_key)
) -> Dict[str, Any]:
    """
    Get enrichment status for a specific company.
    
    This endpoint shows what data is available for a company
    and whether it has been enriched by background processes.
    """
    try:
        integration_service = JobHelperIntegrationService(db)
        
        enrichment_status = integration_service.get_company_enrichment_status(company_id)
        
        if "error" in enrichment_status:
            raise HTTPException(status_code=404, detail=enrichment_status["error"])
        
        return enrichment_status
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting enrichment status for company {company_id}: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get enrichment status: {str(e)}"
        )


@router.post("/companies/enrich")
async def trigger_company_enrichment(
    company_ids: List[int],
    db: Session = Depends(get_db),
    api_key: APIKey = Depends(get_current_api_key)
) -> Dict[str, Any]:
    """
    Trigger background enrichment for specified companies.
    
    This endpoint queues companies for background enrichment
    to ensure their data is up-to-date for matching.
    """
    try:
        if len(company_ids) > 50:
            raise HTTPException(
                status_code=400,
                detail="Cannot enrich more than 50 companies at once"
            )
        
        integration_service = JobHelperIntegrationService(db)
        
        result = integration_service.trigger_background_enrichment(company_ids)
        
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error triggering enrichment for companies {company_ids}: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to trigger enrichment: {str(e)}"
        )


@router.get("/validation/data-consistency")
async def validate_data_consistency(
    db: Session = Depends(get_db),
    api_key: APIKey = Depends(get_current_api_key)
) -> Dict[str, Any]:
    """
    Validate data consistency between external API and main application.
    
    This endpoint performs comprehensive checks to ensure both systems
    are working with consistent data.
    """
    try:
        integration_service = JobHelperIntegrationService(db)
        
        validation_results = integration_service.validate_data_consistency()
        
        return {
            "validation_timestamp": "2024-12-12T00:00:00Z",
            "results": validation_results,
            "recommendations": _generate_consistency_recommendations(validation_results)
        }
        
    except Exception as e:
        logger.error(f"Data consistency validation failed: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Validation failed: {str(e)}"
        )


def _generate_consistency_recommendations(validation_results: Dict[str, Any]) -> List[str]:
    """Generate recommendations based on validation results."""
    recommendations = []
    
    if validation_results["status"] == "error":
        recommendations.append("Critical issues detected - investigate database connectivity")
    
    if validation_results["warnings"]:
        for warning in validation_results["warnings"]:
            if "descriptions" in warning:
                recommendations.append("Consider running company description enrichment")
            elif "funding" in warning:
                recommendations.append("Update company funding data")
    
    checks = validation_results.get("checks", {})
    
    if checks.get("company_count", 0) == 0:
        recommendations.append("No companies found - verify database setup")
    
    if checks.get("companies_with_descriptions", 0) < checks.get("company_count", 1) * 0.7:
        recommendations.append("Many companies lack descriptions - run scraping processes")
    
    if not recommendations:
        recommendations.append("System integration is healthy - no action needed")
    
    return recommendations