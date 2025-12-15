"""
Health check API endpoints for monitoring and status verification.

This module implements comprehensive health check endpoints that allow
monitoring systems and clients to verify the API's operational status.
"""

import logging
import os
import time
from typing import Dict, Any, Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session
from sqlalchemy import text
import redis.exceptions

from database import get_db
from models import APIKey
from services.graceful_degradation import get_degradation_service
from utils.error_handlers import error_handler
from config import settings

logger = logging.getLogger(__name__)

router = APIRouter(tags=["health"])


@router.get(
    "/health",
    summary="Basic health check",
    description="""
    Basic health check endpoint that returns the service status.
    
    This endpoint provides a quick way to verify that the API is running
    and responding to requests. It does not perform deep health checks
    of dependencies.
    
    **Use Cases:**
    - Load balancer health checks
    - Basic service monitoring
    - Quick availability verification
    
    **Response:**
    Always returns 200 OK if the service is running, with basic service information.
    """
)
async def basic_health_check() -> Dict[str, Any]:
    """
    Perform a basic health check of the API service.
    
    Returns:
        Dictionary with basic service status information
    """
    return {
        "status": "healthy",
        "service": "JobHelper External API",
        "version": "1.0.0",
        "timestamp": datetime.utcnow().isoformat(),
        "uptime_check": "ok"
    }


