"""
Centralized error handling utilities for the External API.

This module provides comprehensive error handling including:
- Structured error responses with correlation IDs
- Specific handlers for different error types
- Circuit breaker pattern for external services
- Graceful degradation mechanisms
"""

import logging
import time
import uuid
from typing import Dict, Any, Optional, Union
from enum import Enum
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from fastapi import HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import ValidationError
from sqlalchemy.exc import SQLAlchemyError, OperationalError, TimeoutError as SQLTimeoutError
import redis.exceptions

logger = logging.getLogger(__name__)


class ErrorCode(str, Enum):
    """Standard error codes for the API"""
    # Validation errors
    VALIDATION_ERROR = "VALIDATION_ERROR"
    SCHEMA_VALIDATION_ERROR = "SCHEMA_VALIDATION_ERROR"
    PARAMETER_ERROR = "PARAMETER_ERROR"
    
    # Authentication and authorization errors
    AUTHENTICATION_ERROR = "AUTHENTICATION_ERROR"
    INVALID_API_KEY = "INVALID_API_KEY"
    API_KEY_EXPIRED = "API_KEY_EXPIRED"
    API_KEY_DISABLED = "API_KEY_DISABLED"
    
    # Rate limiting errors
    RATE_LIMIT_EXCEEDED = "RATE_LIMIT_EXCEEDED"
    QUOTA_EXCEEDED = "QUOTA_EXCEEDED"
    
    # Resource errors
    RESOURCE_NOT_FOUND = "RESOURCE_NOT_FOUND"
    RECOMMENDATION_NOT_FOUND = "RECOMMENDATION_NOT_FOUND"
    
    # External service errors
    DATABASE_ERROR = "DATABASE_ERROR"
    DATABASE_CONNECTION_ERROR = "DATABASE_CONNECTION_ERROR"
    DATABASE_TIMEOUT = "DATABASE_TIMEOUT"
    REDIS_ERROR = "REDIS_ERROR"
    SCRAPING_SERVICE_ERROR = "SCRAPING_SERVICE_ERROR"
    EXTERNAL_SERVICE_UNAVAILABLE = "EXTERNAL_SERVICE_UNAVAILABLE"
    
    # Circuit breaker errors
    CIRCUIT_BREAKER_OPEN = "CIRCUIT_BREAKER_OPEN"
    SERVICE_DEGRADED = "SERVICE_DEGRADED"
    
    # Internal errors
    INTERNAL_ERROR = "INTERNAL_ERROR"
    MIDDLEWARE_ERROR = "MIDDLEWARE_ERROR"
    PROCESSING_ERROR = "PROCESSING_ERROR"
    TIMEOUT_ERROR = "TIMEOUT_ERROR"


@dataclass
class ErrorDetail:
    """Structured error detail information"""
    code: ErrorCode
    message: str
    details: Dict[str, Any] = field(default_factory=dict)
    correlation_id: Optional[str] = None
    timestamp: Optional[str] = None
    retry_after: Optional[int] = None
    suggestions: Optional[list] = None
    
    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.utcnow().isoformat() + "Z"


class CircuitBreakerState(str, Enum):
    """Circuit breaker states"""
    CLOSED = "closed"
    OPEN = "open"
    HALF_OPEN = "half_open"


@dataclass
class CircuitBreaker:
    """Circuit breaker for external service failures"""
    service_name: str
    failure_threshold: int = 5
    recovery_timeout: int = 30  # seconds
    half_open_max_calls: int = 3
    
    # State tracking
    failure_count: int = 0
    last_failure_time: Optional[datetime] = None
    state: CircuitBreakerState = CircuitBreakerState.CLOSED
    half_open_calls: int = 0
    
    def record_success(self):
        """Record a successful operation"""
        self.failure_count = 0
        self.half_open_calls = 0
        if self.state != CircuitBreakerState.CLOSED:
            logger.info(f"Circuit breaker for {self.service_name} closed after successful operation")
            self.state = CircuitBreakerState.CLOSED
    
    def record_failure(self):
        """Record a failed operation"""
        self.failure_count += 1
        self.last_failure_time = datetime.utcnow()
        
        if self.state == CircuitBreakerState.CLOSED and self.failure_count >= self.failure_threshold:
            self.state = CircuitBreakerState.OPEN
            logger.warning(
                f"Circuit breaker for {self.service_name} opened after {self.failure_count} failures"
            )
        elif self.state == CircuitBreakerState.HALF_OPEN:
            self.state = CircuitBreakerState.OPEN
            self.half_open_calls = 0
            logger.warning(f"Circuit breaker for {self.service_name} reopened due to failure")
    
    def can_execute(self) -> bool:
        """Check if operation can be executed"""
        if self.state == CircuitBreakerState.CLOSED:
            return True
        
        if self.state == CircuitBreakerState.OPEN:
            if (self.last_failure_time and 
                datetime.utcnow() - self.last_failure_time > timedelta(seconds=self.recovery_timeout)):
                self.state = CircuitBreakerState.HALF_OPEN
                self.half_open_calls = 0
                logger.info(f"Circuit breaker for {self.service_name} moved to half-open state")
                return True
            return False
        
        if self.state == CircuitBreakerState.HALF_OPEN:
            if self.half_open_calls < self.half_open_max_calls:
                self.half_open_calls += 1
                return True
            return False
        
        return False
    
    def get_retry_after(self) -> Optional[int]:
        """Get retry-after time in seconds"""
        if self.state == CircuitBreakerState.OPEN and self.last_failure_time:
            elapsed = (datetime.utcnow() - self.last_failure_time).total_seconds()
            remaining = max(0, self.recovery_timeout - elapsed)
            return int(remaining) if remaining > 0 else None
        return None


