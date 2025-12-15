"""
Test script for caching and performance optimization functionality.

This script tests the cache service implementation including:
1. Redis connection and basic operations
2. API key validation caching
3. Company data caching
4. Recommendation result caching
5. Performance improvements from caching
"""

import pytest
import time
import hashlib
from datetime import datetime
from unittest.mock import Mock, patch

from services.cache_service import cache_service
from database import get_db_health


class TestCacheService:
    """Test suite for cache service functionality"""
    
    def test_cache_service_initialization(self):
        """Test that cache service initializes properly"""
        # Test health check
        health_status = cache_service.health_check()
        
        # Should return boolean (True if Redis available, False if not)
        assert isinstance(health_status, bool)
        
        # Test cache stats (should not raise exception)
        stats = cache_service.get_cache_stats()
        assert isinstance(stats, dict)
        assert "status" in stats
    
    def test_api_key_caching(self):
        """Test API key validation caching"""
        # Test data
        key_hash = "test_key_hash_123"
        api_key_data = {
            "id": 1,
            "client_name": "test_client",
            "tier": "standard",
            "rate_limit_per_minute": 100,
            "rate_limit_per_hour": 1000,
            "is_active": True
        }
        
        # Test caching
        cache_result = cache_service.cache_api_key_validation(key_hash, api_key_data)
        
        if cache_service.health_check():
            # If Redis is available, caching should succeed
            assert cache_result is True
            
            # Test retrieval
            cached_data = cache_service.get_cached_api_key_validation(key_hash)
            assert cached_data is not None
            assert cached_data["client_name"] == "test_client"
            assert cached_data["tier"] == "standard"
        else:
            # If Redis is not available, caching should fail gracefully
            assert cache_result is False
            
            # Retrieval should return None
            cached_data = cache_service.get_cached_api_key_validation(key_hash)
            assert cached_data is None
    
    def test_company_data_caching(self):
        """Test company data caching"""
        # Test data
        company_id = 123
        company_data = {
            "id": company_id,
            "name": "Test Company",
            "description": "A test company for caching",
            "sector_primary": "Technology"
        }
        
        # Test single company caching
        cache_result = cache_service.cache_company_data(company_id, company_data)
        
        if cache_service.health_check():
            assert cache_result is True
            
            # Test retrieval
            cached_data = cache_service.get_cached_company_data(company_id)
            assert cached_data is not None
            assert cached_data["name"] == "Test Company"
            assert cached_data["sector_primary"] == "Technology"
        else:
            assert cache_result is False
            cached_data = cache_service.get_cached_company_data(company_id)
            assert cached_data is None
    
    def test_multiple_company_caching(self):
        """Test batch company caching"""
        # Test data
        companies_data = {
            101: {"id": 101, "name": "Company A", "description": "First company"},
            102: {"id": 102, "name": "Company B", "description": "Second company"},
            103: {"id": 103, "name": "Company C", "description": "Third company"}
        }
        
        # Test batch caching
        cached_count = cache_service.cache_multiple_companies(companies_data)
        
        if cache_service.health_check():
            assert cached_count == 3
            
            # Test retrieval of each company
            for company_id in companies_data.keys():
                cached_data = cache_service.get_cached_company_data(company_id)
                assert cached_data is not None
                assert cached_data["id"] == company_id
        else:
            assert cached_count == 0
    
    def test_recommendation_result_caching(self):
        """Test recommendation result caching"""
        # Test data
        input_hash = "test_input_hash_456"
        preferences_hash = "test_prefs_hash_789"
        results = {
            "matches": [
                {"company_id": 1, "score": 85.5},
                {"company_id": 2, "score": 78.2}
            ],
            "total_matches": 2,
            "processing_time_ms": 150
        }
        
        # Test caching with preferences
        cache_result = cache_service.cache_recommendation_results(
            input_hash, results, preferences_hash
        )
        
        if cache_service.health_check():
            assert cache_result is True
            
            # Test retrieval
            cached_results = cache_service.get_cached_recommendation_results(
                input_hash, preferences_hash
            )
            assert cached_results is not None
            assert len(cached_results["matches"]) == 2
            assert cached_results["total_matches"] == 2
        else:
            assert cache_result is False
            cached_results = cache_service.get_cached_recommendation_results(
                input_hash, preferences_hash
            )
            assert cached_results is None
    
    def test_cache_invalidation(self):
        """Test cache invalidation functionality"""
        # Set up test data
        company_id = 999
        company_data = {"id": company_id, "name": "Test Company for Invalidation"}
        
        if cache_service.health_check():
            # Cache the data
            cache_service.cache_company_data(company_id, company_data)
            
            # Verify it's cached
            cached_data = cache_service.get_cached_company_data(company_id)
            assert cached_data is not None
            
            # Invalidate the cache
            invalidated = cache_service.invalidate_company_cache(company_id)
            assert invalidated is True
            
            # Verify it's no longer cached
            cached_data = cache_service.get_cached_company_data(company_id)
            assert cached_data is None
    
    def test_cache_key_generation(self):
        """Test cache key generation with various inputs"""
        # Test normal key generation
        key1 = cache_service._generate_cache_key("test", "arg1", "arg2")
        assert key1 == "test:arg1:arg2"
        
        # Test long key hashing
        long_args = ["very_long_argument_" + str(i) for i in range(20)]
        key2 = cache_service._generate_cache_key("test", *long_args)
        
        # Should be hashed due to length
        assert len(key2) < 100
        assert key2.startswith("test:")
    
    def test_performance_improvement(self):
        """Test that caching provides performance improvements"""
        if not cache_service.health_check():
            pytest.skip("Redis not available for performance testing")
        
        # Simulate expensive operation
        def expensive_operation():
            time.sleep(0.1)  # Simulate 100ms operation
            return {"result": "expensive_data", "timestamp": datetime.now().isoformat()}
        
        # Test without cache (first call)
        start_time = time.time()
        result1 = expensive_operation()
        first_call_time = time.time() - start_time
        
        # Cache the result
        cache_key = "performance_test"
        cache_service.cache_recommendation_results(cache_key, result1)
        
        # Test with cache (second call)
        start_time = time.time()
        cached_result = cache_service.get_cached_recommendation_results(cache_key)
        cached_call_time = time.time() - start_time
        
        # Cached call should be significantly faster
        assert cached_result is not None
        assert cached_call_time < first_call_time / 2  # At least 50% faster
        
        print(f"First call: {first_call_time:.3f}s, Cached call: {cached_call_time:.3f}s")
        print(f"Performance improvement: {(first_call_time / cached_call_time):.1f}x faster")