@router.get(
    "/health/detailed",
    summary="Detailed health check",
    description="""
    Comprehensive health check that verifies all system dependencies.
    
    This endpoint performs deep health checks of all critical system
    components including:
    - Database connectivity and query performance
    - Redis cache availability (if configured)
    - External service dependencies
    - System resource status
    
    **Use Cases:**
    - Comprehensive system monitoring
    - Deployment verification
    - Troubleshooting system issues
    - Dependency status verification
    
    **Response:**
    Returns 200 OK if all components are healthy, or 503 Service Unavailable
    if any critical component is unhealthy.
    """
)
async def detailed_health_check(
    request: Request,
    db: Session = Depends(get_db)
) -> Dict[str, Any]:
    """
    Perform a comprehensive health check of all system components.
    
    Args:
        db: Database session for connectivity testing
        
    Returns:
        Dictionary with detailed component status information
        
    Raises:
        HTTPException: 503 if any critical component is unhealthy
    """
    health_status = {
        "status": "healthy",
        "service": "JobHelper External API",
        "version": "1.0.0",
        "timestamp": datetime.utcnow().isoformat(),
        "components": {}
    }
    
    overall_healthy = True
    
    # Test database connectivity
    try:
        start_time = datetime.utcnow()
        
        # Test basic connectivity
        db.execute(text("SELECT 1"))
        
        # Test table access
        api_key_count = db.query(APIKey).count()
        
        db_response_time = (datetime.utcnow() - start_time).total_seconds() * 1000
        
        health_status["components"]["database"] = {
            "status": "healthy",
            "response_time_ms": round(db_response_time, 2),
            "api_keys_count": api_key_count,
            "last_check": datetime.utcnow().isoformat()
        }
        
        # Update monitoring service
        from services.monitoring_service import monitoring_service
        monitoring_service.update_service_health("database", "healthy", db_response_time)
        
        logger.info(f"Database health check passed in {db_response_time:.2f}ms")
        
    except Exception as e:
        logger.error(f"Database health check failed: {str(e)}", exc_info=True)
        health_status["components"]["database"] = {
            "status": "unhealthy",
            "error": str(e),
            "last_check": datetime.utcnow().isoformat()
        }
        
        # Update monitoring service
        from services.monitoring_service import monitoring_service
        monitoring_service.update_service_health("database", "unhealthy")
        
        overall_healthy = False
    
    # Test Redis connectivity and cache service
    try:
        from services.cache_service import cache_service
        
        start_time = datetime.utcnow()
        
        # Test cache service health
        cache_healthy = cache_service.health_check()
        
        if cache_healthy:
            # Get cache statistics
            cache_stats = cache_service.get_cache_stats()
            
            # Test basic cache operations
            test_key = "health_check_test"
            test_data = {"test": "value", "timestamp": datetime.utcnow().isoformat()}
            
            # Test caching and retrieval
            cache_success = cache_service.cache_api_key_validation(test_key, test_data)
            retrieved_data = cache_service.get_cached_api_key_validation(test_key)
            
            redis_response_time = (datetime.utcnow() - start_time).total_seconds() * 1000
            
            health_status["components"]["cache"] = {
                "status": "healthy",
                "response_time_ms": round(redis_response_time, 2),
                "cache_operations": "passed" if cache_success and retrieved_data else "failed",
                "redis_info": {
                    "version": cache_stats.get("redis_version"),
                    "connected_clients": cache_stats.get("connected_clients"),
                    "used_memory": cache_stats.get("used_memory_human"),
                    "keyspace_hits": cache_stats.get("keyspace_hits", 0),
                    "keyspace_misses": cache_stats.get("keyspace_misses", 0)
                },
                "key_counts": cache_stats.get("key_counts", {}),
                "last_check": datetime.utcnow().isoformat()
            }
            
            # Update monitoring service
            from services.monitoring_service import monitoring_service
            monitoring_service.update_service_health("cache", "healthy", redis_response_time)
            
            logger.info(f"Cache service health check passed in {redis_response_time:.2f}ms")
            
        else:
            health_status["components"]["cache"] = {
                "status": "unhealthy",
                "message": "Cache service health check failed",
                "last_check": datetime.utcnow().isoformat()
            }
            
            # Update monitoring service
            from services.monitoring_service import monitoring_service
            monitoring_service.update_service_health("cache", "unhealthy")
            
            # Cache is not critical for basic operation, so don't mark overall as unhealthy
            logger.warning("Cache service unhealthy but not marking overall service as unhealthy")
            
    except Exception as e:
        logger.error(f"Cache service health check failed: {str(e)}", exc_info=True)
        health_status["components"]["cache"] = {
            "status": "unhealthy",
            "error": str(e),
            "last_check": datetime.utcnow().isoformat()
        }
        
        # Update monitoring service
        from services.monitoring_service import monitoring_service
        monitoring_service.update_service_health("cache", "error")
        
        # Cache is not critical for basic operation, so don't mark overall as unhealthy
        logger.warning("Cache service unhealthy but not marking overall service as unhealthy")
    
    # Test recommendation engine components
    try:
        from services.recommendation_engine import RecommendationEngine
        
        # Test that we can import and initialize the engine
        # (without actually running expensive operations)
        health_status["components"]["recommendation_engine"] = {
            "status": "healthy",
            "model_version": RecommendationEngine.MODEL_VERSION,
            "last_check": datetime.utcnow().isoformat()
        }
        
        # Update monitoring service
        from services.monitoring_service import monitoring_service
        monitoring_service.update_service_health("recommendation_engine", "healthy")
        
        logger.info("Recommendation engine health check passed")
        
    except Exception as e:
        logger.error(f"Recommendation engine health check failed: {str(e)}", exc_info=True)
        health_status["components"]["recommendation_engine"] = {
            "status": "unhealthy",
            "error": str(e),
            "last_check": datetime.utcnow().isoformat()
        }
        
        # Update monitoring service
        from services.monitoring_service import monitoring_service
        monitoring_service.update_service_health("recommendation_engine", "error")
        
        overall_healthy = False
    
    # Test backend integration (optional)
    try:
        # Try to import backend models to verify integration
        import sys
        import os
        backend_path = os.path.join(os.path.dirname(__file__), '..', '..', 'backend')
        if backend_path in sys.path or os.path.exists(os.path.join(backend_path, 'models.py')):
            health_status["components"]["backend_integration"] = {
                "status": "available",
                "backend_path": backend_path,
                "last_check": datetime.utcnow().isoformat()
            }
        else:
            health_status["components"]["backend_integration"] = {
                "status": "not_available",
                "message": "Backend models not accessible",
                "last_check": datetime.utcnow().isoformat()
            }
            
    except Exception as e:
        logger.warning(f"Backend integration check failed: {str(e)}")
        health_status["components"]["backend_integration"] = {
            "status": "error",
            "error": str(e),
            "last_check": datetime.utcnow().isoformat()
        }
    
    # Get circuit breaker status
    health_status["circuit_breakers"] = {}
    for service_name, circuit_breaker in error_handler.circuit_breakers.items():
        health_status["circuit_breakers"][service_name] = {
            "state": circuit_breaker.state,
            "failure_count": circuit_breaker.failure_count,
            "last_failure_time": circuit_breaker.last_failure_time.isoformat() if circuit_breaker.last_failure_time else None,
            "can_execute": circuit_breaker.can_execute(),
            "retry_after_seconds": circuit_breaker.get_retry_after()
        }
        
        # If any circuit breaker is open, mark as degraded
        if circuit_breaker.state == "open":
            overall_healthy = False
    
    # Get degradation service status
    degradation_service = get_degradation_service()
    health_status["degradation_status"] = degradation_service.get_degradation_status()
    
    # If any services are disabled, mark as degraded
    if degradation_service.state.disabled_services:
        overall_healthy = False
    
    # Set overall status
    if not overall_healthy:
        health_status["status"] = "degraded"  # Changed from "unhealthy" to "degraded"
        
        # Log degraded status (warning instead of error)
        logger.warning(
            f"Detailed health check shows degraded status "
            f"(correlation_id: {getattr(request.state, 'correlation_id', 'unknown')})"
        )
        
        # Return 200 OK for degraded status (service still functional)
        # Only return 503 for truly unhealthy critical components
        critical_unhealthy = any(
            comp.get("status") == "unhealthy" 
            for comp in health_status["components"].values()
            if comp.get("critical", True)  # Assume components are critical unless specified
        )
        
        if critical_unhealthy:
            raise HTTPException(
                status_code=503,
                detail={
                    "error": {
                        "code": "SERVICE_UNHEALTHY",
                        "message": "One or more critical system components are unhealthy",
                        "details": health_status
                    }
                }
            )
    
    # Log successful health check
    logger.info(
        f"Detailed health check passed - all components healthy "
        f"(correlation_id: {getattr(request.state, 'correlation_id', 'unknown')})"
    )
    
    return health_status


