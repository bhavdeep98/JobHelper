"""
Request logging middleware with correlation IDs and structured logging.
"""
import time
import uuid
import json
import logging
import threading
from typing import Callable, Dict, Any
from collections import defaultdict, deque
from datetime import datetime, timedelta
from fastapi import Request, Response
from sqlalchemy.orm import Session

from database import get_db
from models import RecommendationLog, APIKey

logger = logging.getLogger(__name__)

class PerformanceMetrics:
    """Thread-safe performance metrics collector"""
    
    def __init__(self, window_size: int = 1000):
        self._lock = threading.Lock()
        self.window_size = window_size
        
        # Response time tracking
        self.response_times = defaultdict(lambda: deque(maxlen=window_size))
        
        # Error rate tracking
        self.error_counts = defaultdict(int)
        self.request_counts = defaultdict(int)
        
        # Status code tracking
        self.status_codes = defaultdict(lambda: defaultdict(int))
        
        # Endpoint performance tracking
        self.endpoint_metrics = defaultdict(lambda: {
            'total_requests': 0,
            'total_response_time': 0.0,
            'error_count': 0,
            'last_request': None
        })
        
        # Time-based metrics (last hour)
        self.hourly_metrics = defaultdict(lambda: {
            'requests': deque(maxlen=3600),  # Store timestamps for last hour
            'errors': deque(maxlen=3600),
            'response_times': deque(maxlen=3600)
        })
    
    def record_request(self, endpoint: str, method: str, status_code: int, 
                      response_time_ms: float, is_error: bool = False):
        """Record request metrics in a thread-safe manner"""
        with self._lock:
            now = datetime.utcnow()
            key = f"{method}:{endpoint}"
            
            # Record response time
            self.response_times[key].append(response_time_ms)
            
            # Update counters
            self.request_counts[key] += 1
            if is_error:
                self.error_counts[key] += 1
            
            # Record status code
            self.status_codes[key][status_code] += 1
            
            # Update endpoint metrics
            metrics = self.endpoint_metrics[key]
            metrics['total_requests'] += 1
            metrics['total_response_time'] += response_time_ms
            if is_error:
                metrics['error_count'] += 1
            metrics['last_request'] = now.isoformat()
            
            # Record hourly metrics
            hourly = self.hourly_metrics[key]
            hourly['requests'].append(now)
            hourly['response_times'].append(response_time_ms)
            if is_error:
                hourly['errors'].append(now)
    
    def get_metrics(self) -> Dict[str, Any]:
        """Get current performance metrics"""
        with self._lock:
            now = datetime.utcnow()
            one_hour_ago = now - timedelta(hours=1)
            
            metrics = {
                'timestamp': now.isoformat(),
                'endpoints': {},
                'overall': {
                    'total_requests': sum(self.request_counts.values()),
                    'total_errors': sum(self.error_counts.values()),
                    'error_rate': 0.0,
                    'avg_response_time_ms': 0.0
                }
            }
            
            total_requests = 0
            total_errors = 0
            total_response_time = 0.0
            
            for endpoint, count in self.request_counts.items():
                if count == 0:
                    continue
                
                # Calculate metrics for this endpoint
                error_count = self.error_counts[endpoint]
                error_rate = (error_count / count) * 100 if count > 0 else 0
                
                response_times = list(self.response_times[endpoint])
                avg_response_time = sum(response_times) / len(response_times) if response_times else 0
                
                # Calculate percentiles
                sorted_times = sorted(response_times)
                p50 = sorted_times[len(sorted_times) // 2] if sorted_times else 0
                p95 = sorted_times[int(len(sorted_times) * 0.95)] if sorted_times else 0
                p99 = sorted_times[int(len(sorted_times) * 0.99)] if sorted_times else 0
                
                # Hourly metrics
                hourly = self.hourly_metrics[endpoint]
                recent_requests = [ts for ts in hourly['requests'] if ts > one_hour_ago]
                recent_errors = [ts for ts in hourly['errors'] if ts > one_hour_ago]
                recent_response_times = list(hourly['response_times'])[-len(recent_requests):]
                
                hourly_error_rate = (len(recent_errors) / len(recent_requests)) * 100 if recent_requests else 0
                hourly_avg_response_time = sum(recent_response_times) / len(recent_response_times) if recent_response_times else 0
                
                metrics['endpoints'][endpoint] = {
                    'total_requests': count,
                    'error_count': error_count,
                    'error_rate_percent': round(error_rate, 2),
                    'avg_response_time_ms': round(avg_response_time, 2),
                    'response_time_percentiles': {
                        'p50': round(p50, 2),
                        'p95': round(p95, 2),
                        'p99': round(p99, 2)
                    },
                    'status_codes': dict(self.status_codes[endpoint]),
                    'last_hour': {
                        'requests': len(recent_requests),
                        'errors': len(recent_errors),
                        'error_rate_percent': round(hourly_error_rate, 2),
                        'avg_response_time_ms': round(hourly_avg_response_time, 2)
                    }
                }
                
                # Accumulate for overall metrics
                total_requests += count
                total_errors += error_count
                total_response_time += sum(response_times)
            
            # Calculate overall metrics
            if total_requests > 0:
                metrics['overall']['error_rate'] = round((total_errors / total_requests) * 100, 2)
                metrics['overall']['avg_response_time_ms'] = round(total_response_time / total_requests, 2)
            
            return metrics
    
    def reset_metrics(self):
        """Reset all metrics (useful for testing or periodic cleanup)"""
        with self._lock:
            self.response_times.clear()
            self.error_counts.clear()
            self.request_counts.clear()
            self.status_codes.clear()
            self.endpoint_metrics.clear()
            self.hourly_metrics.clear()

# Global performance metrics instance
performance_metrics = PerformanceMetrics()

class RequestLoggingMiddleware:
    """Middleware for comprehensive request/response logging with correlation IDs"""
    
    def __init__(self):
        self.sensitive_headers = {
            'authorization', 'x-api-key', 'cookie', 'set-cookie'
        }
        self.sensitive_fields = {
            'password', 'token', 'key', 'secret', 'email'
        }
    
    def _sanitize_data(self, data: dict) -> dict:
        """Remove or mask sensitive information from logged data"""
        if not isinstance(data, dict):
            return data
        
        sanitized = {}
        for key, value in data.items():
            key_lower = key.lower()
            
            if any(sensitive in key_lower for sensitive in self.sensitive_fields):
                sanitized[key] = "***REDACTED***"
            elif isinstance(value, dict):
                sanitized[key] = self._sanitize_data(value)
            elif isinstance(value, list):
                sanitized[key] = [
                    self._sanitize_data(item) if isinstance(item, dict) else item
                    for item in value
                ]
            else:
                sanitized[key] = value
        
        return sanitized
    
    def _sanitize_headers(self, headers: dict) -> dict:
        """Sanitize request headers for logging"""
        sanitized = {}
        for key, value in headers.items():
            if key.lower() in self.sensitive_headers:
                sanitized[key] = "***REDACTED***"
            else:
                sanitized[key] = value
        return sanitized
    
    async def log_request_response(
        self, 
        request: Request, 
        call_next: Callable,
        api_key_record: APIKey = None
    ) -> Response:
        """
        Log request and response with correlation ID and performance metrics
        
        Args:
            request: FastAPI request object
            call_next: Next middleware/endpoint in chain
            api_key_record: Authenticated API key (if available)
            
        Returns:
            Response object
        """
        # Generate correlation ID if not already present
        if not hasattr(request.state, 'correlation_id'):
            request.state.correlation_id = str(uuid.uuid4())
        
        correlation_id = request.state.correlation_id
        start_time = time.time()
        
        # Extract request information
        request_info = {
            "correlation_id": correlation_id,
            "method": request.method,
            "url": str(request.url),
            "path": request.url.path,
            "query_params": dict(request.query_params),
            "headers": self._sanitize_headers(dict(request.headers)),
            "client_ip": request.client.host if request.client else "unknown",
            "user_agent": request.headers.get("user-agent", "unknown"),
            "client_name": api_key_record.client_name if api_key_record else "unauthenticated",
            "client_tier": api_key_record.tier if api_key_record else "none",
            "timestamp": time.time()
        }
        
        # Log request start with structured JSON
        logger.info(
            "Request started",
            extra={
                "event_type": "request_start",
                "structured_log": True,
                **request_info
            }
        )
        
        # Process request
        try:
            response = await call_next(request)
            
            # Calculate processing time
            process_time = time.time() - start_time
            process_time_ms = round(process_time * 1000, 2)
            
            # Extract response information
            response_info = {
                "status_code": response.status_code,
                "processing_time_ms": process_time_ms,
                "response_size": len(response.body) if hasattr(response, 'body') else 0,
            }
            
            # Record performance metrics
            is_error = response.status_code >= 400
            performance_metrics.record_request(
                endpoint=request.url.path,
                method=request.method,
                status_code=response.status_code,
                response_time_ms=process_time_ms,
                is_error=is_error
            )
            
            # Add rate limit headers to response if available
            if hasattr(request.state, 'rate_limit_info'):
                rate_info = request.state.rate_limit_info
                response.headers["X-RateLimit-Limit-Minute"] = str(rate_info.get('minute_limit', 'unknown'))
                response.headers["X-RateLimit-Limit-Hour"] = str(rate_info.get('hour_limit', 'unknown'))
                response.headers["X-RateLimit-Remaining-Minute"] = str(rate_info['minute_remaining'])
                response.headers["X-RateLimit-Remaining-Hour"] = str(rate_info['hour_remaining'])
                response.headers["X-RateLimit-Reset-Minute"] = str(rate_info['minute_reset'])
                response.headers["X-RateLimit-Reset-Hour"] = str(rate_info['hour_reset'])
                response.headers["X-RateLimit-Tier"] = rate_info['tier']
            
            # Add correlation ID and performance headers to response
            response.headers["X-Correlation-ID"] = correlation_id
            response.headers["X-Response-Time-Ms"] = str(process_time_ms)
            
            # Log successful response with structured JSON
            logger.info(
                "Request completed successfully",
                extra={
                    "event_type": "request_success",
                    "structured_log": True,
                    **request_info,
                    **response_info
                }
            )
            
            # Store request log in database for analytics (async/background)
            if api_key_record and request.url.path.startswith('/v1/'):
                try:
                    self._store_request_log(
                        api_key_record, 
                        request, 
                        response_info, 
                        correlation_id
                    )
                except Exception as e:
                    logger.error(f"Failed to store request log: {e}")
            
            return response
            
        except Exception as e:
            # Calculate processing time for error case
            process_time = time.time() - start_time
            process_time_ms = round(process_time * 1000, 2)
            
            # Record error metrics
            performance_metrics.record_request(
                endpoint=request.url.path,
                method=request.method,
                status_code=500,  # Assume 500 for unhandled exceptions
                response_time_ms=process_time_ms,
                is_error=True
            )
            
            # Log error with structured JSON
            logger.error(
                "Request failed with error",
                extra={
                    "event_type": "request_error",
                    "structured_log": True,
                    **request_info,
                    "error_type": type(e).__name__,
                    "error_message": str(e),
                    "processing_time_ms": process_time_ms
                },
                exc_info=True
            )
            
            # Re-raise the exception
            raise
    
    def _store_request_log(
        self, 
        api_key_record: APIKey, 
        request: Request, 
        response_info: dict, 
        correlation_id: str
    ) -> None:
        """Store request log in database for analytics"""
        try:
            db: Session = next(get_db())
            
            # Determine request type based on endpoint
            request_type = "unknown"
            if "/match/resume" in request.url.path:
                request_type = "resume_match"
            elif "/search/jobs" in request.url.path:
                request_type = "job_search"
            elif "/feedback" in request.url.path:
                request_type = "feedback"
            
            # Create log entry
            log_entry = RecommendationLog(
                api_key_id=api_key_record.id,
                request_type=request_type,
                input_hash="placeholder",  # Will be set by endpoint handlers
                results_count=0,  # Will be updated by endpoint handlers
                processing_time_ms=int(response_info['processing_time_ms']),
                correlation_id=correlation_id
            )
            
            db.add(log_entry)
            db.commit()
            
        except Exception as e:
            logger.error(f"Database error storing request log: {e}")
        finally:
            db.close()

# Global logging middleware instance
request_logger = RequestLoggingMiddleware()