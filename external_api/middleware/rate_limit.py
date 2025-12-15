"""
Rate limiting middleware using Redis with token bucket algorithm.
"""
import redis
import time
import math
import logging
from typing import Tuple, Optional
from fastapi import Request, HTTPException, status
from datetime import datetime, timedelta

from config import settings
from models import APIKey

logger = logging.getLogger(__name__)

class RateLimiter:
    """Token bucket rate limiter using Redis for distributed rate limiting"""
    
    def __init__(self):
        """Initialize Redis connection for rate limiting"""
        try:
            self.redis_client = redis.from_url(
                settings.REDIS_URL,
                decode_responses=True,
                socket_connect_timeout=5,
                socket_timeout=5,
                retry_on_timeout=True
            )
            # Test connection
            self.redis_client.ping()
            logger.info("Redis connection established for rate limiting")
        except Exception as e:
            logger.error(f"Failed to connect to Redis: {e}")
            self.redis_client = None
    
    def _get_bucket_key(self, api_key_id: int, window: str) -> str:
        """Generate Redis key for rate limit bucket"""
        return f"rate_limit:{api_key_id}:{window}"
    
    def _calculate_exponential_backoff(self, violation_count: int) -> int:
        """
        Calculate exponential backoff delay in seconds
        
        Args:
            violation_count: Number of consecutive rate limit violations
            
        Returns:
            Delay in seconds (max 300 seconds = 5 minutes)
        """
        base_delay = 1  # 1 second base delay
        max_delay = 300  # 5 minutes maximum
        
        # Calculate exponential delay without jitter first
        exponential_delay = min(base_delay * (2 ** violation_count), max_delay)
        
        # Add jitter (±25%) to prevent thundering herd, but ensure we stay within bounds
        jitter_range = min(exponential_delay * 0.25, (max_delay - exponential_delay))
        jitter_offset = (hash(str(time.time())) % 1000) / 1000 * 2 - 1  # -1 to 1
        
        # Apply jitter but clamp to valid range
        delay_with_jitter = exponential_delay + (jitter_range * jitter_offset)
        
        # Ensure delay is within bounds [1, max_delay]
        return max(1, min(int(delay_with_jitter), max_delay))
    
    def _check_token_bucket(self, api_key_record: APIKey, window: str, limit: int, window_seconds: int) -> Tuple[bool, int, int]:
        """
        Check token bucket for rate limiting
        
        Args:
            api_key_record: API key database record
            window: Time window identifier ('minute' or 'hour')
            limit: Request limit for the window
            window_seconds: Window duration in seconds
            
        Returns:
            Tuple of (allowed, remaining_tokens, reset_time)
        """
        if not self.redis_client:
            # If Redis is unavailable, allow requests but log warning
            logger.warning("Redis unavailable, rate limiting disabled")
            return True, limit - 1, int(time.time() + window_seconds)
        
        bucket_key = self._get_bucket_key(api_key_record.id, window)
        current_time = time.time()
        
        try:
            # Use Redis pipeline for atomic operations
            pipe = self.redis_client.pipeline()
            
            # Get current bucket state
            bucket_data = self.redis_client.hmget(bucket_key, ['tokens', 'last_refill', 'violations'])
            
            tokens = float(bucket_data[0]) if bucket_data[0] else limit
            last_refill = float(bucket_data[1]) if bucket_data[1] else current_time
            violations = int(bucket_data[2]) if bucket_data[2] else 0
            
            # Calculate token refill
            time_passed = current_time - last_refill
            refill_rate = limit / window_seconds  # tokens per second
            tokens_to_add = time_passed * refill_rate
            
            # Refill tokens (cap at limit)
            tokens = min(limit, tokens + tokens_to_add)
            
            # Check if request can be allowed
            if tokens >= 1:
                # Allow request, consume token
                tokens -= 1
                allowed = True
                
                # Reset violation count on successful request
                violations = 0
                
                # Update bucket state
                pipe.hmset(bucket_key, {
                    'tokens': tokens,
                    'last_refill': current_time,
                    'violations': violations
                })
                pipe.expire(bucket_key, window_seconds * 2)  # TTL for cleanup
                pipe.execute()
                
                reset_time = int(current_time + ((limit - tokens) / refill_rate))
                return True, int(tokens), reset_time
                
            else:
                # Rate limit exceeded
                violations += 1
                allowed = False
                
                # Update violation count
                pipe.hmset(bucket_key, {
                    'tokens': tokens,
                    'last_refill': current_time,
                    'violations': violations
                })
                pipe.expire(bucket_key, window_seconds * 2)
                pipe.execute()
                
                reset_time = int(current_time + ((1 - tokens) / refill_rate))
                return False, 0, reset_time
                
        except Exception as e:
            logger.error(f"Redis error in rate limiting: {e}")
            # On Redis error, allow request but log issue
            return True, limit - 1, int(current_time + window_seconds)
    
    async def check_rate_limit(self, request: Request, api_key_record: APIKey) -> None:
        """
        Check rate limits for API key and raise HTTPException if exceeded
        
        Args:
            request: FastAPI request object
            api_key_record: Authenticated API key record
            
        Raises:
            HTTPException: If rate limit is exceeded
        """
        correlation_id = getattr(request.state, 'correlation_id', 'unknown')
        
        # Check minute-based rate limit
        minute_allowed, minute_remaining, minute_reset = self._check_token_bucket(
            api_key_record, 'minute', api_key_record.rate_limit_per_minute, 60
        )
        
        # Check hour-based rate limit
        hour_allowed, hour_remaining, hour_reset = self._check_token_bucket(
            api_key_record, 'hour', api_key_record.rate_limit_per_hour, 3600
        )
        
        # Store rate limit info in request state for response headers
        request.state.rate_limit_info = {
            'minute_remaining': minute_remaining,
            'minute_reset': minute_reset,
            'hour_remaining': hour_remaining,
            'hour_reset': hour_reset,
            'tier': api_key_record.tier
        }
        
        # Check if either limit is exceeded
        if not minute_allowed or not hour_allowed:
            # Get violation count for exponential backoff
            violation_key = f"violations:{api_key_record.id}"
            try:
                violation_count = int(self.redis_client.get(violation_key) or 0)
                violation_count += 1
                self.redis_client.setex(violation_key, 3600, violation_count)  # 1 hour TTL
            except:
                violation_count = 1
            
            # Calculate backoff delay
            backoff_delay = self._calculate_exponential_backoff(violation_count)
            
            # Determine which limit was exceeded
            limit_type = "minute" if not minute_allowed else "hour"
            reset_time = minute_reset if not minute_allowed else hour_reset
            
            logger.warning(
                f"Rate limit exceeded for client {api_key_record.client_name} "
                f"({limit_type} limit) - Violation #{violation_count} - "
                f"Correlation ID: {correlation_id}"
            )
            
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail={
                    "error": {
                        "code": "RATE_LIMIT_EXCEEDED",
                        "message": f"Rate limit exceeded for {limit_type} window",
                        "details": {
                            "limit_type": limit_type,
                            "retry_after": backoff_delay,
                            "reset_time": reset_time,
                            "tier": api_key_record.tier,
                            "violation_count": violation_count,
                            "correlation_id": correlation_id
                        }
                    }
                },
                headers={
                    "Retry-After": str(backoff_delay),
                    "X-RateLimit-Limit-Minute": str(api_key_record.rate_limit_per_minute),
                    "X-RateLimit-Limit-Hour": str(api_key_record.rate_limit_per_hour),
                    "X-RateLimit-Remaining-Minute": str(minute_remaining),
                    "X-RateLimit-Remaining-Hour": str(hour_remaining),
                    "X-RateLimit-Reset-Minute": str(minute_reset),
                    "X-RateLimit-Reset-Hour": str(hour_reset),
                    "X-RateLimit-Tier": api_key_record.tier
                }
            )
        
        logger.debug(
            f"Rate limit check passed for client {api_key_record.client_name} - "
            f"Minute: {minute_remaining}/{api_key_record.rate_limit_per_minute}, "
            f"Hour: {hour_remaining}/{api_key_record.rate_limit_per_hour} - "
            f"Correlation ID: {correlation_id}"
        )

# Global rate limiter instance
rate_limiter = RateLimiter()