@router.get(
    "/health/readiness",
    summary="Readiness check",
    description="""
    Readiness check endpoint for deployment and scaling decisions.
    
    This endpoint verifies that the service is ready to handle traffic
    by checking that all critical dependencies are available and
    the service can process requests.
    
    **Use Cases:**
    - Kubernetes readiness probes
    - Load balancer traffic routing decisions
    - Deployment verification
    - Auto-scaling triggers
    
    **Difference from /health:**
    - /health: Is the service running?
    - /health/readiness: Is the service ready to handle requests?
    """
)
async def readiness_check(
    request: Request,
    db: Session = Depends(get_db)
) -> Dict[str, Any]:
    """
    Check if the service is ready to handle requests.
    
    Args:
        db: Database session for connectivity testing
        
    Returns:
        Dictionary with readiness status
        
    Raises:
        HTTPException: 503 if service is not ready
    """
    try:
        # Test critical dependencies for readiness
        
        # Database must be accessible
        db.execute(text("SELECT 1"))
        
        # Must be able to query API keys (needed for authentication)
        db.query(APIKey).first()
        
        # Must be able to import recommendation engine
        from services.recommendation_engine import RecommendationEngine
        
        return {
            "status": "ready",
            "service": "JobHelper External API",
            "version": "1.0.0",
            "timestamp": datetime.utcnow().isoformat(),
            "message": "Service is ready to handle requests"
        }
        
    except Exception as e:
        logger.error(
            f"Readiness check failed: {str(e)} "
            f"(correlation_id: {getattr(request.state, 'correlation_id', 'unknown')})",
            exc_info=True
        )
        
        raise HTTPException(
            status_code=503,
            detail={
                "error": {
                    "code": "SERVICE_NOT_READY",
                    "message": "Service is not ready to handle requests",
                    "details": {
                        "error": str(e),
                        "correlation_id": getattr(request.state, 'correlation_id', 'unknown')
                    }
                }
            }
        )