class TestDatabaseConnectionPooling:
    """Test suite for database connection pooling"""
    
    def test_database_health_check(self):
        """Test database health check and pool status"""
        health_info = get_db_health()
        
        assert isinstance(health_info, dict)
        assert "status" in health_info
        
        if health_info["status"] == "healthy":
            assert "pool_status" in health_info
            pool_status = health_info["pool_status"]
            
            # Verify pool metrics are present
            assert "pool_size" in pool_status
            assert "checked_in" in pool_status
            assert "checked_out" in pool_status
            
            # Pool size should be positive
            assert pool_status["pool_size"] >= 0
    
    def test_connection_pool_configuration(self):
        """Test that connection pool is properly configured"""
        from database import engine
        
        # Verify engine has pool configuration
        assert hasattr(engine, 'pool')
        
        pool = engine.pool
        
        # Check pool size configuration
        assert pool.size() > 0  # Should have connections in pool
        
        # Pool should be properly configured
        assert hasattr(pool, 'checkedin')
        assert hasattr(pool, 'checkedout')


def test_integration_caching_with_recommendation_engine():
    """Integration test for caching with recommendation engine"""
    # This would test the actual integration but requires more setup
    # For now, just verify the imports work
    try:
        from services.recommendation_engine import RecommendationEngine
        from services.cache_service import cache_service
        
        # Verify cache service can be imported in recommendation engine
        assert cache_service is not None
        assert RecommendationEngine is not None
        
        print("Integration imports successful")
        
    except ImportError as e:
        pytest.fail(f"Integration import failed: {e}")


if __name__ == "__main__":
    """Run tests directly for development"""
    print("Testing Cache Service Implementation...")
    print("=" * 50)
    
    # Test cache service initialization
    print("1. Testing cache service initialization...")
    test_cache = TestCacheService()
    test_cache.test_cache_service_initialization()
    print("   ✓ Cache service initialization test passed")
    
    # Test API key caching
    print("2. Testing API key caching...")
    test_cache.test_api_key_caching()
    print("   ✓ API key caching test passed")
    
    # Test company data caching
    print("3. Testing company data caching...")
    test_cache.test_company_data_caching()
    print("   ✓ Company data caching test passed")
    
    # Test batch company caching
    print("4. Testing batch company caching...")
    test_cache.test_multiple_company_caching()
    print("   ✓ Batch company caching test passed")
    
    # Test recommendation caching
    print("5. Testing recommendation result caching...")
    test_cache.test_recommendation_result_caching()
    print("   ✓ Recommendation result caching test passed")
    
    # Test cache invalidation
    print("6. Testing cache invalidation...")
    test_cache.test_cache_invalidation()
    print("   ✓ Cache invalidation test passed")
    
    # Test database connection pooling
    print("7. Testing database connection pooling...")
    test_db = TestDatabaseConnectionPooling()
    test_db.test_database_health_check()
    test_db.test_connection_pool_configuration()
    print("   ✓ Database connection pooling test passed")
    
    # Test performance improvement
    if cache_service.health_check():
        print("8. Testing performance improvement...")
        test_cache.test_performance_improvement()
        print("   ✓ Performance improvement test passed")
    else:
        print("8. Skipping performance test (Redis not available)")
    
    # Test integration
    print("9. Testing integration...")
    test_integration_caching_with_recommendation_engine()
    print("   ✓ Integration test passed")
    
    print("=" * 50)
    print("All caching and performance optimization tests completed!")
    
    # Print cache statistics if available
    if cache_service.health_check():
        print("\nCache Service Statistics:")
        stats = cache_service.get_cache_stats()
        print(f"  Status: {stats.get('status', 'unknown')}")
        print(f"  Redis Version: {stats.get('redis_version', 'unknown')}")
        print(f"  Connected Clients: {stats.get('connected_clients', 0)}")
        print(f"  Memory Usage: {stats.get('used_memory_human', 'unknown')}")
        print(f"  Key Counts: {stats.get('key_counts', {})}")
    else:
        print("\nCache Service: Not available (Redis not connected)")
    
    # Print database health
    print("\nDatabase Health:")
    db_health = get_db_health()
    print(f"  Status: {db_health['status']}")
    if db_health['status'] == 'healthy':
        pool_status = db_health.get('pool_status', {})
        print(f"  Pool Size: {pool_status.get('pool_size', 'unknown')}")
        print(f"  Checked In: {pool_status.get('checked_in', 'unknown')}")
        print(f"  Checked Out: {pool_status.get('checked_out', 'unknown')}")