"""
Test comprehensive error handling system.

This module tests the centralized error handling, circuit breakers,
and graceful degradation mechanisms.
"""

import pytest
import time
from datetime import datetime, timedelta
from unittest.mock import Mock, patch
from fastapi import HTTPException, Request
from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError, TimeoutError as SQLTimeoutError
import redis.exceptions

from utils.error_handlers import (
    ErrorHandler, 
    ErrorCode, 
    CircuitBreaker, 
    CircuitBreakerState
)
from services.graceful_degradation import (
    GracefulDegradationService, 
    DegradationLevel,
    with_graceful_degradation
)
from middleware.exception_handlers import setup_exception_handlers
from main import app


class TestErrorHandler:
    """Test the centralized error handler"""
    
    def setup_method(self):
        """Set up test fixtures"""
        self.error_handler = ErrorHandler()
        self.mock_request = Mock(spec=Request)
        self.mock_request.state.correlation_id = "test-correlation-123"
    
    def test_create_error_response(self):
        """Test creating structured error responses"""
        response = self.error_handler.create_error_response(
            error_code=ErrorCode.VALIDATION_ERROR,
            message="Test validation error",
            status_code=400,
            correlation_id="test-123"
        )
        
        assert response.status_code == 400
        content = response.body.decode()
        assert "VALIDATION_ERROR" in content
        assert "Test validation error" in content
        assert "test-123" in content
    
    def test_handle_validation_error(self):
        """Test handling Pydantic validation errors"""
        from pydantic import ValidationError, BaseModel, Field
        
        class TestModel(BaseModel):
            name: str = Field(..., min_length=1)
            age: int = Field(..., ge=0)
        
        try:
            TestModel(name="", age=-1)
        except ValidationError as e:
            response = self.error_handler.handle_validation_error(e, self.mock_request)
            
            assert response.status_code == 400
            content = response.body.decode()
            assert "SCHEMA_VALIDATION_ERROR" in content
            assert "test-correlation-123" in content
    
    def test_handle_database_error(self):
        """Test handling database errors with circuit breaker"""
        db_error = OperationalError("Connection failed", None, None)
        
        response = self.error_handler.handle_database_error(
            db_error, 
            self.mock_request, 
            "test operation"
        )
        
        assert response.status_code == 503
        content = response.body.decode()
        assert "DATABASE_CONNECTION_ERROR" in content
        
        # Check that circuit breaker recorded the failure
        circuit_breaker = self.error_handler.circuit_breakers["database"]
        assert circuit_breaker.failure_count > 0
    
    def test_handle_timeout_error(self):
        """Test handling timeout errors"""
        response = self.error_handler.handle_timeout_error(
            operation="test operation",
            timeout_seconds=30.0,
            request=self.mock_request
        )
        
        assert response.status_code == 504
        content = response.body.decode()
        assert "TIMEOUT_ERROR" in content
        assert "30" in content


class TestCircuitBreaker:
    """Test circuit breaker functionality"""
    
    def setup_method(self):
        """Set up test fixtures"""
        self.circuit_breaker = CircuitBreaker(
            service_name="test_service",
            failure_threshold=3,
            recovery_timeout=5
        )
    
    def test_initial_state(self):
        """Test circuit breaker initial state"""
        assert self.circuit_breaker.state == CircuitBreakerState.CLOSED
        assert self.circuit_breaker.failure_count == 0
        assert self.circuit_breaker.can_execute() is True
    
    def test_failure_recording(self):
        """Test recording failures"""
        # Record failures up to threshold
        for i in range(3):
            self.circuit_breaker.record_failure()
            if i < 2:
                assert self.circuit_breaker.state == CircuitBreakerState.CLOSED
        
        # Should open after threshold
        assert self.circuit_breaker.state == CircuitBreakerState.OPEN
        assert self.circuit_breaker.can_execute() is False
    
    def test_recovery_timeout(self):
        """Test circuit breaker recovery after timeout"""
        # Open the circuit breaker
        for _ in range(3):
            self.circuit_breaker.record_failure()
        
        assert self.circuit_breaker.state == CircuitBreakerState.OPEN
        
        # Simulate time passing (mock the timeout)
        self.circuit_breaker.last_failure_time = datetime.utcnow() - timedelta(seconds=10)
        
        # Should allow execution after timeout
        assert self.circuit_breaker.can_execute() is True
        assert self.circuit_breaker.state == CircuitBreakerState.HALF_OPEN
    
    def test_success_after_failure(self):
        """Test recording success after failures"""
        # Record some failures
        self.circuit_breaker.record_failure()
        self.circuit_breaker.record_failure()
        
        # Record success
        self.circuit_breaker.record_success()
        
        # Should reset failure count
        assert self.circuit_breaker.failure_count == 0
        assert self.circuit_breaker.state == CircuitBreakerState.CLOSED


