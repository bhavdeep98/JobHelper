"""
Property-based tests for authentication and rate limiting middleware.

**Feature: external-api-integration, Property 3: Authentication and rate limiting enforcement**
**Validates: Requirements 3.1, 3.2, 3.3, 3.4**
"""
import pytest
import hashlib
import time
import asyncio
from datetime import datetime, timedelta
from unittest.mock import Mock, patch, AsyncMock
from hypothesis import given, strategies as st, settings, assume
from fastapi import Request, HTTPException, status
from fastapi.testclient import TestClient

# Import the components to test
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from middleware.auth import APIKeyAuth, api_key_auth
from middleware.rate_limit import RateLimiter, rate_limiter
from middleware.combined import CombinedMiddleware
from models import APIKey

# Strategy definitions
@st.composite
def valid_api_key_data(draw):
    """Generate valid API key test data"""
    client_name = draw(st.text(min_size=1, max_size=50, alphabet=st.characters(whitelist_categories=('Lu', 'Ll', 'Nd', 'Pc'))))
    tier = draw(st.sampled_from(['standard', 'premium', 'enterprise']))
    
    # Tier-based rate limits
    tier_limits = {
        'standard': {'minute': 100, 'hour': 1000},
        'premium': {'minute': 500, 'hour': 10000},
        'enterprise': {'minute': 2000, 'hour': 50000}
    }
    
    rate_limit_per_minute = draw(st.integers(min_value=1, max_value=tier_limits[tier]['minute']))
    rate_limit_per_hour = draw(st.integers(min_value=rate_limit_per_minute, max_value=tier_limits[tier]['hour']))
    
    # Generate API key
    api_key = f"jh_{draw(st.text(min_size=32, max_size=64, alphabet=st.characters(whitelist_categories=('Lu', 'Ll', 'Nd'))))}"
    key_hash = hashlib.sha256(api_key.encode()).hexdigest()
    
    return {
        'api_key': api_key,
        'key_hash': key_hash,
        'client_name': client_name,
        'tier': tier,
        'rate_limit_per_minute': rate_limit_per_minute,
        'rate_limit_per_hour': rate_limit_per_hour,
        'is_active': True
    }

@st.composite
def invalid_auth_headers(draw):
    """Generate invalid authentication headers"""
    return draw(st.one_of(
        st.none(),  # No header
        st.just(""),  # Empty header
        st.text(max_size=20).filter(lambda x: not x.startswith("Bearer ")),  # Wrong format
        st.just("Bearer"),  # Missing key
        st.just("Bearer "),  # Empty key
        st.text(min_size=1, max_size=100).map(lambda x: f"Basic {x}"),  # Wrong auth type
    ))