@router.get(
    "/health/liveness",
    summary="Liveness check",
    description="""
    Liveness check endpoint for container orchestration.
    
    This endpoint provides a simple check to verify that the service
    process is alive and responding. It performs minimal checks to
    avoid false positives during high load or temporary issues.
    
    **Use Cases:**
    - Kubernetes liveness probes
    - Container restart decisions
    - Process monitoring
    - Basic availability checks
    
    **Characteristics:**
    - Very lightweight and fast
    - Minimal dependency checks
    - Should rarely fail unless process is truly dead
    """
)
async def liveness_check() -> Dict[str, Any]:
    """
    Check if the service process is alive and responding.
    
    Returns:
        Dictionary with liveness status
    """
    # Very basic check - if we can respond, we're alive
    return {
        "status": "alive",
        "service": "JobHelper External API",
        "version": "1.0.0",
        "timestamp": datetime.utcnow().isoformat(),
        "process_id": os.getpid() if 'os' in globals() else None
    }


@router.get(
    "/health/circuit-breakers",
    summary="Circuit breaker status",
    description="""
    Get detailed status of all circuit breakers in the system.
    
    Circuit breakers protect the system from cascading failures by
    temporarily disabling calls to failing services.
    """
)
async def circuit_breaker_status() -> Dict[str, Any]:
    """Get detailed circuit breaker status for all services"""
    circuit_breaker_status = {}
    
    for service_name, circuit_breaker in error_handler.circuit_breakers.items():
        circuit_breaker_status[service_name] = {
            "state": circuit_breaker.state,
            "failure_count": circuit_breaker.failure_count,
            "failure_threshold": circuit_breaker.failure_threshold,
            "recovery_timeout": circuit_breaker.recovery_timeout,
            "last_failure_time": circuit_breaker.last_failure_time.isoformat() if circuit_breaker.last_failure_time else None,
            "can_execute": circuit_breaker.can_execute(),
            "retry_after_seconds": circuit_breaker.get_retry_after(),
            "half_open_calls": circuit_breaker.half_open_calls,
            "half_open_max_calls": circuit_breaker.half_open_max_calls
        }
    
    return {
        "timestamp": datetime.utcnow().isoformat(),
        "circuit_breakers": circuit_breaker_status
    }


@router.get(
    "/health/degradation",
    summary="Degradation service status",
    description="""
    Get detailed status of the graceful degradation service.
    
    The degradation service manages fallback mechanisms when
    external services are unavailable.
    """
)
async def degradation_status() -> Dict[str, Any]:
    """Get detailed degradation service status"""
    degradation_service = get_degradation_service()
    
    return {
        "timestamp": datetime.utcnow().isoformat(),
        "degradation_status": degradation_service.get_degradation_status()
    }


@router.post(
    "/health/circuit-breakers/{service_name}/reset",
    summary="Reset circuit breaker",
    description="""
    Manually reset a specific circuit breaker.
    
    This endpoint allows operators to manually reset a circuit breaker
    after addressing the underlying issue with a service.
    """
)
async def reset_circuit_breaker(service_name: str) -> Dict[str, Any]:
    """Reset a specific circuit breaker for manual recovery"""
    if service_name not in error_handler.circuit_breakers:
        raise HTTPException(
            status_code=404,
            detail={
                "error": {
                    "code": "CIRCUIT_BREAKER_NOT_FOUND",
                    "message": f"Circuit breaker '{service_name}' not found",
                    "details": {
                        "available_services": list(error_handler.circuit_breakers.keys())
                    }
                }
            }
        )
    
    circuit_breaker = error_handler.circuit_breakers[service_name]
    circuit_breaker.failure_count = 0
    circuit_breaker.last_failure_time = None
    circuit_breaker.state = "closed"
    circuit_breaker.half_open_calls = 0
    
    logger.info(f"Circuit breaker for {service_name} manually reset")
    
    return {
        "message": f"Circuit breaker for {service_name} has been reset",
        "service": service_name,
        "new_state": circuit_breaker.state,
        "timestamp": datetime.utcnow().isoformat()
    }