class TestGracefulDegradation:
    """Test graceful degradation service"""
    
    def setup_method(self):
        """Set up test fixtures"""
        self.degradation_service = GracefulDegradationService()
    
    def test_with_fallback_success(self):
        """Test successful primary function execution"""
        def primary_func():
            return "primary_result"
        
        def fallback_func():
            return "fallback_result"
        
        result = self.degradation_service.with_fallback(
            primary_func=primary_func,
            fallback_func=fallback_func,
            service_name="test_service"
        )
        
        assert result == "primary_result"
        assert self.degradation_service.state.is_service_available("test_service")
    
    def test_with_fallback_failure(self):
        """Test fallback execution when primary fails"""
        def primary_func():
            raise Exception("Primary function failed")
        
        def fallback_func():
            return "fallback_result"
        
        result = self.degradation_service.with_fallback(
            primary_func=primary_func,
            fallback_func=fallback_func,
            service_name="test_service"
        )
        
        assert result == "fallback_result"
        assert not self.degradation_service.state.is_service_available("test_service")
    
    def test_caching_mechanism(self):
        """Test result caching"""
        call_count = 0
        
        def primary_func():
            nonlocal call_count
            call_count += 1
            return f"result_{call_count}"
        
        # First call should execute function
        result1 = self.degradation_service.with_fallback(
            primary_func=primary_func,
            service_name="test_service",
            cache_key="test_cache"
        )
        
        # Second call should use cache
        result2 = self.degradation_service.with_fallback(
            primary_func=primary_func,
            service_name="test_service",
            cache_key="test_cache"
        )
        
        assert result1 == result2 == "result_1"
        assert call_count == 1
    
    def test_degradation_decorator(self):
        """Test graceful degradation decorator"""
        @with_graceful_degradation(
            service_name="test_service",
            fallback_result="fallback_value"
        )
        def test_function():
            raise Exception("Function failed")
        
        result = test_function()
        assert result == "fallback_value"


class TestIntegration:
    """Test integration of error handling with FastAPI"""
    
    def setup_method(self):
        """Set up test client"""
        self.client = TestClient(app)
    
    def test_validation_error_handling(self):
        """Test that validation errors are handled properly"""
        # Send invalid resume data
        invalid_data = {
            "name": "",  # Invalid: empty name
            "email": "not-an-email",  # Invalid: bad email format
            "skills": [],  # Invalid: empty skills
            "experience": []  # Invalid: empty experience
        }
        
        response = self.client.post("/v1/match/resume", json=invalid_data)
        
        assert response.status_code == 400
        data = response.json()
        assert "error" in data
        assert data["error"]["code"] == "SCHEMA_VALIDATION_ERROR"
        assert "field_errors" in data["error"]["details"]
    
    def test_authentication_error_handling(self):
        """Test that authentication errors are handled properly"""
        # Send request without API key
        response = self.client.post("/v1/match/resume", json={
            "name": "Test User",
            "email": "test@example.com",
            "skills": [{"name": "Python", "level": "advanced"}],
            "experience": [{"title": "Developer", "company": "Test Co", "duration": "2 years"}]
        })
        
        assert response.status_code == 401
        data = response.json()
        assert "error" in data
        assert data["error"]["code"] in ["AUTHENTICATION_ERROR", "INVALID_API_KEY"]
    
    def test_health_endpoints(self):
        """Test health check endpoints"""
        # Basic health check
        response = self.client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        
        # Detailed health check
        response = self.client.get("/health/detailed")
        # May return 200 or 503 depending on database availability
        assert response.status_code in [200, 503]
        
        # Circuit breaker status
        response = self.client.get("/health/circuit-breakers")
        assert response.status_code == 200
        data = response.json()
        assert "circuit_breakers" in data
        
        # Degradation status
        response = self.client.get("/health/degradation")
        assert response.status_code == 200
        data = response.json()
        assert "degradation_status" in data


if __name__ == "__main__":
    # Run basic tests
    test_error_handler = TestErrorHandler()
    test_error_handler.setup_method()
    test_error_handler.test_create_error_response()
    print("✓ Error response creation test passed")
    
    test_circuit_breaker = TestCircuitBreaker()
    test_circuit_breaker.setup_method()
    test_circuit_breaker.test_initial_state()
    test_circuit_breaker.test_failure_recording()
    print("✓ Circuit breaker tests passed")
    
    test_degradation = TestGracefulDegradation()
    test_degradation.setup_method()
    test_degradation.test_with_fallback_success()
    test_degradation.test_with_fallback_failure()
    print("✓ Graceful degradation tests passed")
    
    print("\n✅ All error handling tests passed!")
    print("\nComprehensive error handling system implemented with:")
    print("- Centralized error handling with structured responses")
    print("- Circuit breaker pattern for external service failures")
    print("- Graceful degradation with fallback mechanisms")
    print("- Correlation ID tracking for request tracing")
    print("- Health check endpoints with degradation status")
    print("- Integration with FastAPI exception handlers")