"""
Alert Generation System
Automatically generates alerts based on collected metrics and thresholds
"""

import logging
from django.utils import timezone
from datetime import timedelta
from .models import DatabaseAlert, SQLServerMetrics, DatabaseServer

logger = logging.getLogger(__name__)

class AlertGenerator:
    """Generates alerts based on metrics and thresholds"""
    
    # Default thresholds
    DEFAULT_THRESHOLDS = {
        'cpu_usage_percent': {
            'warning': 80.0,
            'critical': 90.0
        },
        'memory_percentage_used': {
            'warning': 65.0,
            'critical': 80.0
        },
        'user_connections': {
            'warning': 80.0,  # Percentage of max connections
            'critical': 90.0
        },
        'buffer_cache_hit_ratio': {
            'warning': 95.0,
            'critical': 90.0
        },
        'avg_disk_read_ms': {
            'warning': 20.0,
            'critical': 50.0
        },
        'avg_disk_write_ms': {
            'warning': 20.0,
            'critical': 50.0
        }
    }
    
    # Cooldown period in minutes to prevent duplicate alerts
    ALERT_COOLDOWN_MINUTES = 30
    
    def __init__(self, custom_thresholds=None):
        self.thresholds = {**self.DEFAULT_THRESHOLDS}
        if custom_thresholds:
            self.thresholds.update(custom_thresholds)
    
    def _has_recent_alert(self, server, alert_type, severity=None):
        """
        Check if there's a recent alert of the same type for this server
        Returns True if a similar alert was created within the cooldown period
        """
        cooldown_time = timezone.now() - timedelta(minutes=self.ALERT_COOLDOWN_MINUTES)
        
        query = DatabaseAlert.objects.filter(
            server=server,
            alert_type=alert_type,
            created_at__gte=cooldown_time
        )
        
        # If severity is specified, also check for severity changes
        if severity:
            query = query.filter(severity=severity)
        
        return query.exists()
    
    def generate_alerts_for_metrics(self, metrics):
        """Generate alerts based on a metrics record"""
        alerts_created = []
        
        try:
            # Check CPU usage
            if metrics.cpu_usage_percent is not None:
                cpu_alerts = self._check_cpu_usage(metrics)
                alerts_created.extend(cpu_alerts)
            
            # Check memory usage
            if hasattr(metrics, 'memory_percentage_used') and metrics.memory_percentage_used is not None:
                memory_alerts = self._check_memory_usage(metrics)
                alerts_created.extend(memory_alerts)
            
            # Check connection usage
            if metrics.user_connections is not None and metrics.max_connections is not None:
                connection_alerts = self._check_connection_usage(metrics)
                alerts_created.extend(connection_alerts)
            
            # Check buffer cache hit ratio
            if metrics.buffer_cache_hit_ratio is not None:
                buffer_alerts = self._check_buffer_cache(metrics)
                alerts_created.extend(buffer_alerts)
            
            # Check disk I/O performance
            if metrics.avg_disk_read_ms is not None:
                disk_read_alerts = self._check_disk_read_performance(metrics)
                alerts_created.extend(disk_read_alerts)
            
            if metrics.avg_disk_write_ms is not None:
                disk_write_alerts = self._check_disk_write_performance(metrics)
                alerts_created.extend(disk_write_alerts)
            
            logger.info(f"Generated {len(alerts_created)} alerts for {metrics.server.name}")
            return alerts_created
            
        except Exception as e:
            logger.error(f"Error generating alerts for {metrics.server.name}: {str(e)}")
            return []
    
    def _check_cpu_usage(self, metrics):
        """Check CPU usage and generate alerts if needed"""
        alerts = []
        cpu_usage = metrics.cpu_usage_percent
        
        if cpu_usage >= self.thresholds['cpu_usage_percent']['critical']:
            alert = self._create_alert(
                server=metrics.server,
                alert_type='high_cpu',
                severity='critical',
                title=f'Critical CPU Usage - {metrics.server.name}',
                description=f'CPU usage has reached {cpu_usage:.1f}%, exceeding critical threshold of {self.thresholds["cpu_usage_percent"]["critical"]}%',
                threshold_value=self.thresholds['cpu_usage_percent']['critical'],
                current_value=cpu_usage
            )
            if alert:
                alerts.append(alert)
        elif cpu_usage >= self.thresholds['cpu_usage_percent']['warning']:
            alert = self._create_alert(
                server=metrics.server,
                alert_type='high_cpu',
                severity='high',
                title=f'High CPU Usage - {metrics.server.name}',
                description=f'CPU usage is high at {cpu_usage:.1f}%, exceeding warning threshold of {self.thresholds["cpu_usage_percent"]["warning"]}%',
                threshold_value=self.thresholds['cpu_usage_percent']['warning'],
                current_value=cpu_usage
            )
            if alert:
                alerts.append(alert)
        else:
            # Resolve any existing CPU alerts if CPU usage is back to normal
            existing_alerts = DatabaseAlert.objects.filter(
                server=metrics.server,
                alert_type='high_cpu',
                status='active'
            )
            for existing_alert in existing_alerts:
                existing_alert.status = 'resolved'
                existing_alert.resolved_at = timezone.now()
                existing_alert.save()
                logger.info(f"Resolved CPU alert for {metrics.server.name} - CPU usage back to normal ({cpu_usage:.1f}%)")
        
        return alerts
    
    def _check_memory_usage(self, metrics):
        """Check memory usage and generate alerts if needed"""
        alerts = []
        memory_usage = metrics.memory_percentage_used
        
        if memory_usage >= self.thresholds['memory_percentage_used']['critical']:
            alert = self._create_alert(
                server=metrics.server,
                alert_type='memory_pressure',
                severity='critical',
                title=f'Critical Memory Usage - {metrics.server.name}',
                description=f'Memory usage has reached {memory_usage:.1f}%, exceeding critical threshold of {self.thresholds["memory_percentage_used"]["critical"]}%',
                threshold_value=self.thresholds['memory_percentage_used']['critical'],
                current_value=memory_usage
            )
            if alert:
                alerts.append(alert)
        elif memory_usage >= self.thresholds['memory_percentage_used']['warning']:
            alert = self._create_alert(
                server=metrics.server,
                alert_type='memory_pressure',
                severity='high',
                title=f'High Memory Usage - {metrics.server.name}',
                description=f'Memory usage is high at {memory_usage:.1f}%, exceeding warning threshold of {self.thresholds["memory_percentage_used"]["warning"]}%',
                threshold_value=self.thresholds['memory_percentage_used']['warning'],
                current_value=memory_usage
            )
            if alert:
                alerts.append(alert)
        else:
            # Resolve any existing memory alerts if memory usage is back to normal
            existing_alerts = DatabaseAlert.objects.filter(
                server=metrics.server,
                alert_type='memory_pressure',
                status='active'
            )
            for existing_alert in existing_alerts:
                existing_alert.status = 'resolved'
                existing_alert.resolved_at = timezone.now()
                existing_alert.save()
                logger.info(f"Resolved memory alert for {metrics.server.name} - Memory usage back to normal ({memory_usage:.1f}%)")
        
        return alerts
    
    def _check_connection_usage(self, metrics):
        """Check connection usage and generate alerts if needed"""
        alerts = []
        connection_percent = (metrics.user_connections / metrics.max_connections) * 100
        
        if connection_percent >= self.thresholds['user_connections']['critical']:
            alert = self._create_alert(
                server=metrics.server,
                alert_type='connection_limit',
                severity='critical',
                title=f'Critical Connection Usage - {metrics.server.name}',
                description=f'Connection usage has reached {connection_percent:.1f}% ({metrics.user_connections}/{metrics.max_connections}), exceeding critical threshold of {self.thresholds["user_connections"]["critical"]}%',
                threshold_value=self.thresholds['user_connections']['critical'],
                current_value=connection_percent
            )
            if alert:
                alerts.append(alert)
        elif connection_percent >= self.thresholds['user_connections']['warning']:
            alert = self._create_alert(
                server=metrics.server,
                alert_type='connection_limit',
                severity='medium',
                title=f'High Connection Usage - {metrics.server.name}',
                description=f'Connection usage is high at {connection_percent:.1f}% ({metrics.user_connections}/{metrics.max_connections}), exceeding warning threshold of {self.thresholds["user_connections"]["warning"]}%',
                threshold_value=self.thresholds['user_connections']['warning'],
                current_value=connection_percent
            )
            if alert:
                alerts.append(alert)
        else:
            # Resolve any existing connection alerts if connection usage is back to normal
            existing_alerts = DatabaseAlert.objects.filter(
                server=metrics.server,
                alert_type='connection_limit',
                status='active'
            )
            for existing_alert in existing_alerts:
                existing_alert.status = 'resolved'
                existing_alert.resolved_at = timezone.now()
                existing_alert.save()
                logger.info(f"Resolved connection alert for {metrics.server.name} - Connection usage back to normal ({connection_percent:.1f}%)")
        
        return alerts
    
    def _check_buffer_cache(self, metrics):
        """Check buffer cache hit ratio and generate alerts if needed"""
        alerts = []
        buffer_cache = metrics.buffer_cache_hit_ratio
        
        if buffer_cache <= self.thresholds['buffer_cache_hit_ratio']['critical']:
            alert = self._create_alert(
                server=metrics.server,
                alert_type='buffer_cache_low',
                severity='critical',
                title=f'Critical Buffer Cache Hit Ratio - {metrics.server.name}',
                description=f'Buffer cache hit ratio has dropped to {buffer_cache:.1f}%, below critical threshold of {self.thresholds["buffer_cache_hit_ratio"]["critical"]}%',
                threshold_value=self.thresholds['buffer_cache_hit_ratio']['critical'],
                current_value=buffer_cache
            )
            if alert:
                alerts.append(alert)
        elif buffer_cache <= self.thresholds['buffer_cache_hit_ratio']['warning']:
            alert = self._create_alert(
                server=metrics.server,
                alert_type='buffer_cache_low',
                severity='medium',
                title=f'Low Buffer Cache Hit Ratio - {metrics.server.name}',
                description=f'Buffer cache hit ratio is low at {buffer_cache:.1f}%, below warning threshold of {self.thresholds["buffer_cache_hit_ratio"]["warning"]}%',
                threshold_value=self.thresholds['buffer_cache_hit_ratio']['warning'],
                current_value=buffer_cache
            )
            if alert:
                alerts.append(alert)
        else:
            # Resolve any existing buffer cache alerts if buffer cache is back to normal
            existing_alerts = DatabaseAlert.objects.filter(
                server=metrics.server,
                alert_type='buffer_cache_low',
                status='active'
            )
            for existing_alert in existing_alerts:
                existing_alert.status = 'resolved'
                existing_alert.resolved_at = timezone.now()
                existing_alert.save()
                logger.info(f"Resolved buffer cache alert for {metrics.server.name} - Buffer cache back to normal ({buffer_cache:.1f}%)")
        
        return alerts
    
    def _check_disk_read_performance(self, metrics):
        """Check disk read performance and generate alerts if needed"""
        alerts = []
        avg_read_ms = metrics.avg_disk_read_ms
        
        if avg_read_ms >= self.thresholds['avg_disk_read_ms']['critical']:
            alert = self._create_alert(
                server=metrics.server,
                alert_type='disk_read_slow',
                severity='critical',
                title=f'Critical Disk Read Performance - {metrics.server.name}',
                description=f'Average disk read time is {avg_read_ms:.1f}ms, exceeding critical threshold of {self.thresholds["avg_disk_read_ms"]["critical"]}ms',
                threshold_value=self.thresholds['avg_disk_read_ms']['critical'],
                current_value=avg_read_ms
            )
            if alert:
                alerts.append(alert)
        elif avg_read_ms >= self.thresholds['avg_disk_read_ms']['warning']:
            alert = self._create_alert(
                server=metrics.server,
                alert_type='disk_read_slow',
                severity='medium',
                title=f'Slow Disk Read Performance - {metrics.server.name}',
                description=f'Average disk read time is {avg_read_ms:.1f}ms, exceeding warning threshold of {self.thresholds["avg_disk_read_ms"]["warning"]}ms',
                threshold_value=self.thresholds['avg_disk_read_ms']['warning'],
                current_value=avg_read_ms
            )
            if alert:
                alerts.append(alert)
        else:
            # Resolve any existing disk read alerts if disk read performance is back to normal
            existing_alerts = DatabaseAlert.objects.filter(
                server=metrics.server,
                alert_type='disk_read_slow',
                status='active'
            )
            for existing_alert in existing_alerts:
                existing_alert.status = 'resolved'
                existing_alert.resolved_at = timezone.now()
                existing_alert.save()
                logger.info(f"Resolved disk read alert for {metrics.server.name} - Disk read performance back to normal ({avg_read_ms:.1f}ms)")
        
        return alerts
    
    def _check_disk_write_performance(self, metrics):
        """Check disk write performance and generate alerts if needed"""
        alerts = []
        avg_write_ms = metrics.avg_disk_write_ms
        
        if avg_write_ms >= self.thresholds['avg_disk_write_ms']['critical']:
            alert = self._create_alert(
                server=metrics.server,
                alert_type='disk_write_slow',
                severity='critical',
                title=f'Critical Disk Write Performance - {metrics.server.name}',
                description=f'Average disk write time is {avg_write_ms:.1f}ms, exceeding critical threshold of {self.thresholds["avg_disk_write_ms"]["critical"]}ms',
                threshold_value=self.thresholds['avg_disk_write_ms']['critical'],
                current_value=avg_write_ms
            )
            if alert:
                alerts.append(alert)
        elif avg_write_ms >= self.thresholds['avg_disk_write_ms']['warning']:
            alert = self._create_alert(
                server=metrics.server,
                alert_type='disk_write_slow',
                severity='medium',
                title=f'Slow Disk Write Performance - {metrics.server.name}',
                description=f'Average disk write time is {avg_write_ms:.1f}ms, exceeding warning threshold of {self.thresholds["avg_disk_write_ms"]["warning"]}ms',
                threshold_value=self.thresholds['avg_disk_write_ms']['warning'],
                current_value=avg_write_ms
            )
            if alert:
                alerts.append(alert)
        else:
            # Resolve any existing disk write alerts if disk write performance is back to normal
            existing_alerts = DatabaseAlert.objects.filter(
                server=metrics.server,
                alert_type='disk_write_slow',
                status='active'
            )
            for existing_alert in existing_alerts:
                existing_alert.status = 'resolved'
                existing_alert.resolved_at = timezone.now()
                existing_alert.save()
                logger.info(f"Resolved disk write alert for {metrics.server.name} - Disk write performance back to normal ({avg_write_ms:.1f}ms)")
        
        return alerts
    
    def _create_alert(self, server, alert_type, severity, title, description, threshold_value, current_value):
        """Create a new alert with cooldown protection"""
        try:
            # Check if there's a recent alert of the same type
            if self._has_recent_alert(server, alert_type, severity):
                logger.info(f"Skipping {severity} {alert_type} alert for {server.name} - recent alert exists (cooldown period: {self.ALERT_COOLDOWN_MINUTES} minutes)")
                return None
            
            alert = DatabaseAlert.objects.create(
                server=server,
                alert_type=alert_type,
                severity=severity,
                title=title,
                description=description,
                threshold_value=threshold_value,
                current_value=current_value,
                status='active'
            )
            logger.info(f"Created {severity} alert: {title} for {server.name}")
            return alert
        except Exception as e:
            logger.error(f"Error creating alert for {server.name}: {str(e)}")
            return None
    
    def generate_alerts_for_all_servers(self):
        """Generate alerts for all servers based on their latest metrics"""
        alerts_created = []
        
        servers = DatabaseServer.objects.filter(is_active=True)
        
        for server in servers:
            try:
                # Get the latest metrics for this server
                latest_metrics = SQLServerMetrics.objects.filter(
                    server=server
                ).order_by('-timestamp').first()
                
                if latest_metrics:
                    # Check if metrics are recent (within last 30 minutes)
                    if timezone.now() - latest_metrics.timestamp <= timedelta(minutes=30):
                        server_alerts = self.generate_alerts_for_metrics(latest_metrics)
                        alerts_created.extend(server_alerts)
                    else:
                        logger.warning(f"Metrics for {server.name} are stale ({timezone.now() - latest_metrics.timestamp})")
                else:
                    logger.warning(f"No metrics found for {server.name}")
                    
            except Exception as e:
                logger.error(f"Error generating alerts for {server.name}: {str(e)}")
        
        logger.info(f"Generated {len(alerts_created)} total alerts for all servers")
        return alerts_created 