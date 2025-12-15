#!/usr/bin/env python3
"""
Demo script to test the authentication and rate limiting middleware functionality.
"""
import asyncio
import hashlib
from unittest.mock import Mock
from middleware.auth import APIKeyAuth
from middleware.rate_limit import RateLimiter
from middleware.combined import CombinedMiddleware
from models import APIKey

async def demo_authentication():
    """Demonstrate authentication functionality"""
    print("🔐 Authentication Demo")
    print("=" * 50)
    
    auth = APIKeyAuth()
    
    # Test valid API key
    print("\n✅ Testing valid API key:")
    request = Mock()
    request.headers = {"Authorization": "Bearer jh_test_api_key_12345"}
    request.state = Mock()
    request.state.correlation_id = "demo-correlation-id"
    
    # Mock API key record
    api_key_record = Mock(spec=APIKey)
    api_key_record.key_hash = auth.hash_api_key("jh_test_api_key_12345")
    api_key_record.client_name = "Demo Client"
    api_key_record.tier = "standard"
    api_key_record.is_active = True
    api_key_record.last_used_at = None
    
    # Mock database
    from unittest.mock import patch
    with patch('middleware.auth.get_db') as mock_get_db:
        mock_db = Mock()
        mock_query = Mock()
        mock_filter = Mock()
        
        mock_db.query.return_value = mock_query
        mock_query.filter.return_value = mock_filter
        mock_filter.first.return_value = api_key_record
        
        mock_get_db.return_value = iter([mock_db])
        
        try:
            result = await auth.authenticate(request)
            print(f"   Client: {result.client_name}")
            print(f"   Tier: {result.tier}")
            print("   ✅ Authentication successful!")
        except Exception as e:
            print(f"   ❌ Authentication failed: {e}")
    
    # Test invalid API key
    print("\n❌ Testing invalid API key:")
    request.headers = {"Authorization": "Bearer invalid_key"}
    
    with patch('middleware.auth.get_db') as mock_get_db:
        mock_db = Mock()
        mock_query = Mock()
        mock_filter = Mock()
        
        mock_db.query.return_value = mock_query
        mock_query.filter.return_value = mock_filter
        mock_filter.first.return_value = None  # No API key found
        
        mock_get_db.return_value = iter([mock_db])
        
        try:
            result = await auth.authenticate(request)
            print("   ❌ Should have failed!")
        except Exception as e:
            print(f"   ✅ Correctly rejected: {type(e).__name__}")

def demo_rate_limiting():
    """Demonstrate rate limiting functionality"""
    print("\n🚦 Rate Limiting Demo")
    print("=" * 50)
    
    rate_limiter = RateLimiter()
    
    # Test exponential backoff calculation
    print("\n📈 Exponential backoff calculation:")
    for violations in range(6):
        delay = rate_limiter._calculate_exponential_backoff(violations)
        print(f"   Violations: {violations} → Delay: {delay}s")
    
    # Test path protection
    print("\n🛡️  Path protection:")
    middleware = CombinedMiddleware()
    
    test_paths = [
        "/",
        "/health",
        "/docs",
        "/v1/match/resume",
        "/v1/search/jobs",
        "/v1/feedback",
        "/unknown/path"
    ]
    
    for path in test_paths:
        is_protected = middleware._is_protected_path(path)
        status = "🔒 Protected" if is_protected else "🔓 Public"
        print(f"   {path:<20} → {status}")

def demo_api_key_hashing():
    """Demonstrate API key hashing"""
    print("\n🔑 API Key Hashing Demo")
    print("=" * 50)
    
    auth = APIKeyAuth()
    
    test_keys = [
        "jh_test_key_123",
        "jh_another_key_456",
        "jh_test_key_123"  # Duplicate to show consistency
    ]
    
    print("\n🔐 Hash consistency:")
    for key in test_keys:
        hash1 = auth.hash_api_key(key)
        hash2 = auth.hash_api_key(key)
        consistent = "✅" if hash1 == hash2 else "❌"
        print(f"   {key:<20} → {consistent} Consistent")
        print(f"   Hash: {hash1[:16]}...")

async def main():
    """Run all demos"""
    print("🚀 External API Middleware Demo")
    print("=" * 60)
    
    await demo_authentication()
    demo_rate_limiting()
    demo_api_key_hashing()
    
    print("\n✅ Demo completed successfully!")
    print("\nMiddleware Features Implemented:")
    print("  🔐 API Key Authentication")
    print("  🚦 Token Bucket Rate Limiting")
    print("  📈 Exponential Backoff")
    print("  🛡️  Path-based Protection")
    print("  📝 Structured Logging")
    print("  🔗 Request Correlation IDs")

if __name__ == "__main__":
    asyncio.run(main())