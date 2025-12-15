"""
Test monitoring and logging infrastructure.

This test verifies that the monitoring service, performance metrics,
and structured logging work correctly.
"""

import pytest
import json
import time
import logging
from datetime import datetime, timedelta
from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient

import sys
import os
sys.path.append(os.path.dirname(__file__))

from main import app
from services.monitoring_service import MonitoringService, AlertLevel, Alert
from middleware.logging import PerformanceMetrics, RequestLoggingMiddleware

client = TestClient(app)

class TestPerformanceMetrics:
    """Test performance metrics collection"""
    
    def test_performance_metrics_initialization(self):
        """Test that performance metrics initializes correctly"""
        metrics = PerformanceMetrics(window_size=100)
        
        assert metrics.window_size == 100
        assert len(metrics.response_times) == 0
        assert len(metrics.error_counts) == 0
        assert len(metrics.request_counts) == 0
    
    def test_record_request_metrics(self):
        """Test recording request metrics"""
        metrics = PerformanceMetrics(window_size=100)
        
        # Record a successful request
        metrics.record_request(
            endpoint="/v1/match/resume",
            method="POST",
            status_code=200,
            response_time_ms=150.5,
            is_error=False
        )
        
        # Verify metrics were recorded
        key = "POST:/v1/match/resume"
        assert metrics.request_counts[key] == 1
        assert metrics.error_counts[key] == 0
        assert len(metrics.response_times[key]) == 1
        assert metrics.response_times[key][0] == 150.5
        assert metrics.status_codes[key][200] == 1
    
    def test_record_error_metrics(self):
        """Test recording error metrics"""
        metrics = PerformanceMetrics(window_size=100)
        
        # Record an error request
        metrics.record_request(
            endpoint="/v1/match/resume",
            method="POST",
            status_code=500,
            response_time_ms=250.0,
            is_error=True
        )
        
        # Verify error metrics were recorded
        key = "POST:/v1/match/resume"
        assert metrics.request_counts[key] == 1
        assert metrics.error_counts[key] == 1
        assert metrics.status_codes[key][500] == 1
    
    def test_get_metrics_summary(self):
        """Test getting metrics summary"""
        metrics = PerformanceMetrics(window_size=100)
        
        # Record multiple requests
        for i in range(5):
            metrics.record_request(
                endpoint="/v1/match/resume",
                method="POST",
                status_code=200 if i < 4 else 500,
                response_time_ms=100 + i * 10,
                is_error=i >= 4
            )
        
        summary = metrics.get_metrics()
        
        # Verify summary structure
        assert "timestamp" in summary
        assert "endpoints" in summary
        assert "overall" in summary
        
        # Verify endpoint metrics
        key = "POST:/v1/match/resume"
        endpoint_metrics = summary["endpoints"][key]
        
        assert endpoint_metrics["total_requests"] == 5
        assert endpoint_metrics["error_count"] == 1
        assert endpoint_metrics["error_rate_percent"] == 20.0
        assert "response_time_percentiles" in endpoint_metrics
        assert "status_codes" in endpoint_metrics


