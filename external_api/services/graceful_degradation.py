"""
Graceful degradation service for handling external service failures.

This module provides mechanisms to gracefully handle failures of external
services like Redis cache, scraping services, and database connections
while maintaining core functionality.
"""

import logging
from typing import Dict, Any, Optional, List, Callable, TypeVar, Generic
from datetime import datetime, timedelta
from dataclasses import dataclass, field
from enum import Enum
import json
import asyncio
from functools import wraps

logger = logging.getLogger(__name__)

T = TypeVar('T')


class DegradationLevel(str, Enum):
    """Levels of service degradation"""
    NORMAL = "normal"
    CACHE_DISABLED = "cache_disabled"
    SCRAPING_DISABLED = "scraping_disabled"
    READ_ONLY = "read_only"
    MINIMAL = "minimal"


@dataclass
class DegradationState:
    """Current degradation state of the system"""
    level: DegradationLevel = DegradationLevel.NORMAL
    disabled_services: List[str] = field(default_factory=list)
    fallback_data: Dict[str, Any] = field(default_factory=dict)
    last_updated: datetime = field(default_factory=datetime.utcnow)
    
    def is_service_available(self, service_name: str) -> bool:
        """Check if a service is available (not disabled)"""
        return service_name not in self.disabled_services
    
    def disable_service(self, service_name: str):
        """Disable a service due to failures"""
        if service_name not in self.disabled_services:
            self.disabled_services.append(service_name)
            self.last_updated = datetime.utcnow()
            logger.warning(f"Service {service_name} disabled due to failures")
    
    def enable_service(self, service_name: str):
        """Re-enable a service after recovery"""
        if service_name in self.disabled_services:
            self.disabled_services.remove(service_name)
            self.last_updated = datetime.utcnow()
            logger.info(f"Service {service_name} re-enabled after recovery")


