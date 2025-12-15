"""
Async operations API endpoints for status tracking.

This module implements endpoints for tracking the status of long-running
asynchronous operations like background job processing and data enrichment.
"""

import logging
from typing import Optional, Dict, Any
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field

from database import get_db
from middleware.auth import get_current_api_key
from models import APIKey
from schemas.responses import AsyncStatusResponse, ErrorResponse

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/v1", tags=["async-operations"])


# In-memory storage for async operation status (in production, use Redis or database)
_async_operations: Dict[str, Dict[str, Any]] = {}


class AsyncOperationStatus(BaseModel):
    """Model for async operation status tracking"""
    request_id: str
    status: str  # pending, processing, completed, failed
    progress: Optional[float] = None
    estimated_completion: Optional[datetime] = None
    result: Optional[Dict[str, Any]] = None
    error_message: Optional[str] = None
    created_at: datetime
    updated_at: datetime


@router.get(
    "/status/{request_id}",
    response_model=AsyncStatusResponse,
    responses={
        400: {"model": ErrorResponse, "description": "Invalid request ID"},
        401: {"model": ErrorResponse, "description": "Authentication failed"},
        404: {"model": ErrorResponse, "description": "Request not found"},
        429: {"model": ErrorResponse, "description": "Rate limit exceeded"},
        500: {"model": ErrorResponse, "description": "Internal server error"}
    },
    summary="Get async operation status",
    description="""
    Get the current status of an asynchronous operation.
    
    This endpoint allows clients to check the progress and results of
    long-running operations that were initiated with a 202 Accepted response.
    
    **Status Values:**
    - `pending`: Operation is queued but not yet started
    - `processing`: Operation is currently being processed
    - `completed`: Operation completed successfully, result available
    - `failed`: Operation failed, error message available
    
    **Usage Pattern:**
    1. Submit a request that returns 202 Accepted with a request_id
    2. Poll this endpoint periodically to check status
    3. When status is 'completed', retrieve the result
    4. If status is 'failed', check the error_message
    
    **Polling Recommendations:**
    - Start with 1-second intervals for the first 10 seconds
    - Increase to 5-second intervals for operations under 1 minute
    - Use 30-second intervals for longer operations
    - Stop polling after reasonable timeout (e.g., 10 minutes)
    """
)
async def get_async_operation_status(
    request_id: str,
    request: Request,
    db: Session = Depends(get_db),
    api_key: APIKey = Depends(get_current_api_key)
) -> AsyncStatusResponse:
    """
    Get the status of an asynchronous operation.
    
    Args:
        request_id: Unique identifier for the async operation
        db: Database session
        api_key: Authenticated API key
        
    Returns:
        AsyncStatusResponse with current operation status
        
    Raises:
        HTTPException: For invalid request IDs, missing operations, or server errors
    """
    try:
        # Validate request ID format
        if not request_id or len(request_id) < 10:
            raise HTTPException(
                status_code=400,
                detail={
                    "error": {
                        "code": "INVALID_REQUEST_ID",
                        "message": "Invalid request ID format",
                        "details": {
                            "request_id": request_id,
                            "expected_format": "Alphanumeric string of at least 10 characters",
                            "correlation_id": getattr(request.state, 'correlation_id', 'unknown')
                        }
                    }
                }
            )
        
        # Log the status check request
        logger.info(
            f"Status check for request {request_id} from API key {api_key.client_name} "
            f"(correlation_id: {getattr(request.state, 'correlation_id', 'unknown')})"
        )
        
        # Check if operation exists in our tracking system
        operation = _async_operations.get(request_id)
        
        if not operation:
            # Check if this is a valid request ID format but operation not found
            logger.warning(
                f"Async operation not found: {request_id} "
                f"for API key {api_key.client_name} "
                f"(correlation_id: {getattr(request.state, 'correlation_id', 'unknown')})"
            )
            raise HTTPException(
                status_code=404,
                detail={
                    "error": {
                        "code": "OPERATION_NOT_FOUND",
                        "message": f"Async operation '{request_id}' not found",
                        "details": {
                            "request_id": request_id,
                            "correlation_id": getattr(request.state, 'correlation_id', 'unknown'),
                            "suggestions": [
                                "Verify the request ID is correct",
                                "Check if the operation has expired (operations are kept for 24 hours)",
                                "Ensure the request ID was generated for your API key"
                            ]
                        }
                    }
                }
            )
        
        # Verify the operation belongs to this API key
        if operation.get('api_key_id') != api_key.id:
            logger.warning(
                f"Unauthorized access to async operation {request_id} "
                f"by API key {api_key.client_name} "
                f"(correlation_id: {getattr(request.state, 'correlation_id', 'unknown')})"
            )
            raise HTTPException(
                status_code=404,
                detail={
                    "error": {
                        "code": "OPERATION_NOT_FOUND",
                        "message": f"Async operation '{request_id}' not found",
                        "details": {
                            "request_id": request_id,
                            "correlation_id": getattr(request.state, 'correlation_id', 'unknown')
                        }
                    }
                }
            )
        
        # Return the current status
        response = AsyncStatusResponse(
            request_id=request_id,
            status=operation['status'],
            progress=operation.get('progress'),
            estimated_completion=operation.get('estimated_completion'),
            result=operation.get('result'),
            error_message=operation.get('error_message')
        )
        
        # Log successful status retrieval
        logger.info(
            f"Status retrieved for request {request_id}: {operation['status']} "
            f"(correlation_id: {getattr(request.state, 'correlation_id', 'unknown')})"
        )
        
        return response
        
    except HTTPException:
        # Re-raise HTTP exceptions as-is
        raise
    except Exception as e:
        # Log unexpected errors
        logger.error(
            f"Unexpected error getting async operation status: {str(e)} "
            f"(correlation_id: {getattr(request.state, 'correlation_id', 'unknown')})",
            exc_info=True
        )
        
        # Return generic error response
        raise HTTPException(
            status_code=500,
            detail={
                "error": {
                    "code": "INTERNAL_ERROR",
                    "message": "An internal error occurred while retrieving operation status",
                    "details": {
                        "correlation_id": getattr(request.state, 'correlation_id', 'unknown'),
                        "suggestion": "Please try again later or contact support if the issue persists"
                    }
                }
            }
        )


