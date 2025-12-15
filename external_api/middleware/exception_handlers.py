"""
FastAPI exception handlers for comprehensive error handling.

This module provides FastAPI exception handlers that integrate with the
centralized error handling system to provide consistent error responses
across the entire API.
"""

import logging
from typing import Union
from fastapi import FastAPI, Request, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import ValidationError
from sqlalchemy.exc import SQLAlchemyError, OperationalError, TimeoutError as SQLTimeoutError
import redis.exceptions
from starlette.exceptions import HTTPException as StarletteHTTPException

from utils.error_handlers import error_handler, ErrorCode

logger = logging.getLogger(__name__)


def setup_exception_handlers(app: FastAPI):
    """
    Set up comprehensive exception handlers for the FastAPI application.
    
    Args:
        app: FastAPI application instance
    """
    
    @app.exception_handler(HTTPException)
    async def http_exception_handler(request: Request, exc: HTTPException) -> JSONResponse:
        """Handle FastAPI HTTPException with structured error responses"""
        correlation_id = error_handler.get_correlation_id(request)
        
        # If the exception detail is already structured (from our error handlers), use it
        if isinstance(exc.detail, dict) and "error" in exc.detail:
            # Add correlation ID if not present
            if "correlation_id" not in exc.detail["error"].get("details", {}):
                exc.detail["error"]["details"]["correlation_id"] = correlation_id
            
            return JSONResponse(
                status_code=exc.status_code,
                content=exc.detail
            )
        
        # Handle simple string details
        error_code_map = {
            400: ErrorCode.VALIDATION_ERROR,
            401: ErrorCode.AUTHENTICATION_ERROR,
            403: ErrorCode.AUTHENTICATION_ERROR,
            404: ErrorCode.RESOURCE_NOT_FOUND,
            429: ErrorCode.RATE_LIMIT_EXCEEDED,
            500: ErrorCode.INTERNAL_ERROR,
            502: ErrorCode.EXTERNAL_SERVICE_UNAVAILABLE,
            503: ErrorCode.EXTERNAL_SERVICE_UNAVAILABLE,
            504: ErrorCode.TIMEOUT_ERROR
        }
        
        error_code = error_code_map.get(exc.status_code, ErrorCode.INTERNAL_ERROR)
        
        return error_handler.create_error_response(
            error_code=error_code,
            message=str(exc.detail),
            status_code=exc.status_code,
            correlation_id=correlation_id
        )
    
    @app.exception_handler(StarletteHTTPException)
    async def starlette_http_exception_handler(
        request: Request, 
        exc: StarletteHTTPException
    ) -> JSONResponse:
        """Handle Starlette HTTPException (e.g., 404 for unknown routes)"""
        correlation_id = error_handler.get_correlation_id(request)
        
        if exc.status_code == 404:
            return error_handler.create_error_response(
                error_code=ErrorCode.RESOURCE_NOT_FOUND,
                message=f"Endpoint not found: {request.method} {request.url.path}",
                status_code=404,
                details={
                    "method": request.method,
                    "path": request.url.path,
                    "available_endpoints": [
                        "GET /",
                        "GET /health",
                        "POST /v1/match/resume",
                        "POST /v1/search/jobs",
                        "POST /v1/feedback",
                        "GET /v1/status/{request_id}"
                    ]
                },
                correlation_id=correlation_id,
                suggestions=[
                    "Check the API documentation for available endpoints",
                    "Verify the HTTP method and path are correct",
                    "Ensure you're using the correct API version (v1)"
                ]
            )
        
        return error_handler.create_error_response(
            error_code=ErrorCode.INTERNAL_ERROR,
            message=str(exc.detail),
            status_code=exc.status_code,
            correlation_id=correlation_id
        )
    
    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        request: Request, 
        exc: RequestValidationError
    ) -> JSONResponse:
        """Handle FastAPI request validation errors"""
        return error_handler.handle_validation_error(exc, request)
    
    @app.exception_handler(ValidationError)
    async def pydantic_validation_exception_handler(
        request: Request, 
        exc: ValidationError
    ) -> JSONResponse:
        """Handle Pydantic validation errors"""
        return error_handler.handle_validation_error(exc, request)
    
    @app.exception_handler(SQLAlchemyError)
    async def sqlalchemy_exception_handler(
        request: Request, 
        exc: SQLAlchemyError
    ) -> JSONResponse:
        """Handle SQLAlchemy database errors"""
        return error_handler.handle_database_error(exc, request)
    
    @app.exception_handler(OperationalError)
    async def operational_error_handler(
        request: Request, 
        exc: OperationalError
    ) -> JSONResponse:
        """Handle database operational errors (connection issues)"""
        return error_handler.handle_database_error(exc, request, "database connection")
    
    @app.exception_handler(SQLTimeoutError)
    async def sql_timeout_error_handler(
        request: Request, 
        exc: SQLTimeoutError
    ) -> JSONResponse:
        """Handle database timeout errors"""
        return error_handler.handle_database_error(exc, request, "database query")
    
    @app.exception_handler(redis.exceptions.RedisError)
    async def redis_exception_handler(
        request: Request, 
        exc: redis.exceptions.RedisError
    ) -> JSONResponse:
        """Handle Redis errors with graceful degradation"""
        return error_handler.handle_redis_error(exc, request)
    
    @app.exception_handler(redis.exceptions.ConnectionError)
    async def redis_connection_error_handler(
        request: Request, 
        exc: redis.exceptions.ConnectionError
    ) -> JSONResponse:
        """Handle Redis connection errors"""
        return error_handler.handle_redis_error(exc, request, "Redis connection")
    
    @app.exception_handler(redis.exceptions.TimeoutError)
    async def redis_timeout_error_handler(
        request: Request, 
        exc: redis.exceptions.TimeoutError
    ) -> JSONResponse:
        """Handle Redis timeout errors"""
        return error_handler.handle_redis_error(exc, request, "Redis operation")
    
    @app.exception_handler(ConnectionError)
    async def connection_error_handler(
        request: Request, 
        exc: ConnectionError
    ) -> JSONResponse:
        """Handle general connection errors"""
        correlation_id = error_handler.get_correlation_id(request)
        
        logger.error(
            f"Connection error: {str(exc)} (correlation_id: {correlation_id})",
            exc_info=True
        )
        
        return error_handler.create_error_response(
            error_code=ErrorCode.EXTERNAL_SERVICE_UNAVAILABLE,
            message="Connection to external service failed",
            status_code=503,
            details={
                "error_type": type(exc).__name__
            },
            correlation_id=correlation_id,
            retry_after=30,
            suggestions=[
                "Try again in a few moments",
                "Check network connectivity",
                "Contact support if the issue persists"
            ]
        )
    
    @app.exception_handler(TimeoutError)
    async def timeout_error_handler(
        request: Request, 
        exc: TimeoutError
    ) -> JSONResponse:
        """Handle general timeout errors"""
        return error_handler.handle_timeout_error(
            operation="request processing",
            timeout_seconds=30.0,  # Default timeout
            request=request
        )
    
    @app.exception_handler(Exception)
    async def generic_exception_handler(
        request: Request, 
        exc: Exception
    ) -> JSONResponse:
        """Handle all other unexpected exceptions"""
        return error_handler.handle_generic_error(exc, request)