class TestMonitoringService:
    """Test monitoring service functionality"""
    
    def test_monitoring_service_initialization(self):
        """Test monitoring service initializes correctly"""
        service = MonitoringService(alert_retention_hours=12)
        
        assert service.alert_retention_hours == 12
        assert len(service.alerts) == 0
        assert "database" in service.service_health
        assert "cache" in service.service_health
        assert "recommendation_engine" in service.service_health
    
    def test_create_alert(self):
        """Test creating alerts"""
        service = MonitoringService()
        
        alert_id = service.create_alert(
            level=AlertLevel.WARNING,
            title="Test Alert",
            message="This is a test alert",
            source="test_source",
            metadata={"test_key": "test_value"}
        )
        
        assert alert_id is not None
        assert len(service.alerts) == 1
        
        alert = service.alerts[0]
        assert alert.level == AlertLevel.WARNING
        assert alert.title == "Test Alert"
        assert alert.message == "This is a test alert"
        assert alert.source == "test_source"
        assert alert.metadata["test_key"] == "test_value"
        assert not alert.resolved
    
    def test_resolve_alert(self):
        """Test resolving alerts"""
        service = MonitoringService()
        
        # Create an alert
        alert_id = service.create_alert(
            level=AlertLevel.ERROR,
            title="Test Error",
            message="Test error message",
            source="test"
        )
        
        # Resolve the alert
        resolved = service.resolve_alert(alert_id)
        
        assert resolved is True
        assert service.alerts[0].resolved is True
        assert service.alerts[0].resolved_at is not None
    
    def test_update_service_health(self):
        """Test updating service health"""
        service = MonitoringService()
        
        # Update database health
        service.update_service_health("database", "healthy", 50.0)
        
        db_health = service.service_health["database"]
        assert db_health["status"] == "healthy"
        assert db_health["response_time_ms"] == 50.0
        assert db_health["last_check"] is not None
    
    def test_get_alerts_filtering(self):
        """Test alert filtering"""
        service = MonitoringService()
        
        # Create alerts with different levels
        service.create_alert(AlertLevel.INFO, "Info Alert", "Info message", "test")
        service.create_alert(AlertLevel.WARNING, "Warning Alert", "Warning message", "test")
        service.create_alert(AlertLevel.ERROR, "Error Alert", "Error message", "test")
        
        # Resolve one alert
        service.resolve_alert(service.alerts[0].id)
        
        # Test filtering by level
        warning_alerts = service.get_alerts(level=AlertLevel.WARNING)
        assert len(warning_alerts) == 1
        assert warning_alerts[0]["level"] == "warning"
        
        # Test filtering by resolution status
        unresolved_alerts = service.get_alerts(resolved=False)
        assert len(unresolved_alerts) == 2
        
        resolved_alerts = service.get_alerts(resolved=True)
        assert len(resolved_alerts) == 1
    
    @patch('services.monitoring_service.psutil.cpu_percent')
    @patch('services.monitoring_service.psutil.virtual_memory')
    @patch('services.monitoring_service.psutil.disk_usage')
    @patch('services.monitoring_service.psutil.net_io_counters')
    def test_collect_system_metrics(self, mock_net, mock_disk, mock_memory, mock_cpu):
        """Test system metrics collection"""
        # Mock psutil functions
        mock_cpu.return_value = 45.5
        mock_memory.return_value = MagicMock(percent=60.2, available=1024*1024*1024)
        mock_disk.return_value = MagicMock(used=500*1024*1024*1024, total=1000*1024*1024*1024)
        mock_net.return_value = MagicMock(bytes_sent=1000000, bytes_recv=2000000)
        
        service = MonitoringService()
        metrics = service.collect_system_metrics()
        
        assert metrics.cpu_percent == 45.5
        assert metrics.memory_percent == 60.2
        assert metrics.disk_usage_percent == 50.0
        assert metrics.network_io_bytes_sent == 1000000
        assert metrics.network_io_bytes_recv == 2000000