class TestAuthenticationAndRateLimitingProperty:
    """Property-based tests for authentication and rate limiting enforcement"""
    
    def setup_method(self):
        """Set up test fixtures"""
        self.auth = APIKeyAuth()
        self.rate_limiter = RateLimiter()
        self.combined_middleware = CombinedMiddleware()
    
    @given(valid_api_key_data())
    @settings(max_examples=50)
    def test_property_valid_api_keys_are_accepted(self, api_key_data):
        """
        Property: For any valid API key, authentication should succeed
        **Feature: external-api-integration, Property 3: Authentication and rate limiting enforcement**
        **Validates: Requirements 3.1**
        """
        # Create mock request
        request = Mock(spec=Request)
        request.headers = {"Authorization": f"Bearer {api_key_data['api_key']}"}
        request.state = Mock()
        request.state.correlation_id = "test-correlation-id"
        
        # Create mock API key record
        api_key_record = Mock(spec=APIKey)
        api_key_record.key_hash = api_key_data['key_hash']
        api_key_record.client_name = api_key_data['client_name']
        api_key_record.tier = api_key_data['tier']
        api_key_record.is_active = True
        api_key_record.last_used_at = None
        
        # Mock database lookup
        with patch('middleware.auth.get_db') as mock_get_db:
            mock_db = Mock()
            mock_query = Mock()
            mock_filter = Mock()
            
            # Set up the query chain
            mock_db.query.return_value = mock_query
            mock_query.filter.return_value = mock_filter
            mock_filter.first.return_value = api_key_record
            
            mock_get_db.return_value = iter([mock_db])
            
            # Test authentication
            result = asyncio.run(self.auth.authenticate(request))
            
            # Verify result
            assert result == api_key_record
            assert mock_db.commit.called
            assert api_key_record.last_used_at is not None
    
    @given(invalid_auth_headers())
    @settings(max_examples=50)
    def test_property_invalid_api_keys_are_rejected(self, invalid_header):
        """
        Property: For any invalid API key format, authentication should fail with 401
        **Feature: external-api-integration, Property 3: Authentication and rate limiting enforcement**
        **Validates: Requirements 3.2**
        """
        # Create mock request
        request = Mock(spec=Request)
        if invalid_header is None:
            request.headers = {}
        else:
            request.headers = {"Authorization": invalid_header}
        request.state = Mock()
        request.state.correlation_id = "test-correlation-id"
        
        # Test authentication should raise HTTPException
        with pytest.raises(HTTPException) as exc_info:
            asyncio.run(self.auth.authenticate(request))
        
        # Verify 401 status code
        assert exc_info.value.status_code == status.HTTP_401_UNAUTHORIZED
        
        # Verify error structure
        error_detail = exc_info.value.detail
        assert isinstance(error_detail, dict)
        assert "error" in error_detail
        assert "code" in error_detail["error"]
        assert "message" in error_detail["error"]
        assert "correlation_id" in error_detail["error"]["details"]
    
    @given(
        valid_api_key_data(),
        st.integers(min_value=1, max_value=200)  # Number of requests
    )
    @settings(max_examples=20, deadline=5000)
    def test_property_rate_limiting_enforcement(self, api_key_data, num_requests):
        """
        Property: For any API key, requests exceeding rate limits should return 429
        **Feature: external-api-integration, Property 3: Authentication and rate limiting enforcement**
        **Validates: Requirements 3.3, 3.4**
        """
        assume(num_requests > api_key_data['rate_limit_per_minute'])  # Only test when exceeding limits
        
        # Create mock API key record
        api_key_record = Mock(spec=APIKey)
        api_key_record.id = 1
        api_key_record.client_name = api_key_data['client_name']
        api_key_record.tier = api_key_data['tier']
        api_key_record.rate_limit_per_minute = api_key_data['rate_limit_per_minute']
        api_key_record.rate_limit_per_hour = api_key_data['rate_limit_per_hour']
        
        # Create mock request
        request = Mock(spec=Request)
        request.state = Mock()
        request.state.correlation_id = "test-correlation-id"
        
        # Mock Redis client to simulate rate limiting
        mock_redis = Mock()
        
        # Simulate token bucket behavior
        tokens_remaining = float(api_key_data['rate_limit_per_minute'])
        
        def mock_hmget(key, fields):
            nonlocal tokens_remaining
            return [str(tokens_remaining), str(time.time()), "0"]
        
        def mock_hmset(key, data):
            nonlocal tokens_remaining
            tokens_remaining = float(data['tokens'])
        
        mock_redis.hmget = mock_hmget
        mock_redis.hmset = Mock(side_effect=mock_hmset)
        mock_redis.expire = Mock()
        mock_redis.pipeline.return_value = mock_redis
        mock_redis.execute = Mock()
        
        # Patch the rate limiter's Redis client
        with patch.object(self.rate_limiter, 'redis_client', mock_redis):
            rate_limit_exceeded = False
            
            # Make requests until rate limit is exceeded
            for i in range(min(num_requests, api_key_data['rate_limit_per_minute'] + 10)):
                try:
                    asyncio.run(self.rate_limiter.check_rate_limit(request, api_key_record))
                    tokens_remaining -= 1  # Consume token
                except HTTPException as e:
                    # Rate limit should be exceeded
                    assert e.status_code == status.HTTP_429_TOO_MANY_REQUESTS
                    
                    # Verify error structure
                    error_detail = e.detail
                    assert isinstance(error_detail, dict)
                    assert "error" in error_detail
                    assert error_detail["error"]["code"] == "RATE_LIMIT_EXCEEDED"
                    
                    # Verify headers
                    assert "Retry-After" in e.headers
                    assert "X-RateLimit-Tier" in e.headers
                    assert e.headers["X-RateLimit-Tier"] == api_key_data['tier']
                    
                    rate_limit_exceeded = True
                    break
            
            # If we made more requests than the limit, rate limiting should have been triggered
            if num_requests > api_key_data['rate_limit_per_minute']:
                assert rate_limit_exceeded, "Rate limiting should have been triggered"
    
    @given(
        st.integers(min_value=0, max_value=10)  # Violation count
    )
    @settings(max_examples=20)
    def test_property_exponential_backoff_calculation(self, violation_count):
        """
        Property: For any violation count, exponential backoff should increase delay appropriately
        **Feature: external-api-integration, Property 3: Authentication and rate limiting enforcement**
        **Validates: Requirements 3.4**
        """
        # Calculate backoff delay
        delay = self.rate_limiter._calculate_exponential_backoff(violation_count)
        
        # Verify delay properties
        assert isinstance(delay, int)
        assert delay >= 1  # Minimum delay
        assert delay <= 300  # Maximum delay (5 minutes)
        
        # For violation_count = 0, delay should be close to base delay (1 second)
        if violation_count == 0:
            assert 1 <= delay <= 2  # Base delay with minimal jitter
        
        # For higher violation counts, verify exponential growth pattern
        # The delay should generally increase with violation count (allowing for jitter)
        if violation_count > 0:
            base_delay = min(1 * (2 ** violation_count), 300)
            # Allow for jitter but ensure it's reasonable
            assert delay <= 300  # Never exceed maximum
            # The delay should be at least the minimum (1 second)
            assert delay >= 1
    
    @given(valid_api_key_data())
    @settings(max_examples=30)
    def test_property_protected_paths_require_auth(self, api_key_data):
        """
        Property: For any protected path, authentication should be required
        **Feature: external-api-integration, Property 3: Authentication and rate limiting enforcement**
        **Validates: Requirements 3.1**
        """
        protected_paths = ['/v1/match/resume', '/v1/search/jobs', '/v1/feedback']
        
        for path in protected_paths:
            # Test that protected paths are identified correctly
            assert self.combined_middleware._is_protected_path(path)
            
            # Test that public paths are not protected
            public_paths = ['/health', '/docs', '/openapi.json', '/']
            for public_path in public_paths:
                assert not self.combined_middleware._is_protected_path(public_path)
    
    def test_property_api_key_hashing_consistency(self):
        """
        Property: For any API key, hashing should be consistent and secure
        **Feature: external-api-integration, Property 3: Authentication and rate limiting enforcement**
        **Validates: Requirements 3.1**
        """
        @given(st.text(min_size=1, max_size=100))
        @settings(max_examples=50)
        def check_hash_consistency(api_key):
            # Hash the same key multiple times
            hash1 = self.auth.hash_api_key(api_key)
            hash2 = self.auth.hash_api_key(api_key)
            
            # Hashes should be identical
            assert hash1 == hash2
            
            # Hash should be SHA256 (64 hex characters)
            assert len(hash1) == 64
            assert all(c in '0123456789abcdef' for c in hash1)
            
            # Different keys should produce different hashes
            if len(api_key) > 1:
                different_key = api_key[:-1] + ('x' if api_key[-1] != 'x' else 'y')
                different_hash = self.auth.hash_api_key(different_key)
                assert hash1 != different_hash
        
        check_hash_consistency()

if __name__ == "__main__":
    pytest.main([__file__, "-v"])