class ErrorHandlerMixin:
    """
    Mixin class for routers to provide easy access to error handling methods.
    
    This class provides convenient methods for common error scenarios that
    can be used in router endpoints.
    """
    
    @staticmethod
    def raise_validation_error(
        message: str,
        field: str = None,
        value: any = None,
        correlation_id: str = None
    ):
        """Raise a validation error with structured details"""
        details = {}
        if field:
            details["field"] = field
        if value is not None:
            details["value"] = value
        if correlation_id:
            details["correlation_id"] = correlation_id
        
        raise HTTPException(
            status_code=400,
            detail={
                "error": {
                    "code": ErrorCode.VALIDATION_ERROR,
                    "message": message,
                    "details": details
                }
            }
        )
    
    @staticmethod
    def raise_authentication_error(
        message: str = "Authentication failed",
        error_code: ErrorCode = ErrorCode.AUTHENTICATION_ERROR,
        correlation_id: str = None
    ):
        """Raise an authentication error"""
        details = {}
        if correlation_id:
            details["correlation_id"] = correlation_id
        
        raise HTTPException(
            status_code=401,
            detail={
                "error": {
                    "code": error_code,
                    "message": message,
                    "details": details
                }
            }
        )
    
    @staticmethod
    def raise_rate_limit_error(
        retry_after: int,
        message: str = "Rate limit exceeded",
        correlation_id: str = None
    ):
        """Raise a rate limit error with retry-after header"""
        details = {"retry_after_seconds": retry_after}
        if correlation_id:
            details["correlation_id"] = correlation_id
        
        exc = HTTPException(
            status_code=429,
            detail={
                "error": {
                    "code": ErrorCode.RATE_LIMIT_EXCEEDED,
                    "message": message,
                    "details": details
                }
            }
        )
        # Add retry-after header
        exc.headers = {"Retry-After": str(retry_after)}
        raise exc
    
    @staticmethod
    def raise_not_found_error(
        resource_type: str,
        resource_id: str = None,
        correlation_id: str = None
    ):
        """Raise a resource not found error"""
        message = f"{resource_type} not found"
        if resource_id:
            message += f": {resource_id}"
        
        details = {"resource_type": resource_type}
        if resource_id:
            details["resource_id"] = resource_id
        if correlation_id:
            details["correlation_id"] = correlation_id
        
        raise HTTPException(
            status_code=404,
            detail={
                "error": {
                    "code": ErrorCode.RESOURCE_NOT_FOUND,
                    "message": message,
                    "details": details
                }
            }
        )
    
    @staticmethod
    def raise_service_unavailable_error(
        service_name: str,
        message: str = None,
        retry_after: int = 30,
        correlation_id: str = None
    ):
        """Raise a service unavailable error"""
        if not message:
            message = f"{service_name} is temporarily unavailable"
        
        details = {
            "service": service_name,
            "retry_after_seconds": retry_after
        }
        if correlation_id:
            details["correlation_id"] = correlation_id
        
        exc = HTTPException(
            status_code=503,
            detail={
                "error": {
                    "code": ErrorCode.EXTERNAL_SERVICE_UNAVAILABLE,
                    "message": message,
                    "details": details
                }
            }
        )
        # Add retry-after header
        exc.headers = {"Retry-After": str(retry_after)}
        raise exc


