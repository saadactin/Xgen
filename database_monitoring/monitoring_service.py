import threading
import time
import logging
from datetime import datetime, timedelta
from django.utils import timezone
from django.conf import settings
from .models import DatabaseServer
from .utils import SQLServerConnector

logger = logging.getLogger(__name__)

class DatabaseMonitoringService:
    """
    Background service that monitors database servers automatically
    """
    
    def __init__(self):
        self.monitoring_thread = None
        self.stop_event = threading.Event()
        self.is_running = False
        
        # Configuration
        self.check_interval = getattr(settings, 'DB_MONITOR_INTERVAL', 300)  # 5 minutes
        self.metrics_interval = getattr(settings, 'DB_METRICS_INTERVAL', 300)  # 5 minutes
        
    def start(self):
        """Start the monitoring service"""
        if self.is_running:
            logger.warning("Monitoring service is already running")
            return
            
        logger.info("Starting database monitoring service...")
        self.stop_event.clear()
        self.monitoring_thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self.monitoring_thread.start()
        self.is_running = True
        
    def stop(self):
        """Stop the monitoring service"""
        if not self.is_running:
            return
            
        logger.info("Stopping database monitoring service...")
        self.stop_event.set()
        if self.monitoring_thread:
            self.monitoring_thread.join(timeout=10)
        self.is_running = False
        
    def _monitor_loop(self):
        """Main monitoring loop"""
        logger.info("Database monitoring loop started")
        
        while not self.stop_event.is_set():
            try:
                self._check_all_servers()
                
                # Wait for next check or until stop event
                if self.stop_event.wait(timeout=self.check_interval):
                    break
                    
            except Exception as e:
                logger.error(f"Error in monitoring loop: {str(e)}")
                # Continue monitoring even if there's an error
                time.sleep(30)
                
        logger.info("Database monitoring loop stopped")
        
    def _check_all_servers(self):
        """Check status and collect metrics for all servers"""
        servers = DatabaseServer.objects.filter(is_active=True)
        
        if not servers.exists():
            logger.debug("No active servers to monitor")
            return
            
        logger.info(f"Checking {servers.count()} database servers...")
        
        online_count = 0
        metrics_collected = 0
        
        for server in servers:
            try:
                # Check server status
                if self._check_server_status(server):
                    online_count += 1
                    
                    # Collect metrics for online servers
                    if self._collect_server_metrics(server):
                        metrics_collected += 1
                        
            except Exception as e:
                logger.error(f"Error checking server {server.name}: {str(e)}")
                
        logger.info(f"Monitoring complete: {online_count}/{servers.count()} online, {metrics_collected} metrics collected")
        
    def _check_server_status(self, server):
        """Check if a server is online and update its status"""
        try:
            connector = SQLServerConnector(server)
            
            if connector.test_connection():
                if server.status != 'online':
                    server.status = 'online'
                    server.last_monitored = timezone.now()
                    server.save(update_fields=['status', 'last_monitored'])
                    logger.info(f"[OK] {server.name} is now ONLINE")
                return True
            else:
                if server.status != 'offline':
                    server.status = 'offline'
                    server.last_monitored = timezone.now()
                    server.save(update_fields=['status', 'last_monitored'])
                    logger.warning(f"[ERROR] {server.name} is now OFFLINE")
                return False
                
        except Exception as e:
            if server.status != 'error':
                server.status = 'error'
                server.last_monitored = timezone.now()
                server.save(update_fields=['status', 'last_monitored'])
                logger.error(f"[ERROR] {server.name} ERROR: {str(e)}")
            return False
            
    def _collect_server_metrics(self, server):
        """Collect metrics and query performance data for a server"""
        try:
            connector = SQLServerConnector(server)
            
            # Collect server metrics
            metrics = connector.collect_metrics()
            
            if metrics:
                logger.debug(f"[METRICS] {server.name} metrics: CPU={metrics.cpu_usage_percent}%, Memory={metrics.memory_usage_mb}MB")
                
                # Also collect query performance data for problem categories
                try:
                    queries_collected = connector.collect_query_performance()
                    if queries_collected > 0:
                        logger.debug(f"[QUERIES] {server.name} query performance: {queries_collected} queries collected")
                except Exception as qe:
                    logger.warning(f"[QUERIES] Failed to collect query performance for {server.name}: {qe}")
                    # Don't fail the entire collection if query performance fails
                
                # Collect average wait stats (hourly)
                try:
                    avg_wait_collected = connector.collect_sql_average_wait_stats()
                    if avg_wait_collected > 0:
                        logger.debug(f"[AVG_WAIT] {server.name} average wait stats: {avg_wait_collected} records collected")
                except Exception as awe:
                    logger.warning(f"[AVG_WAIT] Failed to collect average wait stats for {server.name}: {awe}")
                    # Don't fail the entire collection if average wait stats fails
                
                return True
            return False
            
        except Exception as e:
            logger.error(f"[METRICS] Failed to collect metrics for {server.name}: {str(e)}")
            return False

    def test_server_connection(self, server):
        """Test connection to a specific server"""
        try:
            connector = SQLServerConnector(server)
            success, message = connector.test_connection()
            return success
        except Exception as e:
            logger.error(f"Error testing connection to {server.name}: {str(e)}")
            return False

# Global service instance
monitoring_service = DatabaseMonitoringService() 