def create_async_operation(
    api_key_id: int,
    operation_type: str,
    estimated_duration_seconds: Optional[int] = None
) -> str:
    """
    Create a new async operation and return its request ID.
    
    This is a utility function used by other endpoints when they need to
    start an async operation.
    
    Args:
        api_key_id: ID of the API key initiating the operation
        operation_type: Type of operation (e.g., 'resume_match', 'job_search')
        estimated_duration_seconds: Estimated completion time in seconds
        
    Returns:
        Unique request ID for tracking the operation
    """
    import uuid
    
    request_id = f"req_{uuid.uuid4().hex[:12]}"
    now = datetime.utcnow()
    
    estimated_completion = None
    if estimated_duration_seconds:
        estimated_completion = now + timedelta(seconds=estimated_duration_seconds)
    
    operation = {
        'request_id': request_id,
        'api_key_id': api_key_id,
        'operation_type': operation_type,
        'status': 'pending',
        'progress': 0.0,
        'estimated_completion': estimated_completion,
        'result': None,
        'error_message': None,
        'created_at': now,
        'updated_at': now
    }
    
    _async_operations[request_id] = operation
    
    logger.info(f"Created async operation {request_id} of type {operation_type}")
    
    return request_id


def update_async_operation(
    request_id: str,
    status: Optional[str] = None,
    progress: Optional[float] = None,
    result: Optional[Dict[str, Any]] = None,
    error_message: Optional[str] = None
) -> bool:
    """
    Update the status of an async operation.
    
    Args:
        request_id: Request ID of the operation to update
        status: New status ('pending', 'processing', 'completed', 'failed')
        progress: Progress percentage (0.0 to 1.0)
        result: Result data if completed
        error_message: Error message if failed
        
    Returns:
        True if operation was updated, False if not found
    """
    operation = _async_operations.get(request_id)
    if not operation:
        return False
    
    if status is not None:
        operation['status'] = status
    if progress is not None:
        operation['progress'] = max(0.0, min(1.0, progress))
    if result is not None:
        operation['result'] = result
    if error_message is not None:
        operation['error_message'] = error_message
    
    operation['updated_at'] = datetime.utcnow()
    
    logger.info(f"Updated async operation {request_id}: status={status}, progress={progress}")
    
    return True