@router.get(
    "/health/metrics",
    summary="API performance metrics",
    description="""
    Get comprehensive API performance metrics including response times,
    error rates, and endpoint-specific statistics.
    
    This endpoint provides real-time performance data for monitoring
    and alerting systems.
    """
)
async def api_performance_metrics() -> Dict[str, Any]:
    """Get comprehensive API performance metrics"""
    from middleware.logging import performance_metrics
    
    try:
        metrics = performance_metrics.get_metrics()
        
        # Add additional system metrics
        metrics['system_info'] = {
            "service": "JobHelper External API",
            "version": "1.0.0",
            "metrics_window_size": performance_metrics.window_size
        }
        
        return metrics
        
    except Exception as e:
        logger.error(f"Failed to retrieve performance metrics: {e}", exc_info=True)
        return {
            "error": "Failed to retrieve performance metrics",
            "message": str(e),
            "timestamp": datetime.utcnow().isoformat()
        }


@router.post(
    "/health/metrics/reset",
    summary="Reset performance metrics",
    description="""
    Reset all performance metrics counters.
    
    This endpoint allows operators to clear performance metrics
    for testing or after resolving performance issues.
    """
)
async def reset_performance_metrics() -> Dict[str, Any]:
    """Reset all performance metrics"""
    from middleware.logging import performance_metrics
    
    try:
        performance_metrics.reset_metrics()
        
        logger.info("Performance metrics reset manually")
        
        return {
            "message": "Performance metrics have been reset",
            "timestamp": datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Failed to reset performance metrics: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail={
                "error": {
                    "code": "METRICS_RESET_FAILED",
                    "message": "Failed to reset performance metrics",
                    "details": {"error": str(e)}
                }
            }
        )


@router.get(
    "/health/cache",
    summary="Cache service status",
    description="""
    Get detailed status of the cache service including performance metrics.
    
    This endpoint provides comprehensive information about the Redis cache
    including hit rates, memory usage, and key distribution.
    """
)
async def cache_health_status() -> Dict[str, Any]:
    """Get detailed cache service status and performance metrics"""
    from services.cache_service import cache_service
    
    cache_healthy = cache_service.health_check()
    cache_stats = cache_service.get_cache_stats()
    
    if cache_healthy:
        # Calculate cache performance metrics
        hits = cache_stats.get("keyspace_hits", 0)
        misses = cache_stats.get("keyspace_misses", 0)
        total_requests = hits + misses
        hit_ratio = (hits / total_requests) if total_requests > 0 else 0
        
        return {
            "status": "healthy",
            "timestamp": datetime.utcnow().isoformat(),
            "cache_service": {
                "redis_version": cache_stats.get("redis_version"),
                "connected_clients": cache_stats.get("connected_clients"),
                "used_memory": cache_stats.get("used_memory_human"),
                "pool_size": cache_stats.get("pool_size", 0)
            },
            "performance_metrics": {
                "hit_ratio": round(hit_ratio, 3),
                "total_requests": total_requests,
                "keyspace_hits": hits,
                "keyspace_misses": misses
            },
            "key_distribution": cache_stats.get("key_counts", {}),
            "ttl_settings": {
                "api_key_validation": cache_service.TTL_API_KEY_VALIDATION,
                "company_data": cache_service.TTL_COMPANY_DATA,
                "recommendation_results": cache_service.TTL_RECOMMENDATION_RESULTS,
                "search_results": cache_service.TTL_SEARCH_RESULTS
            }
        }
    else:
        return {
            "status": "unhealthy",
            "timestamp": datetime.utcnow().isoformat(),
            "error": "Cache service health check failed",
            "cache_service": cache_stats
        }


