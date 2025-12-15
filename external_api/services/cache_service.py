"""
Caching Service for External API

This module provides comprehensive caching functionality using Redis for:
1. Company data caching with appropriate TTL values
2. Recommendation result caching with hash-based keys
3. API key validation caching to reduce database load
4. General purpose caching utilities

The service implements connection pooling and graceful degradation
when Redis is unavailable.
"""

import redis
import json
import hashlib
import logging
from typing import Any, Optional, Dict, List, Union
from datetime import datetime, timedelta
from contextlib import contextmanager

from config import settings

logger = logging.getLogger(__name__)

class CacheService:
    """
    Comprehensive caching service using Redis with connection pooling
    and graceful degradation capabilities.
    """
    
    # Cache TTL values (in seconds)
    TTL_API_KEY_VALIDATION = 300      # 5 minutes
    TTL_COMPANY_DATA = 3600           # 1 hour
    TTL_RECOMMENDATION_RESULTS = 1800  # 30 minutes
    TTL_RATE_LIMIT_COUNTERS = 3600    # 1 hour (managed by rate limiter)
    TTL_SEARCH_RESULTS = 900          # 15 minutes
    TTL_USER_PREFERENCES = 7200       # 2 hours
    
    # Cache key prefixes
    PREFIX_API_KEY = "api_key"
    PREFIX_COMPANY = "company"
    PREFIX_RECOMMENDATIONS = "recommendations"
    PREFIX_RATE_LIMIT = "rate_limit"
    PREFIX_SEARCH = "search"
    PREFIX_USER_PREFS = "user_prefs"
    
    def __init__(self):
        """Initialize Redis connection pool and test connectivity."""
        self.redis_pool = None
        self.redis_client = None
        self._initialize_redis()
    
    def _initialize_redis(self):
        """Initialize Redis connection with connection pooling."""
        try:
            # Create connection pool for better performance
            self.redis_pool = redis.ConnectionPool.from_url(
                settings.REDIS_URL,
                max_connections=20,  # Pool size
                retry_on_timeout=True,
                socket_connect_timeout=5,
                socket_timeout=5,
                decode_responses=True
            )
            
            # Create Redis client using the pool
            self.redis_client = redis.Redis(connection_pool=self.redis_pool)
            
            # Test connection
            self.redis_client.ping()
            logger.info("Redis connection pool initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize Redis connection: {e}")
            self.redis_client = None
            self.redis_pool = None
    
    @contextmanager
    def get_redis_client(self):
        """
        Context manager for Redis client with error handling.
        
        Yields:
            Redis client or None if unavailable
        """
        if self.redis_client is None:
            logger.warning("Redis client unavailable, caching disabled")
            yield None
            return
        
        try:
            yield self.redis_client
        except redis.ConnectionError as e:
            logger.error(f"Redis connection error: {e}")
            yield None
        except Exception as e:
            logger.error(f"Redis operation error: {e}")
            yield None
    
    def _generate_cache_key(self, prefix: str, *args) -> str:
        """
        Generate a cache key with prefix and hashed arguments.
        
        Args:
            prefix: Cache key prefix
            *args: Arguments to include in the key
            
        Returns:
            Generated cache key
        """
        # Create a string from all arguments
        key_parts = [str(arg) for arg in args]
        key_string = ":".join(key_parts)
        
        # Hash long keys to keep them manageable
        if len(key_string) > 100:
            key_hash = hashlib.sha256(key_string.encode()).hexdigest()[:16]
            return f"{prefix}:{key_hash}"
        
        return f"{prefix}:{key_string}"
    
    def _serialize_data(self, data: Any) -> str:
        """
        Serialize data for Redis storage.
        
        Args:
            data: Data to serialize
            
        Returns:
            JSON string representation
        """
        if hasattr(data, 'dict'):
            # Pydantic model
            return json.dumps(data.dict())
        elif hasattr(data, '__dict__'):
            # SQLAlchemy model or similar
            return json.dumps({
                key: value for key, value in data.__dict__.items()
                if not key.startswith('_')
            })
        else:
            # Regular Python object
            return json.dumps(data, default=str)
    
    def _deserialize_data(self, data_str: str) -> Any:
        """
        Deserialize data from Redis storage.
        
        Args:
            data_str: JSON string to deserialize
            
        Returns:
            Deserialized data
        """
        try:
            return json.loads(data_str)
        except json.JSONDecodeError as e:
            logger.error(f"Failed to deserialize cached data: {e}")
            return None
    
    # API Key Caching Methods
    
    def cache_api_key_validation(self, key_hash: str, api_key_data: Dict[str, Any]) -> bool:
        """
        Cache API key validation result.
        
        Args:
            key_hash: Hashed API key
            api_key_data: API key data to cache
            
        Returns:
            True if cached successfully, False otherwise
        """
        cache_key = self._generate_cache_key(self.PREFIX_API_KEY, key_hash)
        
        with self.get_redis_client() as redis_client:
            if redis_client is None:
                return False
            
            try:
                serialized_data = self._serialize_data(api_key_data)
                redis_client.setex(cache_key, self.TTL_API_KEY_VALIDATION, serialized_data)
                logger.debug(f"Cached API key validation: {cache_key}")
                return True
            except Exception as e:
                logger.error(f"Failed to cache API key validation: {e}")
                return False
    
    def get_cached_api_key_validation(self, key_hash: str) -> Optional[Dict[str, Any]]:
        """
        Get cached API key validation result.
        
        Args:
            key_hash: Hashed API key
            
        Returns:
            Cached API key data or None if not found
        """
        cache_key = self._generate_cache_key(self.PREFIX_API_KEY, key_hash)
        
        with self.get_redis_client() as redis_client:
            if redis_client is None:
                return None
            
            try:
                cached_data = redis_client.get(cache_key)
                if cached_data:
                    logger.debug(f"Cache hit for API key validation: {cache_key}")
                    return self._deserialize_data(cached_data)
                else:
                    logger.debug(f"Cache miss for API key validation: {cache_key}")
                    return None
            except Exception as e:
                logger.error(f"Failed to get cached API key validation: {e}")
                return None
    
    # Company Data Caching Methods
    
    def cache_company_data(self, company_id: int, company_data: Dict[str, Any]) -> bool:
        """
        Cache company data with 1-hour TTL.
        
        Args:
            company_id: Company ID
            company_data: Company data to cache
            
        Returns:
            True if cached successfully, False otherwise
        """
        cache_key = self._generate_cache_key(self.PREFIX_COMPANY, company_id)
        
        with self.get_redis_client() as redis_client:
            if redis_client is None:
                return False
            
            try:
                # Add cache metadata
                cache_data = {
                    "data": company_data,
                    "cached_at": datetime.utcnow().isoformat(),
                    "cache_version": "1.0"
                }
                
                serialized_data = self._serialize_data(cache_data)
                redis_client.setex(cache_key, self.TTL_COMPANY_DATA, serialized_data)
                logger.debug(f"Cached company data: {cache_key}")
                return True
            except Exception as e:
                logger.error(f"Failed to cache company data: {e}")
                return False
    
    def get_cached_company_data(self, company_id: int) -> Optional[Dict[str, Any]]:
        """
        Get cached company data.
        
        Args:
            company_id: Company ID
            
        Returns:
            Cached company data or None if not found
        """
        cache_key = self._generate_cache_key(self.PREFIX_COMPANY, company_id)
        
        with self.get_redis_client() as redis_client:
            if redis_client is None:
                return None
            
            try:
                cached_data = redis_client.get(cache_key)
                if cached_data:
                    logger.debug(f"Cache hit for company data: {cache_key}")
                    cache_obj = self._deserialize_data(cached_data)
                    return cache_obj.get("data") if cache_obj else None
                else:
                    logger.debug(f"Cache miss for company data: {cache_key}")
                    return None
            except Exception as e:
                logger.error(f"Failed to get cached company data: {e}")
                return None
    
    def cache_multiple_companies(self, companies_data: Dict[int, Dict[str, Any]]) -> int:
        """
        Cache multiple companies in a single operation.
        
        Args:
            companies_data: Dictionary mapping company_id to company data
            
        Returns:
            Number of companies successfully cached
        """
        if not companies_data:
            return 0
        
        with self.get_redis_client() as redis_client:
            if redis_client is None:
                return 0
            
            try:
                pipe = redis_client.pipeline()
                cached_count = 0
                
                for company_id, company_data in companies_data.items():
                    cache_key = self._generate_cache_key(self.PREFIX_COMPANY, company_id)
                    cache_data = {
                        "data": company_data,
                        "cached_at": datetime.utcnow().isoformat(),
                        "cache_version": "1.0"
                    }
                    
                    serialized_data = self._serialize_data(cache_data)
                    pipe.setex(cache_key, self.TTL_COMPANY_DATA, serialized_data)
                    cached_count += 1
                
                pipe.execute()
                logger.info(f"Cached {cached_count} companies in batch operation")
                return cached_count
                
            except Exception as e:
                logger.error(f"Failed to cache multiple companies: {e}")
                return 0
    
    # Recommendation Result Caching Methods
    
    def cache_recommendation_results(
        self, 
        input_hash: str, 
        results: Dict[str, Any],
        preferences_hash: Optional[str] = None
    ) -> bool:
        """
        Cache recommendation results with hash-based keys.
        
        Args:
            input_hash: Hash of input data (resume or job requirements)
            results: Recommendation results to cache
            preferences_hash: Optional hash of user preferences
            
        Returns:
            True if cached successfully, False otherwise
        """
        # Create composite key including preferences if provided
        key_parts = [input_hash]
        if preferences_hash:
            key_parts.append(preferences_hash)
        
        cache_key = self._generate_cache_key(self.PREFIX_RECOMMENDATIONS, *key_parts)
        
        with self.get_redis_client() as redis_client:
            if redis_client is None:
                return False
            
            try:
                # Add cache metadata
                cache_data = {
                    "results": results,
                    "cached_at": datetime.utcnow().isoformat(),
                    "input_hash": input_hash,
                    "preferences_hash": preferences_hash,
                    "cache_version": "1.0"
                }
                
                serialized_data = self._serialize_data(cache_data)
                redis_client.setex(cache_key, self.TTL_RECOMMENDATION_RESULTS, serialized_data)
                logger.debug(f"Cached recommendation results: {cache_key}")
                return True
            except Exception as e:
                logger.error(f"Failed to cache recommendation results: {e}")
                return False
    
    def get_cached_recommendation_results(
        self, 
        input_hash: str,
        preferences_hash: Optional[str] = None
    ) -> Optional[Dict[str, Any]]:
        """
        Get cached recommendation results.
        
        Args:
            input_hash: Hash of input data
            preferences_hash: Optional hash of user preferences
            
        Returns:
            Cached recommendation results or None if not found
        """
        # Create composite key including preferences if provided
        key_parts = [input_hash]
        if preferences_hash:
            key_parts.append(preferences_hash)
        
        cache_key = self._generate_cache_key(self.PREFIX_RECOMMENDATIONS, *key_parts)
        
        with self.get_redis_client() as redis_client:
            if redis_client is None:
                return None
            
            try:
                cached_data = redis_client.get(cache_key)
                if cached_data:
                    logger.debug(f"Cache hit for recommendation results: {cache_key}")
                    cache_obj = self._deserialize_data(cached_data)
                    return cache_obj.get("results") if cache_obj else None
                else:
                    logger.debug(f"Cache miss for recommendation results: {cache_key}")
                    return None
            except Exception as e:
                logger.error(f"Failed to get cached recommendation results: {e}")
                return None
    
    # Search Results Caching Methods
    
    def cache_search_results(self, search_query_hash: str, results: List[Dict[str, Any]]) -> bool:
        """
        Cache search results for job requirements searches.
        
        Args:
            search_query_hash: Hash of search query
            results: Search results to cache
            
        Returns:
            True if cached successfully, False otherwise
        """
        cache_key = self._generate_cache_key(self.PREFIX_SEARCH, search_query_hash)
        
        with self.get_redis_client() as redis_client:
            if redis_client is None:
                return False
            
            try:
                cache_data = {
                    "results": results,
                    "cached_at": datetime.utcnow().isoformat(),
                    "results_count": len(results),
                    "cache_version": "1.0"
                }
                
                serialized_data = self._serialize_data(cache_data)
                redis_client.setex(cache_key, self.TTL_SEARCH_RESULTS, serialized_data)
                logger.debug(f"Cached search results: {cache_key} ({len(results)} results)")
                return True
            except Exception as e:
                logger.error(f"Failed to cache search results: {e}")
                return False
    
    def get_cached_search_results(self, search_query_hash: str) -> Optional[List[Dict[str, Any]]]:
        """
        Get cached search results.
        
        Args:
            search_query_hash: Hash of search query
            
        Returns:
            Cached search results or None if not found
        """
        cache_key = self._generate_cache_key(self.PREFIX_SEARCH, search_query_hash)
        
        with self.get_redis_client() as redis_client:
            if redis_client is None:
                return None
            
            try:
                cached_data = redis_client.get(cache_key)
                if cached_data:
                    logger.debug(f"Cache hit for search results: {cache_key}")
                    cache_obj = self._deserialize_data(cached_data)
                    return cache_obj.get("results") if cache_obj else None
                else:
                    logger.debug(f"Cache miss for search results: {cache_key}")
                    return None
            except Exception as e:
                logger.error(f"Failed to get cached search results: {e}")
                return None
    
    # Cache Management Methods
    
    def invalidate_company_cache(self, company_id: int) -> bool:
        """
        Invalidate cached company data.
        
        Args:
            company_id: Company ID to invalidate
            
        Returns:
            True if invalidated successfully, False otherwise
        """
        cache_key = self._generate_cache_key(self.PREFIX_COMPANY, company_id)
        
        with self.get_redis_client() as redis_client:
            if redis_client is None:
                return False
            
            try:
                deleted = redis_client.delete(cache_key)
                if deleted:
                    logger.info(f"Invalidated company cache: {cache_key}")
                return bool(deleted)
            except Exception as e:
                logger.error(f"Failed to invalidate company cache: {e}")
                return False
    
    def invalidate_pattern(self, pattern: str) -> int:
        """
        Invalidate all cache keys matching a pattern.
        
        Args:
            pattern: Redis key pattern (e.g., "recommendations:*")
            
        Returns:
            Number of keys deleted
        """
        with self.get_redis_client() as redis_client:
            if redis_client is None:
                return 0
            
            try:
                keys = redis_client.keys(pattern)
                if keys:
                    deleted = redis_client.delete(*keys)
                    logger.info(f"Invalidated {deleted} cache keys matching pattern: {pattern}")
                    return deleted
                return 0
            except Exception as e:
                logger.error(f"Failed to invalidate cache pattern {pattern}: {e}")
                return 0
    
    def get_cache_stats(self) -> Dict[str, Any]:
        """
        Get cache statistics and health information.
        
        Returns:
            Dictionary with cache statistics
        """
        with self.get_redis_client() as redis_client:
            if redis_client is None:
                return {"status": "unavailable", "error": "Redis client not available"}
            
            try:
                info = redis_client.info()
                
                # Get key counts by prefix
                key_counts = {}
                for prefix in [self.PREFIX_API_KEY, self.PREFIX_COMPANY, 
                              self.PREFIX_RECOMMENDATIONS, self.PREFIX_SEARCH]:
                    keys = redis_client.keys(f"{prefix}:*")
                    key_counts[prefix] = len(keys)
                
                return {
                    "status": "healthy",
                    "redis_version": info.get("redis_version"),
                    "connected_clients": info.get("connected_clients"),
                    "used_memory_human": info.get("used_memory_human"),
                    "keyspace_hits": info.get("keyspace_hits", 0),
                    "keyspace_misses": info.get("keyspace_misses", 0),
                    "key_counts": key_counts,
                    "pool_size": self.redis_pool.connection_kwargs.get("max_connections") if self.redis_pool else 0
                }
            except Exception as e:
                logger.error(f"Failed to get cache stats: {e}")
                return {"status": "error", "error": str(e)}
    
    def health_check(self) -> bool:
        """
        Perform a health check on the cache service.
        
        Returns:
            True if healthy, False otherwise
        """
        with self.get_redis_client() as redis_client:
            if redis_client is None:
                return False
            
            try:
                # Simple ping test
                redis_client.ping()
                return True
            except Exception as e:
                logger.error(f"Cache health check failed: {e}")
                return False

# Global cache service instance
cache_service = CacheService()