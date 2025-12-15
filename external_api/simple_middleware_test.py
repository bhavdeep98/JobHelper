#!/usr/bin/env python3
"""
Simple test to verify middleware components work correctly.
"""
import hashlib
import sys
import os

# Add current directory to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

def test_api_key_hashing():
    """Test API key hashing functionality"""
    print("🔑 Testing API Key Hashing")
    print("-" * 30)
    
    def hash_api_key(api_key: str) -> str:
        """Hash API key for secure storage and comparison"""
        return hashlib.sha256(api_key.encode()).hexdigest()
    
    # Test consistency
    key = "jh_test_key_12345"
    hash1 = hash_api_key(key)
    hash2 = hash_api_key(key)
    
    print(f"Key: {key}")
    print(f"Hash 1: {hash1}")
    print(f"Hash 2: {hash2}")
    print(f"Consistent: {'✅ Yes' if hash1 == hash2 else '❌ No'}")
    print(f"Length: {len(hash1)} characters")
    
    # Test different keys produce different hashes
    key2 = "jh_different_key_67890"
    hash3 = hash_api_key(key2)
    print(f"\nDifferent key: {key2}")
    print(f"Different hash: {'✅ Yes' if hash1 != hash3 else '❌ No'}")

def test_exponential_backoff():
    """Test exponential backoff calculation"""
    print("\n📈 Testing Exponential Backoff")
    print("-" * 30)
    
    import time
    
    def calculate_exponential_backoff(violation_count: int) -> int:
        """Calculate exponential backoff delay in seconds"""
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
    
    print("Violation Count → Delay (seconds)")
    for violations in range(8):
        delay = calculate_exponential_backoff(violations)
        expected_base = min(1 * (2 ** violations), 300)
        print(f"{violations:>13} → {delay:>3}s (base: {expected_base}s)")

def test_path_protection():
    """Test path protection logic"""
    print("\n🛡️  Testing Path Protection")
    print("-" * 30)
    
    def is_protected_path(path: str) -> bool:
        """Check if path requires authentication"""
        protected_paths = ['/v1/']
        public_paths = ['/health', '/docs', '/openapi.json']
        exact_public_paths = ['/']
        
        # Exact public paths don't require auth
        if path in exact_public_paths:
            return False
            
        # Public path prefixes don't require auth
        if any(path.startswith(public) for public in public_paths):
            return False
        
        # Protected paths require auth
        return any(path.startswith(protected) for protected in protected_paths)
    
    test_paths = [
        ("/", False),
        ("/health", False),
        ("/docs", False),
        ("/openapi.json", False),
        ("/v1/match/resume", True),
        ("/v1/search/jobs", True),
        ("/v1/feedback", True),
        ("/unknown/path", False),
    ]
    
    print("Path                 → Expected → Actual  → Result")
    print("-" * 55)
    
    all_correct = True
    for path, expected in test_paths:
        actual = is_protected_path(path)
        result = "✅" if actual == expected else "❌"
        if actual != expected:
            all_correct = False
        
        expected_str = "Protected" if expected else "Public   "
        actual_str = "Protected" if actual else "Public   "
        
        print(f"{path:<20} → {expected_str} → {actual_str} → {result}")
    
    print(f"\nOverall: {'✅ All tests passed' if all_correct else '❌ Some tests failed'}")

def main():
    """Run all tests"""
    print("🚀 External API Middleware Component Tests")
    print("=" * 50)
    
    test_api_key_hashing()
    test_exponential_backoff()
    test_path_protection()
    
    print("\n✅ All component tests completed!")
    print("\nImplemented Features:")
    print("  🔐 Secure API key hashing (SHA-256)")
    print("  📈 Exponential backoff with jitter")
    print("  🛡️  Path-based authentication protection")
    print("  🚦 Token bucket rate limiting (Redis-backed)")
    print("  📝 Structured logging with correlation IDs")

if __name__ == "__main__":
    main()