@router.get(
    "/health/performance",
    summary="Performance metrics",
    description="""
    Get comprehensive performance metrics for the API including
    database pool status and cache performance.
    """
)
async def performance_metrics(db: Session = Depends(get_db)) -> Dict[str, Any]:
    """Get comprehensive performance metrics"""
    from services.cache_service import cache_service
    from database import get_db_health
    
    # Get database performance metrics
    db_health = get_db_health()
    
    # Get cache performance metrics
    cache_stats = cache_service.get_cache_stats()
    cache_healthy = cache_service.health_check()
    
    # Calculate cache hit ratio
    hits = cache_stats.get("keyspace_hits", 0) if cache_healthy else 0
    misses = cache_stats.get("keyspace_misses", 0) if cache_healthy else 0
    total_requests = hits + misses
    hit_ratio = (hits / total_requests) if total_requests > 0 else 0
    
    return {
        "timestamp": datetime.utcnow().isoformat(),
        "database": {
            "status": db_health["status"],
            "pool_metrics": db_health.get("pool_status", {}),
            "connection_info": db_health.get("database_url", "unknown")
        },
        "cache": {
            "status": "healthy" if cache_healthy else "unhealthy",
            "hit_ratio": round(hit_ratio, 3),
            "total_requests": total_requests,
            "hits": hits,
            "misses": misses,
            "key_distribution": cache_stats.get("key_counts", {}),
            "memory_usage": cache_stats.get("used_memory_human", "unknown"),
            "connected_clients": cache_stats.get("connected_clients", 0)
        },
        "system": {
            "service": "JobHelper External API",
            "version": "1.0.0"
        }
    }


@router.post(
    "/health/cache/invalidate/{pattern}",
    summary="Invalidate cache pattern",
    description="""
    Invalidate cache keys matching a specific pattern.
    
    This endpoint allows operators to clear specific cached data
    by pattern matching (e.g., 'company:*', 'recommendations:*').
    """
)
async def invalidate_cache_pattern(pattern: str) -> Dict[str, Any]:
    """Invalidate cache keys matching a pattern"""
    from services.cache_service import cache_service
    
    # Validate pattern to prevent accidental deletion of all keys
    allowed_patterns = [
        "api_key:*",
        "company:*", 
        "recommendations:*",
        "search:*"
    ]
    
    if pattern not in allowed_patterns:
        raise HTTPException(
            status_code=400,
            detail={
                "error": {
                    "code": "INVALID_CACHE_PATTERN",
                    "message": f"Pattern '{pattern}' not allowed",
                    "details": {
                        "allowed_patterns": allowed_patterns
                    }
                }
            }
        )
    
    deleted_count = cache_service.invalidate_pattern(pattern)
    
    logger.info(f"Cache pattern '{pattern}' invalidated - {deleted_count} keys deleted")
    
    return {
        "message": f"Cache pattern '{pattern}' invalidated",
        "deleted_keys": deleted_count,
        "pattern": pattern,
        "timestamp": datetime.utcnow().isoformat()
    }


@router.post(
    "/health/degradation/clear-cache",
    summary="Clear degradation cache",
    description="""
    Clear the degradation service cache.
    
    This endpoint allows operators to clear cached fallback data,
    forcing fresh data retrieval on the next request.
    """
)
async def clear_degradation_cache() -> Dict[str, Any]:
    """Clear the degradation service cache"""
    degradation_service = get_degradation_service()
    degradation_service.clear_cache()
    
    logger.info("Degradation service cache cleared manually")
    
    return {
        "message": "Degradation service cache has been cleared",
        "timestamp": datetime.utcnow().isoformat()
    }


@router.get(
    "/health/monitoring/dashboard",
    summary="Monitoring dashboard",
    description="""
    Get comprehensive monitoring dashboard with all system metrics,
    alerts, and health status information.
    
    This endpoint provides a complete overview of system health
    suitable for monitoring dashboards and operations centers.
    """
)
async def monitoring_dashboard() -> Dict[str, Any]:
    """Get comprehensive monitoring dashboard data"""
    from services.monitoring_service import monitoring_service
    
    try:
        # Collect current system metrics
        monitoring_service.collect_system_metrics()
        
        # Get dashboard data
        dashboard = monitoring_service.get_monitoring_dashboard()
        
        return dashboard
        
    except Exception as e:
        logger.error(f"Failed to get monitoring dashboard: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail={
                "error": {
                    "code": "MONITORING_DASHBOARD_ERROR",
                    "message": "Failed to retrieve monitoring dashboard",
                    "details": {"error": str(e)}
                }
            }
        )