def cleanup_expired_operations():
    """
    Clean up expired async operations (older than 24 hours).
    
    This should be called periodically by a background task.
    """
    cutoff_time = datetime.utcnow() - timedelta(hours=24)
    expired_ids = []
    
    for request_id, operation in _async_operations.items():
        if operation['created_at'] < cutoff_time:
            expired_ids.append(request_id)
    
    for request_id in expired_ids:
        del _async_operations[request_id]
    
    if expired_ids:
        logger.info(f"Cleaned up {len(expired_ids)} expired async operations")


@router.delete(
    "/status/{request_id}",
    summary="Cancel async operation",
    description="""
    Cancel a pending or processing async operation.
    
    This endpoint allows clients to cancel operations that are no longer needed.
    Only operations in 'pending' or 'processing' status can be cancelled.
    
    **Note:** This is a best-effort cancellation. Operations that are already
    in progress may not be immediately cancelled but will be marked for
    cancellation.
    """
)
async def cancel_async_operation(
    request_id: str,
    request: Request,
    db: Session = Depends(get_db),
    api_key: APIKey = Depends(get_current_api_key)
) -> dict:
    """
    Cancel an async operation.
    
    Args:
        request_id: Unique identifier for the async operation
        db: Database session
        api_key: Authenticated API key
        
    Returns:
        Confirmation of cancellation
        
    Raises:
        HTTPException: For invalid request IDs, unauthorized access, or server errors
    """
    try:
        operation = _async_operations.get(request_id)
        
        if not operation:
            raise HTTPException(
                status_code=404,
                detail={
                    "error": {
                        "code": "OPERATION_NOT_FOUND",
                        "message": f"Async operation '{request_id}' not found",
                        "details": {
                            "request_id": request_id,
                            "correlation_id": getattr(request.state, 'correlation_id', 'unknown')
                        }
                    }
                }
            )
        
        # Verify ownership
        if operation.get('api_key_id') != api_key.id:
            raise HTTPException(status_code=404, detail="Operation not found")
        
        # Check if operation can be cancelled
        if operation['status'] in ['completed', 'failed']:
            raise HTTPException(
                status_code=400,
                detail={
                    "error": {
                        "code": "CANNOT_CANCEL",
                        "message": f"Cannot cancel operation in '{operation['status']}' status",
                        "details": {
                            "request_id": request_id,
                            "current_status": operation['status'],
                            "correlation_id": getattr(request.state, 'correlation_id', 'unknown')
                        }
                    }
                }
            )
        
        # Mark as cancelled
        operation['status'] = 'cancelled'
        operation['updated_at'] = datetime.utcnow()
        
        logger.info(
            f"Cancelled async operation {request_id} "
            f"for API key {api_key.client_name} "
            f"(correlation_id: {getattr(request.state, 'correlation_id', 'unknown')})"
        )
        
        return {
            "success": True,
            "message": f"Operation {request_id} has been cancelled",
            "request_id": request_id
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            f"Error cancelling async operation: {str(e)} "
            f"(correlation_id: {getattr(request.state, 'correlation_id', 'unknown')})",
            exc_info=True
        )
        
        raise HTTPException(
            status_code=500,
            detail={
                "error": {
                    "code": "INTERNAL_ERROR",
                    "message": "An internal error occurred while cancelling the operation",
                    "details": {
                        "correlation_id": getattr(request.state, 'correlation_id', 'unknown')
                    }
                }
            }
        )