class GracefulDegradationService:
    """Service for managing graceful degradation of external dependencies"""
    
    def __init__(self):
        self.state = DegradationState()
        self.fallback_cache: Dict[str, Any] = {}
        self.cache_ttl: Dict[str, datetime] = {}
        self.default_cache_duration = timedelta(minutes=30)
        
        # Static fallback data for when all external services fail
        self.static_fallbacks = {
            "company_stages": ["seed", "series-a", "series-b", "series-c", "growth", "ipo"],
            "company_sizes": ["startup", "small", "medium", "large", "enterprise"],
            "industries": ["technology", "healthcare", "finance", "education", "retail", "manufacturing"],
            "skills": ["python", "javascript", "react", "node.js", "sql", "aws", "docker", "kubernetes"],
            "experience_levels": ["junior", "mid", "senior", "staff", "principal", "director"]
        }
    
    def with_fallback(
        self,
        primary_func: Callable[[], T],
        fallback_func: Optional[Callable[[], T]] = None,
        service_name: str = "unknown",
        cache_key: Optional[str] = None,
        cache_duration: Optional[timedelta] = None
    ) -> T:
        """
        Execute a function with fallback handling.
        
        Args:
            primary_func: Primary function to execute
            fallback_func: Fallback function if primary fails
            service_name: Name of the service for tracking
            cache_key: Key for caching results
            cache_duration: How long to cache results
            
        Returns:
            Result from primary function or fallback
        """
        # Check if service is disabled
        if not self.state.is_service_available(service_name):
            logger.info(f"Service {service_name} is disabled, using fallback")
            return self._execute_fallback(fallback_func, cache_key, service_name)
        
        # Check cache first if cache_key provided
        if cache_key and self._is_cached(cache_key):
            logger.debug(f"Returning cached result for {cache_key}")
            return self.fallback_cache[cache_key]
        
        try:
            # Execute primary function
            result = primary_func()
            
            # Cache successful result
            if cache_key:
                self._cache_result(cache_key, result, cache_duration)
            
            # Re-enable service if it was disabled
            if service_name in self.state.disabled_services:
                self.state.enable_service(service_name)
            
            return result
            
        except Exception as e:
            logger.warning(f"Primary function failed for {service_name}: {str(e)}")
            
            # Disable service after failure
            self.state.disable_service(service_name)
            
            # Try fallback
            return self._execute_fallback(fallback_func, cache_key, service_name)
    
    async def with_fallback_async(
        self,
        primary_func: Callable[[], T],
        fallback_func: Optional[Callable[[], T]] = None,
        service_name: str = "unknown",
        cache_key: Optional[str] = None,
        cache_duration: Optional[timedelta] = None
    ) -> T:
        """Async version of with_fallback"""
        # Check if service is disabled
        if not self.state.is_service_available(service_name):
            logger.info(f"Service {service_name} is disabled, using fallback")
            return self._execute_fallback(fallback_func, cache_key, service_name)
        
        # Check cache first if cache_key provided
        if cache_key and self._is_cached(cache_key):
            logger.debug(f"Returning cached result for {cache_key}")
            return self.fallback_cache[cache_key]
        
        try:
            # Execute primary function
            if asyncio.iscoroutinefunction(primary_func):
                result = await primary_func()
            else:
                result = primary_func()
            
            # Cache successful result
            if cache_key:
                self._cache_result(cache_key, result, cache_duration)
            
            # Re-enable service if it was disabled
            if service_name in self.state.disabled_services:
                self.state.enable_service(service_name)
            
            return result
            
        except Exception as e:
            logger.warning(f"Primary async function failed for {service_name}: {str(e)}")
            
            # Disable service after failure
            self.state.disable_service(service_name)
            
            # Try fallback
            return self._execute_fallback(fallback_func, cache_key, service_name)
    
    def _execute_fallback(
        self,
        fallback_func: Optional[Callable[[], T]],
        cache_key: Optional[str],
        service_name: str
    ) -> T:
        """Execute fallback function or return cached/static data"""
        # Try cached result first
        if cache_key and self._is_cached(cache_key, ignore_ttl=True):
            logger.info(f"Using stale cached result for {cache_key} due to {service_name} failure")
            return self.fallback_cache[cache_key]
        
        # Try fallback function
        if fallback_func:
            try:
                result = fallback_func()
                logger.info(f"Fallback function succeeded for {service_name}")
                return result
            except Exception as e:
                logger.error(f"Fallback function also failed for {service_name}: {str(e)}")
        
        # Try static fallback data
        if cache_key and cache_key in self.static_fallbacks:
            logger.info(f"Using static fallback data for {cache_key}")
            return self.static_fallbacks[cache_key]
        
        # Last resort: raise exception
        raise Exception(f"All fallback mechanisms failed for {service_name}")
    
    def _is_cached(self, cache_key: str, ignore_ttl: bool = False) -> bool:
        """Check if result is cached and not expired"""
        if cache_key not in self.fallback_cache:
            return False
        
        if ignore_ttl:
            return True
        
        if cache_key in self.cache_ttl:
            return datetime.utcnow() < self.cache_ttl[cache_key]
        
        return True
    
    def _cache_result(
        self,
        cache_key: str,
        result: Any,
        cache_duration: Optional[timedelta] = None
    ):
        """Cache a result with TTL"""
        self.fallback_cache[cache_key] = result
        
        duration = cache_duration or self.default_cache_duration
        self.cache_ttl[cache_key] = datetime.utcnow() + duration
        
        logger.debug(f"Cached result for {cache_key} with TTL {duration}")
    
    def get_degradation_status(self) -> Dict[str, Any]:
        """Get current degradation status"""
        return {
            "degradation_level": self.state.level,
            "disabled_services": self.state.disabled_services,
            "last_updated": self.state.last_updated.isoformat(),
            "cache_entries": len(self.fallback_cache),
            "available_fallbacks": list(self.static_fallbacks.keys())
        }
    
    def clear_cache(self, cache_key: Optional[str] = None):
        """Clear cache entries"""
        if cache_key:
            self.fallback_cache.pop(cache_key, None)
            self.cache_ttl.pop(cache_key, None)
            logger.info(f"Cleared cache for {cache_key}")
        else:
            self.fallback_cache.clear()
            self.cache_ttl.clear()
            logger.info("Cleared all cache entries")
    
    def force_enable_service(self, service_name: str):
        """Force enable a service (for manual recovery)"""
        self.state.enable_service(service_name)
        logger.info(f"Manually enabled service {service_name}")
    
    def force_disable_service(self, service_name: str):
        """Force disable a service (for maintenance)"""
        self.state.disable_service(service_name)
        logger.info(f"Manually disabled service {service_name}")