class TestStructuredLogging:
    """Test structured JSON logging"""
    
    def test_json_formatter(self):
        """Test JSON log formatter"""
        from main import JSONFormatter
        
        formatter = JSONFormatter()
        
        # Create a log record
        record = logging.LogRecord(
            name="test_logger",
            level=logging.INFO,
            pathname="test.py",
            lineno=10,
            msg="Test message",
            args=(),
            exc_info=None
        )
        
        # Add extra attributes
        record.correlation_id = "test-correlation-id"
        record.event_type = "test_event"
        record.structured_log = True
        record.custom_field = "custom_value"
        
        # Format the record
        formatted = formatter.format(record)
        log_data = json.loads(formatted)
        
        # Verify JSON structure
        assert log_data["level"] == "INFO"
        assert log_data["logger"] == "test_logger"
        assert log_data["message"] == "Test message"
        assert log_data["correlation_id"] == "test-correlation-id"
        assert log_data["event_type"] == "test_event"
        assert log_data["custom_field"] == "custom_value"
        assert "timestamp" in log_data
    
    def test_request_logging_middleware(self):
        """Test request logging middleware functionality"""
        middleware = RequestLoggingMiddleware()
        
        # Test data sanitization
        sensitive_data = {
            "password": "secret123",
            "email": "user@example.com",
            "normal_field": "normal_value",
            "nested": {
                "token": "secret_token",
                "safe_field": "safe_value"
            }
        }
        
        sanitized = middleware._sanitize_data(sensitive_data)
        
        assert sanitized["password"] == "***REDACTED***"
        assert sanitized["email"] == "***REDACTED***"
        assert sanitized["normal_field"] == "normal_value"
        assert sanitized["nested"]["token"] == "***REDACTED***"
        assert sanitized["nested"]["safe_field"] == "safe_value"
    
    def test_header_sanitization(self):
        """Test header sanitization"""
        middleware = RequestLoggingMiddleware()
        
        headers = {
            "authorization": "Bearer secret_token",
            "x-api-key": "api_key_123",
            "content-type": "application/json",
            "user-agent": "test-client"
        }
        
        sanitized = middleware._sanitize_headers(headers)
        
        assert sanitized["authorization"] == "***REDACTED***"
        assert sanitized["x-api-key"] == "***REDACTED***"
        assert sanitized["content-type"] == "application/json"
        assert sanitized["user-agent"] == "test-client"


class TestHealthEndpoints:
    """Test health check endpoints"""
    
    def test_basic_health_check(self):
        """Test basic health check endpoint"""
        response = client.get("/health")
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["status"] == "healthy"
        assert data["service"] == "JobHelper External API"
        assert "timestamp" in data
    
    def test_liveness_check(self):
        """Test liveness check endpoint"""
        response = client.get("/health/liveness")
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["status"] == "alive"
        assert data["service"] == "JobHelper External API"
        assert "timestamp" in data
    
    def test_performance_metrics_endpoint(self):
        """Test performance metrics endpoint"""
        # Make a few requests to generate metrics
        client.get("/health")
        client.get("/health/liveness")
        
        response = client.get("/health/metrics")
        
        assert response.status_code == 200
        data = response.json()
        
        assert "timestamp" in data
        assert "endpoints" in data
        assert "overall" in data
        assert "system_info" in data
    
    def test_monitoring_dashboard_endpoint(self):
        """Test monitoring dashboard endpoint"""
        response = client.get("/health/monitoring/dashboard")
        
        assert response.status_code == 200
        data = response.json()
        
        assert "timestamp" in data
        assert "service_health" in data
        assert "system_metrics" in data
        assert "alerts" in data
        assert "thresholds" in data
    
    def test_system_alerts_endpoint(self):
        """Test system alerts endpoint"""
        response = client.get("/health/monitoring/alerts")
        
        assert response.status_code == 200
        data = response.json()
        
        assert "alerts" in data
        assert "total_count" in data
        assert "filters" in data
        assert "timestamp" in data
    
    def test_system_metrics_endpoint(self):
        """Test system metrics endpoint"""
        response = client.get("/health/monitoring/system-metrics?hours=1")
        
        assert response.status_code == 200
        data = response.json()
        
        assert "current_metrics" in data
        assert "historical_summary" in data
        assert "collection_info" in data
    
    def test_reset_metrics_endpoint(self):
        """Test reset metrics endpoint"""
        # Generate some metrics first
        client.get("/health")
        
        response = client.post("/health/metrics/reset")
        
        assert response.status_code == 200
        data = response.json()
        
        assert "message" in data
        assert "timestamp" in data


if __name__ == "__main__":
    pytest.main([__file__, "-v"])