@router.get(
    "/health/monitoring/alerts",
    summary="System alerts",
    description="""
    Get system alerts with optional filtering by level and resolution status.
    
    Query parameters:
    - level: Filter by alert level (info, warning, error, critical)
    - resolved: Filter by resolution status (true/false)
    """
)
async def get_system_alerts(
    level: Optional[str] = None,
    resolved: Optional[bool] = None
) -> Dict[str, Any]:
    """Get system alerts with optional filtering"""
    from services.monitoring_service import monitoring_service, AlertLevel
    
    try:
        # Parse level parameter
        alert_level = None
        if level:
            try:
                alert_level = AlertLevel(level.lower())
            except ValueError:
                raise HTTPException(
                    status_code=400,
                    detail={
                        "error": {
                            "code": "INVALID_ALERT_LEVEL",
                            "message": f"Invalid alert level: {level}",
                            "details": {
                                "valid_levels": [l.value for l in AlertLevel]
                            }
                        }
                    }
                )
        
        alerts = monitoring_service.get_alerts(level=alert_level, resolved=resolved)
        
        return {
            "alerts": alerts,
            "total_count": len(alerts),
            "filters": {
                "level": level,
                "resolved": resolved
            },
            "timestamp": datetime.utcnow().isoformat()
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get system alerts: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail={
                "error": {
                    "code": "ALERTS_RETRIEVAL_ERROR",
                    "message": "Failed to retrieve system alerts",
                    "details": {"error": str(e)}
                }
            }
        )


@router.post(
    "/health/monitoring/alerts/{alert_id}/resolve",
    summary="Resolve alert",
    description="""
    Resolve a specific alert by ID.
    
    This endpoint allows operators to manually resolve alerts
    after addressing the underlying issue.
    """
)
async def resolve_alert(alert_id: str) -> Dict[str, Any]:
    """Resolve a specific alert"""
    from services.monitoring_service import monitoring_service
    
    try:
        resolved = monitoring_service.resolve_alert(alert_id)
        
        if resolved:
            return {
                "message": f"Alert {alert_id} has been resolved",
                "alert_id": alert_id,
                "resolved_at": datetime.utcnow().isoformat()
            }
        else:
            raise HTTPException(
                status_code=404,
                detail={
                    "error": {
                        "code": "ALERT_NOT_FOUND",
                        "message": f"Alert {alert_id} not found or already resolved",
                        "details": {"alert_id": alert_id}
                    }
                }
            )
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to resolve alert {alert_id}: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail={
                "error": {
                    "code": "ALERT_RESOLUTION_ERROR",
                    "message": "Failed to resolve alert",
                    "details": {"alert_id": alert_id, "error": str(e)}
                }
            }
        )


@router.get(
    "/health/monitoring/system-metrics",
    summary="System resource metrics",
    description="""
    Get system resource metrics including CPU, memory, disk, and network usage.
    
    Query parameters:
    - hours: Number of hours of historical data to include (default: 1)
    """
)
async def get_system_metrics(hours: int = 1) -> Dict[str, Any]:
    """Get system resource metrics"""
    from services.monitoring_service import monitoring_service
    
    try:
        if hours < 1 or hours > 24:
            raise HTTPException(
                status_code=400,
                detail={
                    "error": {
                        "code": "INVALID_HOURS_PARAMETER",
                        "message": "Hours parameter must be between 1 and 24",
                        "details": {"provided_hours": hours}
                    }
                }
            )
        
        # Collect current metrics
        current_metrics = monitoring_service.collect_system_metrics()
        
        # Get historical summary
        metrics_summary = monitoring_service.get_system_metrics_summary(hours=hours)
        
        return {
            "current_metrics": {
                "cpu_percent": current_metrics.cpu_percent,
                "memory_percent": current_metrics.memory_percent,
                "memory_available_mb": current_metrics.memory_available_mb,
                "disk_usage_percent": current_metrics.disk_usage_percent,
                "network_io_bytes_sent": current_metrics.network_io_bytes_sent,
                "network_io_bytes_recv": current_metrics.network_io_bytes_recv,
                "timestamp": current_metrics.timestamp.isoformat()
            },
            "historical_summary": metrics_summary,
            "collection_info": {
                "hours_requested": hours,
                "collection_timestamp": datetime.utcnow().isoformat()
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get system metrics: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail={
                "error": {
                    "code": "SYSTEM_METRICS_ERROR",
                    "message": "Failed to retrieve system metrics",
                    "details": {"error": str(e)}
                }
            }
        )