# Decorator for automatic fallback handling
def with_graceful_degradation(
    service_name: str,
    cache_key: Optional[str] = None,
    cache_duration: Optional[timedelta] = None,
    fallback_result: Any = None
):
    """
    Decorator for automatic graceful degradation handling.
    
    Args:
        service_name: Name of the service for tracking
        cache_key: Key for caching results
        cache_duration: How long to cache results
        fallback_result: Static fallback result if all else fails
    """
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            degradation_service = get_degradation_service()
            
            def primary_func():
                return func(*args, **kwargs)
            
            def fallback_func():
                if fallback_result is not None:
                    return fallback_result
                raise Exception("No fallback available")
            
            return degradation_service.with_fallback(
                primary_func=primary_func,
                fallback_func=fallback_func if fallback_result is not None else None,
                service_name=service_name,
                cache_key=cache_key,
                cache_duration=cache_duration
            )
        
        @wraps(func)
        async def async_wrapper(*args, **kwargs):
            degradation_service = get_degradation_service()
            
            async def primary_func():
                return await func(*args, **kwargs)
            
            def fallback_func():
                if fallback_result is not None:
                    return fallback_result
                raise Exception("No fallback available")
            
            return await degradation_service.with_fallback_async(
                primary_func=primary_func,
                fallback_func=fallback_func if fallback_result is not None else None,
                service_name=service_name,
                cache_key=cache_key,
                cache_duration=cache_duration
            )
        
        # Return appropriate wrapper based on function type
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        else:
            return wrapper
    
    return decorator


# Global degradation service instance
_degradation_service: Optional[GracefulDegradationService] = None


def get_degradation_service() -> GracefulDegradationService:
    """Get or create the global degradation service instance"""
    global _degradation_service
    if _degradation_service is None:
        _degradation_service = GracefulDegradationService()
    return _degradation_service


# Convenience functions for common degradation scenarios
def with_redis_fallback(
    redis_func: Callable[[], T],
    fallback_func: Optional[Callable[[], T]] = None,
    cache_key: Optional[str] = None
) -> T:
    """Execute function with Redis fallback handling"""
    return get_degradation_service().with_fallback(
        primary_func=redis_func,
        fallback_func=fallback_func,
        service_name="redis",
        cache_key=cache_key,
        cache_duration=timedelta(minutes=15)  # Shorter TTL for Redis fallbacks
    )


def with_database_fallback(
    db_func: Callable[[], T],
    fallback_func: Optional[Callable[[], T]] = None,
    cache_key: Optional[str] = None
) -> T:
    """Execute function with database fallback handling"""
    return get_degradation_service().with_fallback(
        primary_func=db_func,
        fallback_func=fallback_func,
        service_name="database",
        cache_key=cache_key,
        cache_duration=timedelta(hours=1)  # Longer TTL for database fallbacks
    )


def with_scraping_fallback(
    scraping_func: Callable[[], T],
    fallback_func: Optional[Callable[[], T]] = None,
    cache_key: Optional[str] = None
) -> T:
    """Execute function with scraping service fallback handling"""
    return get_degradation_service().with_fallback(
        primary_func=scraping_func,
        fallback_func=fallback_func,
        service_name="scraping_service",
        cache_key=cache_key,
        cache_duration=timedelta(hours=6)  # Long TTL for scraping fallbacks
    )