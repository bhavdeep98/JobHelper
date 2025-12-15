"""
Combined middleware that integrates authentication, rate limiting, and logging.
"""
import logging
from typing import Callable
from fastapi import Request, Response, HTTPException

from .auth import api_key_auth
from .rate_limit import rate_limiter
from .logging import request_logger

logger = logging.getLogger(__name__)

class CombinedMiddleware:
    """Combined middleware for authentication, rate limiting, and logging"""
    
    def __init__(self):
        self.protected_paths = ['/v1/']  # Paths that require authentication
        self.public_paths = ['/health', '/docs', '/openapi.json']  # Removed root path
        self.exact_public_paths = ['/']  # Exact matches for public paths
    
    def _is_protected_path(self, path: str) -> bool:
        """Check if path requires authentication"""
        # Exact public paths don't require auth
        if path in self.exact_public_paths:
            return False
            
        # Public path prefixes don't require auth
        if any(path.startswith(public) for public in self.public_paths):
            return False
        
        # Protected paths require auth
        return any(path.startswith(protected) for protected in self.protected_paths)
    
    async def __call__(self, request: Request, call_next: Callable) -> Response:
        """
        Process request through authentication, rate limiting, and logging
        
        Args:
            request: FastAPI request object
            call_next: Next middleware/endpoint in chain
            
        Returns:
            Response object
        """
        api_key_record = None
        
        try:
            # Check if path requires authentication
            if self._is_protected_path(request.url.path):
                # Authenticate request
                api_key_record = await api_key_auth.authenticate(request)
                
                # Check rate limits
                await rate_limiter.check_rate_limit(request, api_key_record)
            
            # Process request with logging
            response = await request_logger.log_request_response(
                request, call_next, api_key_record
            )
            
            return response
            
        except HTTPException:
            # Re-raise HTTP exceptions (auth/rate limit errors)
            raise
        except Exception as e:
            logger.error(f"Middleware error: {e}", exc_info=True)
            raise HTTPException(
                status_code=500,
                detail={
                    "error": {
                        "code": "MIDDLEWARE_ERROR",
                        "message": "Internal server error in request processing",
                        "details": {
                            "correlation_id": getattr(request.state, 'correlation_id', 'unknown')
                        }
                    }
                }
            )

# Global combined middleware instance
combined_middleware = CombinedMiddleware()