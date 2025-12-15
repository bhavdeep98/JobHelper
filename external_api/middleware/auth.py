"""
Authentication middleware for API key validation and client identification.
"""
import hashlib
import logging
from typing import Optional
from fastapi import Request, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from datetime import datetime

from database import get_db
from models import APIKey

logger = logging.getLogger(__name__)

class APIKeyAuth:
    """API Key authentication handler"""
    
    def __init__(self):
        self.security = HTTPBearer(auto_error=False)
    
    def hash_api_key(self, api_key: str) -> str:
        """Hash API key for secure storage and comparison"""
        return hashlib.sha256(api_key.encode()).hexdigest()
    
    async def authenticate(self, request: Request) -> Optional[APIKey]:
        """
        Authenticate request using API key from Authorization header with caching
        
        Args:
            request: FastAPI request object
            
        Returns:
            APIKey object if authentication successful, None otherwise
            
        Raises:
            HTTPException: If authentication fails
        """
        # Import cache service here to avoid circular imports
        from services.cache_service import cache_service
        
        # Extract API key from Authorization header
        authorization = request.headers.get("Authorization")
        if not authorization:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail={
                    "error": {
                        "code": "MISSING_API_KEY",
                        "message": "API key required in Authorization header",
                        "details": {
                            "expected_format": "Bearer <api_key>",
                            "correlation_id": getattr(request.state, 'correlation_id', 'unknown')
                        }
                    }
                }
            )
        
        # Parse Bearer token format
        if not authorization.startswith("Bearer "):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail={
                    "error": {
                        "code": "INVALID_AUTH_FORMAT",
                        "message": "Authorization header must use Bearer format",
                        "details": {
                            "expected_format": "Bearer <api_key>",
                            "correlation_id": getattr(request.state, 'correlation_id', 'unknown')
                        }
                    }
                }
            )
        
        api_key = authorization[7:]  # Remove "Bearer " prefix
        
        if not api_key:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail={
                    "error": {
                        "code": "EMPTY_API_KEY",
                        "message": "API key cannot be empty",
                        "details": {
                            "correlation_id": getattr(request.state, 'correlation_id', 'unknown')
                        }
                    }
                }
            )
        
        # Hash the provided API key
        key_hash = self.hash_api_key(api_key)
        
        # Try to get API key from cache first
        cached_api_key_data = cache_service.get_cached_api_key_validation(key_hash)
        if cached_api_key_data:
            logger.debug(f"API key validation cache hit for client: {cached_api_key_data.get('client_name')}")
            
            # Create APIKey object from cached data
            api_key_record = APIKey(
                id=cached_api_key_data['id'],
                key_hash=cached_api_key_data['key_hash'],
                client_name=cached_api_key_data['client_name'],
                tier=cached_api_key_data['tier'],
                rate_limit_per_minute=cached_api_key_data['rate_limit_per_minute'],
                rate_limit_per_hour=cached_api_key_data['rate_limit_per_hour'],
                is_active=cached_api_key_data['is_active'],
                created_at=cached_api_key_data.get('created_at'),
                last_used_at=cached_api_key_data.get('last_used_at')
            )
            
            # Update last used timestamp in background (don't block request)
            # In production, you might want to use a background task for this
            return api_key_record
        
        # Cache miss - look up API key in database
        db: Session = next(get_db())
        try:
            api_key_record = db.query(APIKey).filter(
                APIKey.key_hash == key_hash,
                APIKey.is_active == True
            ).first()
            
            if not api_key_record:
                logger.warning(f"Invalid API key attempt - Correlation ID: {getattr(request.state, 'correlation_id', 'unknown')}")
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail={
                        "error": {
                            "code": "INVALID_API_KEY",
                            "message": "Invalid or inactive API key",
                            "details": {
                                "correlation_id": getattr(request.state, 'correlation_id', 'unknown')
                            }
                        }
                    }
                )
            
            # Cache the API key validation result
            api_key_data = {
                'id': api_key_record.id,
                'key_hash': api_key_record.key_hash,
                'client_name': api_key_record.client_name,
                'tier': api_key_record.tier,
                'rate_limit_per_minute': api_key_record.rate_limit_per_minute,
                'rate_limit_per_hour': api_key_record.rate_limit_per_hour,
                'is_active': api_key_record.is_active,
                'created_at': api_key_record.created_at.isoformat() if api_key_record.created_at else None,
                'last_used_at': api_key_record.last_used_at.isoformat() if api_key_record.last_used_at else None
            }
            
            cache_service.cache_api_key_validation(key_hash, api_key_data)
            
            # Update last used timestamp
            api_key_record.last_used_at = datetime.utcnow()
            db.commit()
            
            logger.info(f"Successful authentication for client: {api_key_record.client_name} - Correlation ID: {getattr(request.state, 'correlation_id', 'unknown')}")
            
            return api_key_record
            
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Database error during authentication: {e} - Correlation ID: {getattr(request.state, 'correlation_id', 'unknown')}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail={
                    "error": {
                        "code": "AUTH_DATABASE_ERROR",
                        "message": "Authentication service temporarily unavailable",
                        "details": {
                            "correlation_id": getattr(request.state, 'correlation_id', 'unknown')
                        }
                    }
                }
            )
        finally:
            db.close()

# Global authentication instance
api_key_auth = APIKeyAuth()


async def get_current_api_key(request: Request) -> APIKey:
    """
    FastAPI dependency for API key authentication.
    
    Args:
        request: FastAPI request object
        
    Returns:
        APIKey object for authenticated client
        
    Raises:
        HTTPException: If authentication fails
    """
    return await api_key_auth.authenticate(request)