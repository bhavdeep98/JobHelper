"""
Comprehensive monitoring service for the External API.

This service provides centralized monitoring capabilities including:
- Performance metrics collection and aggregation
- Health status monitoring
- Alert generation and notification
- System resource monitoring
"""

import time
import psutil
import logging
import threading
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
from collections import defaultdict, deque
from dataclasses import dataclass, asdict
from enum import Enum

logger = logging.getLogger(__name__)

class AlertLevel(Enum):
    """Alert severity levels"""
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"

@dataclass
class Alert:
    """Alert data structure"""
    id: str
    level: AlertLevel
    title: str
    message: str
    timestamp: datetime
    source: str
    metadata: Dict[str, Any]
    resolved: bool = False
    resolved_at: Optional[datetime] = None

@dataclass
class SystemMetrics:
    """System resource metrics"""
    cpu_percent: float
    memory_percent: float
    memory_available_mb: float
    disk_usage_percent: float
    network_io_bytes_sent: int
    network_io_bytes_recv: int
    timestamp: datetime

class MonitoringService:
    """Centralized monitoring service for performance and health tracking"""
    
    def __init__(self, alert_retention_hours: int = 24):
        self._lock = threading.Lock()
        self.alert_retention_hours = alert_retention_hours
        
        # Alert management
        self.alerts: List[Alert] = []
        self.alert_thresholds = {
            'response_time_ms': 5000,      # 5 seconds
            'error_rate_percent': 10,       # 10%
            'cpu_percent': 80,              # 80%
            'memory_percent': 85,           # 85%
            'disk_usage_percent': 90,       # 90%
        }
        
        # System metrics tracking
        self.system_metrics_history = deque(maxlen=1440)  # 24 hours at 1-minute intervals
        
        # Service health tracking
        self.service_health = {
            'database': {'status': 'unknown', 'last_check': None, 'response_time_ms': 0},
            'cache': {'status': 'unknown', 'last_check': None, 'response_time_ms': 0},
            'recommendation_engine': {'status': 'unknown', 'last_check': None},
        }
        
        # Performance thresholds
        self.performance_thresholds = {
            'database_response_time_ms': 1000,
            'cache_response_time_ms': 100,
            'api_response_time_ms': 2000,
        }
        
        logger.info("Monitoring service initialized")
    
    def collect_system_metrics(self) -> SystemMetrics:
        """Collect current system resource metrics"""
        try:
            # CPU usage
            cpu_percent = psutil.cpu_percent(interval=1)
            
            # Memory usage
            memory = psutil.virtual_memory()
            memory_percent = memory.percent
            memory_available_mb = memory.available / (1024 * 1024)
            
            # Disk usage (root partition)
            disk = psutil.disk_usage('/')
            disk_usage_percent = (disk.used / disk.total) * 100
            
            # Network I/O
            network = psutil.net_io_counters()
            network_io_bytes_sent = network.bytes_sent
            network_io_bytes_recv = network.bytes_recv
            
            metrics = SystemMetrics(
                cpu_percent=cpu_percent,
                memory_percent=memory_percent,
                memory_available_mb=memory_available_mb,
                disk_usage_percent=disk_usage_percent,
                network_io_bytes_sent=network_io_bytes_sent,
                network_io_bytes_recv=network_io_bytes_recv,
                timestamp=datetime.utcnow()
            )
            
            # Store metrics
            with self._lock:
                self.system_metrics_history.append(metrics)
            
            # Check for threshold violations
            self._check_system_thresholds(metrics)
            
            return metrics
            
        except Exception as e:
            logger.error(f"Failed to collect system metrics: {e}", exc_info=True)
            raise
    
    def _check_system_thresholds(self, metrics: SystemMetrics):
        """Check system metrics against thresholds and generate alerts"""
        checks = [
            ('cpu_percent', metrics.cpu_percent, 'High CPU usage detected'),
            ('memory_percent', metrics.memory_percent, 'High memory usage detected'),
            ('disk_usage_percent', metrics.disk_usage_percent, 'High disk usage detected'),
        ]
        
        for metric_name, value, message in checks:
            threshold = self.alert_thresholds.get(metric_name)
            if threshold and value > threshold:
                self.create_alert(
                    level=AlertLevel.WARNING if value < threshold * 1.2 else AlertLevel.ERROR,
                    title=f"System Resource Alert: {metric_name}",
                    message=f"{message}: {value:.1f}% (threshold: {threshold}%)",
                    source="system_monitor",
                    metadata={
                        'metric_name': metric_name,
                        'current_value': value,
                        'threshold': threshold,
                        'timestamp': metrics.timestamp.isoformat()
                    }
                )
    
    def update_service_health(self, service_name: str, status: str, 
                            response_time_ms: Optional[float] = None):
        """Update health status for a service"""
        with self._lock:
            if service_name not in self.service_health:
                self.service_health[service_name] = {}
            
            self.service_health[service_name].update({
                'status': status,
                'last_check': datetime.utcnow(),
                'response_time_ms': response_time_ms or 0
            })
        
        # Check response time thresholds
        if response_time_ms:
            threshold_key = f"{service_name}_response_time_ms"
            threshold = self.performance_thresholds.get(threshold_key)
            
            if threshold and response_time_ms > threshold:
                self.create_alert(
                    level=AlertLevel.WARNING,
                    title=f"Slow Response Time: {service_name}",
                    message=f"{service_name} response time {response_time_ms:.1f}ms exceeds threshold {threshold}ms",
                    source="performance_monitor",
                    metadata={
                        'service': service_name,
                        'response_time_ms': response_time_ms,
                        'threshold_ms': threshold
                    }
                )
        
        # Check for service failures
        if status in ['unhealthy', 'error', 'failed']:
            self.create_alert(
                level=AlertLevel.ERROR,
                title=f"Service Health Alert: {service_name}",
                message=f"{service_name} is reporting {status} status",
                source="health_monitor",
                metadata={
                    'service': service_name,
                    'status': status,
                    'response_time_ms': response_time_ms
                }
            )
    
    def create_alert(self, level: AlertLevel, title: str, message: str, 
                    source: str, metadata: Dict[str, Any] = None) -> str:
        """Create a new alert"""
        alert_id = f"{source}_{int(time.time() * 1000)}"
        
        alert = Alert(
            id=alert_id,
            level=level,
            title=title,
            message=message,
            timestamp=datetime.utcnow(),
            source=source,
            metadata=metadata or {},
            resolved=False
        )
        
        with self._lock:
            self.alerts.append(alert)
            
            # Clean up old alerts
            cutoff_time = datetime.utcnow() - timedelta(hours=self.alert_retention_hours)
            self.alerts = [a for a in self.alerts if a.timestamp > cutoff_time]
        
        # Log the alert
        log_level = {
            AlertLevel.INFO: logging.INFO,
            AlertLevel.WARNING: logging.WARNING,
            AlertLevel.ERROR: logging.ERROR,
            AlertLevel.CRITICAL: logging.CRITICAL
        }.get(level, logging.INFO)
        
        logger.log(
            log_level,
            f"Alert created: {title}",
            extra={
                "event_type": "alert_created",
                "structured_log": True,
                "alert_id": alert_id,
                "alert_level": level.value,
                "alert_title": title,
                "alert_message": message,
                "alert_source": source,
                "alert_metadata": metadata
            }
        )
        
        return alert_id
    
    def resolve_alert(self, alert_id: str) -> bool:
        """Resolve an alert by ID"""
        with self._lock:
            for alert in self.alerts:
                if alert.id == alert_id and not alert.resolved:
                    alert.resolved = True
                    alert.resolved_at = datetime.utcnow()
                    
                    logger.info(
                        f"Alert resolved: {alert.title}",
                        extra={
                            "event_type": "alert_resolved",
                            "structured_log": True,
                            "alert_id": alert_id,
                            "alert_title": alert.title,
                            "resolved_at": alert.resolved_at.isoformat()
                        }
                    )
                    return True
        
        return False
    
    def get_alerts(self, level: Optional[AlertLevel] = None, 
                  resolved: Optional[bool] = None) -> List[Dict[str, Any]]:
        """Get alerts with optional filtering"""
        with self._lock:
            filtered_alerts = self.alerts.copy()
        
        if level is not None:
            filtered_alerts = [a for a in filtered_alerts if a.level == level]
        
        if resolved is not None:
            filtered_alerts = [a for a in filtered_alerts if a.resolved == resolved]
        
        # Sort by timestamp (newest first)
        filtered_alerts.sort(key=lambda a: a.timestamp, reverse=True)
        
        return [asdict(alert) for alert in filtered_alerts]
    
    def get_system_metrics_summary(self, hours: int = 1) -> Dict[str, Any]:
        """Get system metrics summary for the specified time period"""
        cutoff_time = datetime.utcnow() - timedelta(hours=hours)
        
        with self._lock:
            recent_metrics = [
                m for m in self.system_metrics_history 
                if m.timestamp > cutoff_time
            ]
        
        if not recent_metrics:
            return {"message": "No metrics available for the specified time period"}
        
        # Calculate averages and peaks
        cpu_values = [m.cpu_percent for m in recent_metrics]
        memory_values = [m.memory_percent for m in recent_metrics]
        disk_values = [m.disk_usage_percent for m in recent_metrics]
        
        return {
            "time_period_hours": hours,
            "sample_count": len(recent_metrics),
            "cpu": {
                "avg_percent": round(sum(cpu_values) / len(cpu_values), 2),
                "max_percent": round(max(cpu_values), 2),
                "min_percent": round(min(cpu_values), 2)
            },
            "memory": {
                "avg_percent": round(sum(memory_values) / len(memory_values), 2),
                "max_percent": round(max(memory_values), 2),
                "min_percent": round(min(memory_values), 2),
                "avg_available_mb": round(sum(m.memory_available_mb for m in recent_metrics) / len(recent_metrics), 2)
            },
            "disk": {
                "avg_percent": round(sum(disk_values) / len(disk_values), 2),
                "max_percent": round(max(disk_values), 2),
                "min_percent": round(min(disk_values), 2)
            },
            "network": {
                "total_bytes_sent": sum(m.network_io_bytes_sent for m in recent_metrics),
                "total_bytes_recv": sum(m.network_io_bytes_recv for m in recent_metrics)
            },
            "latest_metrics": asdict(recent_metrics[-1]) if recent_metrics else None
        }
    
    def get_service_health_summary(self) -> Dict[str, Any]:
        """Get comprehensive service health summary"""
        with self._lock:
            health_summary = {}
            
            for service_name, health_data in self.service_health.items():
                health_summary[service_name] = {
                    **health_data,
                    'last_check': health_data['last_check'].isoformat() if health_data['last_check'] else None
                }
        
        # Calculate overall health status
        statuses = [h['status'] for h in health_summary.values()]
        if 'error' in statuses or 'failed' in statuses:
            overall_status = 'unhealthy'
        elif 'unhealthy' in statuses:
            overall_status = 'degraded'
        elif 'unknown' in statuses:
            overall_status = 'unknown'
        else:
            overall_status = 'healthy'
        
        return {
            "overall_status": overall_status,
            "services": health_summary,
            "timestamp": datetime.utcnow().isoformat()
        }
    
    def get_monitoring_dashboard(self) -> Dict[str, Any]:
        """Get comprehensive monitoring dashboard data"""
        return {
            "timestamp": datetime.utcnow().isoformat(),
            "service_health": self.get_service_health_summary(),
            "system_metrics": self.get_system_metrics_summary(hours=1),
            "alerts": {
                "active_alerts": len([a for a in self.get_alerts(resolved=False)]),
                "critical_alerts": len([a for a in self.get_alerts(level=AlertLevel.CRITICAL, resolved=False)]),
                "error_alerts": len([a for a in self.get_alerts(level=AlertLevel.ERROR, resolved=False)]),
                "warning_alerts": len([a for a in self.get_alerts(level=AlertLevel.WARNING, resolved=False)]),
                "recent_alerts": self.get_alerts()[:10]  # Last 10 alerts
            },
            "thresholds": {
                "alert_thresholds": self.alert_thresholds,
                "performance_thresholds": self.performance_thresholds
            }
        }

# Global monitoring service instance
monitoring_service = MonitoringService()