class ErrorHandler:
    """Centralized error handler for the External API"""
    
    def __init__(self):
        self.circuit_breakers: Dict[str, CircuitBreaker] = {
            "database": CircuitBreaker("database", failure_threshold=3, recovery_timeout=30),
            "redis": CircuitBreaker("redis", failure_threshold=5, recovery_timeout=15),
            "scraping_service": CircuitBreaker("scraping_service", failure_threshold=3, recovery_timeout=60),
        }
    
    def get_correlation_id(self, request: Optional[Request] = None) -> str:
        """Get or generate correlation ID for request tracing"""
        if request and hasattr(request.state, 'correlation_id'):
            return request.state.correlation_id
        return str(uuid.uuid4())
    
    def create_error_response(
        self,
        error_code: ErrorCode,
        message: str,
        status_code: int = 500,
        details: Optional[Dict[str, Any]] = None,
        correlation_id: Optional[str] = None,
        retry_after: Optional[int] = None,
        suggestions: Optional[list] = None
    ) -> JSONResponse:
        """Create a structured error response"""
        error_detail = ErrorDetail(
            code=error_code,
            message=message,
            details=details or {},
            correlation_id=correlation_id,
            retry_after=retry_after,
            suggestions=suggestions
        )
        
        response_data = {
            "error": {
                "code": error_detail.code,
                "message": error_detail.message,
                "details": error_detail.details,
                "timestamp": error_detail.timestamp
            }
        }
        
        # Add correlation ID if available
        if error_detail.correlation_id:
            response_data["error"]["details"]["correlation_id"] = error_detail.correlation_id
        
        # Add suggestions if available
        if error_detail.suggestions:
            response_data["error"]["suggestions"] = error_detail.suggestions
        
        # Create response with appropriate headers
        headers = {}
        if retry_after:
            headers["Retry-After"] = str(retry_after)
        
        return JSONResponse(
            status_code=status_code,
            content=response_data,
            headers=headers
        )
    
    def handle_validation_error(
        self,
        error: ValidationError,
        request: Optional[Request] = None
    ) -> JSONResponse:
        """Handle Pydantic validation errors"""
        correlation_id = self.get_correlation_id(request)
        
        # Extract field-specific errors
        field_errors = []
        for err in error.errors():
            field_path = " -> ".join(str(loc) for loc in err["loc"])
            field_errors.append({
                "field": field_path,
                "message": err["msg"],
                "type": err["type"],
                "input": err.get("input")
            })
        
        logger.warning(
            f"Validation error: {len(field_errors)} field errors "
            f"(correlation_id: {correlation_id})"
        )
        
        return self.create_error_response(
            error_code=ErrorCode.SCHEMA_VALIDATION_ERROR,
            message="Request data validation failed",
            status_code=400,
            details={
                "field_errors": field_errors,
                "error_count": len(field_errors)
            },
            correlation_id=correlation_id,
            suggestions=[
                "Check the API documentation for correct field formats",
                "Ensure all required fields are provided",
                "Verify data types match the expected schema"
            ]
        )
    
    def handle_authentication_error(
        self,
        message: str = "Authentication failed",
        error_code: ErrorCode = ErrorCode.AUTHENTICATION_ERROR,
        request: Optional[Request] = None,
        details: Optional[Dict[str, Any]] = None
    ) -> JSONResponse:
        """Handle authentication errors"""
        correlation_id = self.get_correlation_id(request)
        
        logger.warning(f"Authentication error: {message} (correlation_id: {correlation_id})")
        
        return self.create_error_response(
            error_code=error_code,
            message=message,
            status_code=401,
            details=details or {},
            correlation_id=correlation_id,
            suggestions=[
                "Verify your API key is correct and active",
                "Check that the API key is included in the Authorization header",
                "Contact support if you believe this is an error"
            ]
        )
    
    def handle_rate_limit_error(
        self,
        retry_after: int,
        message: str = "Rate limit exceeded",
        request: Optional[Request] = None,
        details: Optional[Dict[str, Any]] = None
    ) -> JSONResponse:
        """Handle rate limiting errors"""
        correlation_id = self.get_correlation_id(request)
        
        logger.warning(
            f"Rate limit exceeded, retry after {retry_after}s "
            f"(correlation_id: {correlation_id})"
        )
        
        return self.create_error_response(
            error_code=ErrorCode.RATE_LIMIT_EXCEEDED,
            message=message,
            status_code=429,
            details=details or {},
            correlation_id=correlation_id,
            retry_after=retry_after,
            suggestions=[
                f"Wait {retry_after} seconds before retrying",
                "Consider upgrading to a higher tier for increased limits",
                "Implement exponential backoff in your client"
            ]
        )
    
    def handle_database_error(
        self,
        error: Exception,
        request: Optional[Request] = None,
        operation: str = "database operation"
    ) -> JSONResponse:
        """Handle database-related errors with circuit breaker"""
        correlation_id = self.get_correlation_id(request)
        circuit_breaker = self.circuit_breakers["database"]
        
        # Record failure in circuit breaker
        circuit_breaker.record_failure()
        
        # Determine specific error type
        if isinstance(error, OperationalError):
            error_code = ErrorCode.DATABASE_CONNECTION_ERROR
            message = "Database connection failed"
        elif isinstance(error, SQLTimeoutError):
            error_code = ErrorCode.DATABASE_TIMEOUT
            message = "Database operation timed out"
        else:
            error_code = ErrorCode.DATABASE_ERROR
            message = f"Database error during {operation}"
        
        logger.error(
            f"Database error: {str(error)} during {operation} "
            f"(correlation_id: {correlation_id})",
            exc_info=True
        )
        
        retry_after = circuit_breaker.get_retry_after()
        
        return self.create_error_response(
            error_code=error_code,
            message=message,
            status_code=503,
            details={
                "operation": operation,
                "circuit_breaker_state": circuit_breaker.state,
                "failure_count": circuit_breaker.failure_count
            },
            correlation_id=correlation_id,
            retry_after=retry_after,
            suggestions=[
                "Try again in a few moments",
                "Contact support if the issue persists",
                "Check system status page for known issues"
            ]
        )
    
    def handle_redis_error(
        self,
        error: Exception,
        request: Optional[Request] = None,
        operation: str = "cache operation"
    ) -> JSONResponse:
        """Handle Redis-related errors with graceful degradation"""
        correlation_id = self.get_correlation_id(request)
        circuit_breaker = self.circuit_breakers["redis"]
        
        # Record failure in circuit breaker
        circuit_breaker.record_failure()
        
        logger.warning(
            f"Redis error: {str(error)} during {operation}, degrading gracefully "
            f"(correlation_id: {correlation_id})"
        )
        
        # For Redis errors, we typically want to degrade gracefully rather than fail
        # This is handled by the calling code, but we log the issue
        return self.create_error_response(
            error_code=ErrorCode.REDIS_ERROR,
            message="Cache service temporarily unavailable, operating with reduced performance",
            status_code=503,
            details={
                "operation": operation,
                "degraded_mode": True,
                "circuit_breaker_state": circuit_breaker.state
            },
            correlation_id=correlation_id,
            suggestions=[
                "Service is operating in degraded mode",
                "Performance may be reduced but functionality is maintained",
                "Try again later for optimal performance"
            ]
        )
    
    def handle_external_service_error(
        self,
        service_name: str,
        error: Exception,
        request: Optional[Request] = None,
        can_degrade: bool = True
    ) -> JSONResponse:
        """Handle external service errors with circuit breaker"""
        correlation_id = self.get_correlation_id(request)
        
        # Get or create circuit breaker for this service
        if service_name not in self.circuit_breakers:
            self.circuit_breakers[service_name] = CircuitBreaker(service_name)
        
        circuit_breaker = self.circuit_breakers[service_name]
        circuit_breaker.record_failure()
        
        logger.error(
            f"External service error: {service_name} - {str(error)} "
            f"(correlation_id: {correlation_id})",
            exc_info=True
        )
        
        if can_degrade:
            error_code = ErrorCode.SERVICE_DEGRADED
            message = f"{service_name} temporarily unavailable, operating with cached data"
            status_code = 503
        else:
            error_code = ErrorCode.EXTERNAL_SERVICE_UNAVAILABLE
            message = f"{service_name} is currently unavailable"
            status_code = 503
        
        retry_after = circuit_breaker.get_retry_after()
        
        return self.create_error_response(
            error_code=error_code,
            message=message,
            status_code=status_code,
            details={
                "service": service_name,
                "circuit_breaker_state": circuit_breaker.state,
                "can_degrade": can_degrade,
                "failure_count": circuit_breaker.failure_count
            },
            correlation_id=correlation_id,
            retry_after=retry_after,
            suggestions=[
                f"Try again in {retry_after}s" if retry_after else "Try again later",
                "Service may be operating in degraded mode" if can_degrade else None,
                "Contact support if the issue persists"
            ]
        )
    
    def handle_circuit_breaker_open(
        self,
        service_name: str,
        request: Optional[Request] = None
    ) -> JSONResponse:
        """Handle requests when circuit breaker is open"""
        correlation_id = self.get_correlation_id(request)
        circuit_breaker = self.circuit_breakers.get(service_name)
        
        retry_after = circuit_breaker.get_retry_after() if circuit_breaker else 30
        
        logger.warning(
            f"Circuit breaker open for {service_name}, rejecting request "
            f"(correlation_id: {correlation_id})"
        )
        
        return self.create_error_response(
            error_code=ErrorCode.CIRCUIT_BREAKER_OPEN,
            message=f"{service_name} is temporarily unavailable due to repeated failures",
            status_code=503,
            details={
                "service": service_name,
                "circuit_breaker_state": "open",
                "retry_after_seconds": retry_after
            },
            correlation_id=correlation_id,
            retry_after=retry_after,
            suggestions=[
                f"Wait {retry_after} seconds before retrying",
                "Service is recovering from failures",
                "Check system status for updates"
            ]
        )
    
    def handle_timeout_error(
        self,
        operation: str,
        timeout_seconds: float,
        request: Optional[Request] = None
    ) -> JSONResponse:
        """Handle operation timeout errors"""
        correlation_id = self.get_correlation_id(request)
        
        logger.warning(
            f"Operation timeout: {operation} exceeded {timeout_seconds}s "
            f"(correlation_id: {correlation_id})"
        )
        
        return self.create_error_response(
            error_code=ErrorCode.TIMEOUT_ERROR,
            message=f"Operation timed out after {timeout_seconds} seconds",
            status_code=504,
            details={
                "operation": operation,
                "timeout_seconds": timeout_seconds
            },
            correlation_id=correlation_id,
            suggestions=[
                "Try again with a simpler request",
                "Consider breaking large requests into smaller parts",
                "Contact support if timeouts persist"
            ]
        )
    
    def handle_generic_error(
        self,
        error: Exception,
        request: Optional[Request] = None,
        operation: str = "request processing"
    ) -> JSONResponse:
        """Handle unexpected/generic errors"""
        correlation_id = self.get_correlation_id(request)
        
        logger.error(
            f"Unexpected error during {operation}: {str(error)} "
            f"(correlation_id: {correlation_id})",
            exc_info=True
        )
        
        return self.create_error_response(
            error_code=ErrorCode.INTERNAL_ERROR,
            message="An internal error occurred while processing the request",
            status_code=500,
            details={
                "operation": operation,
                "error_type": type(error).__name__
            },
            correlation_id=correlation_id,
            suggestions=[
                "Try again in a few moments",
                "Contact support if the issue persists",
                "Include the correlation ID when reporting issues"
            ]
        )
    
    def check_circuit_breaker(self, service_name: str) -> bool:
        """Check if a service's circuit breaker allows execution"""
        if service_name in self.circuit_breakers:
            return self.circuit_breakers[service_name].can_execute()
        return True
    
    def record_success(self, service_name: str):
        """Record successful operation for circuit breaker"""
        if service_name in self.circuit_breakers:
            self.circuit_breakers[service_name].record_success()
    
    def record_failure(self, service_name: str):
        """Record failed operation for circuit breaker"""
        if service_name in self.circuit_breakers:
            self.circuit_breakers[service_name].record_failure()


# Global error handler instance
error_handler = ErrorHandler()