# Convenience functions for common error scenarios
def check_circuit_breaker(service_name: str, request: Request = None) -> bool:
    """
    Check circuit breaker and raise error if open.
    
    Args:
        service_name: Name of the service to check
        request: FastAPI request object for correlation ID
        
    Returns:
        True if circuit breaker allows execution
        
    Raises:
        HTTPException: If circuit breaker is open
    """
    if not error_handler.check_circuit_breaker(service_name):
        correlation_id = error_handler.get_correlation_id(request)
        circuit_breaker = error_handler.circuit_breakers.get(service_name)
        retry_after = circuit_breaker.get_retry_after() if circuit_breaker else 30
        
        raise HTTPException(
            status_code=503,
            detail={
                "error": {
                    "code": ErrorCode.CIRCUIT_BREAKER_OPEN,
                    "message": f"{service_name} is temporarily unavailable due to repeated failures",
                    "details": {
                        "service": service_name,
                        "circuit_breaker_state": "open",
                        "retry_after_seconds": retry_after,
                        "correlation_id": correlation_id
                    }
                }
            },
            headers={"Retry-After": str(retry_after)}
        )
    
    return True


def record_service_success(service_name: str):
    """Record successful operation for circuit breaker"""
    error_handler.record_success(service_name)


def record_service_failure(service_name: str):
    """Record failed operation for circuit breaker"""
    error_handler.record_failure(service_name)


def handle_service_error(
    service_name: str,
    error: Exception,
    request: Request = None,
    can_degrade: bool = True
) -> JSONResponse:
    """
    Handle service error and return appropriate response.
    
    Args:
        service_name: Name of the failing service
        error: The exception that occurred
        request: FastAPI request object
        can_degrade: Whether the service can operate in degraded mode
        
    Returns:
        JSONResponse with error details
    """
    return error_handler.handle_external_service_error(
        service_name=service_name,
        error=error,
        request=request,
        can_degrade=can_degrade
    )