#!/usr/bin/env python
"""
Continuous Monitoring Script for ActMon
Runs monitoring and SQL stats collection every 10 minutes automatically
"""
import os
import sys
import time
import signal
import logging
from datetime import datetime, timedelta
import threading

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
import django
django.setup()

from django.core.management import call_command
from django.utils import timezone
from database_monitoring.models import DatabaseServer
from database_monitoring.monitoring_service import DatabaseMonitoringService

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('continuous_monitor.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class ContinuousMonitor:
    def __init__(self, interval_minutes=10):
        self.interval_minutes = interval_minutes
        self.running = False
        self.monitoring_service = DatabaseMonitoringService()
        
        # Setup signal handlers for graceful shutdown
        signal.signal(signal.SIGINT, self.signal_handler)
        signal.signal(signal.SIGTERM, self.signal_handler)
        
    def signal_handler(self, signum, frame):
        """Handle shutdown signals gracefully"""
        logger.info(f"Received signal {signum}, shutting down gracefully...")
        self.running = False
        
    def start(self):
        """Start the continuous monitoring"""
        logger.info("Starting ActMon Continuous Monitoring Service")
        logger.info(f"Monitoring interval: {self.interval_minutes} minutes")
        logger.info("Press Ctrl+C to stop")
        
        self.running = True
        cycle_count = 0
        
        try:
            while self.running:
                cycle_count += 1
                current_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                
                logger.info(f"\nCycle {cycle_count} - {current_time}")
                
                try:
                    # 1. Update server status
                    self.update_server_status()
                    
                    # 2. Collect metrics and SQL stats for online servers
                    self.collect_metrics_and_sql_stats()
                    
                    # 3. Start monitoring service if not running
                    if not self.monitoring_service.is_running:
                        self.monitoring_service.start()
                        logger.info("Monitoring service started")
                    
                except Exception as e:
                    logger.error(f"Error in monitoring cycle: {e}")
                
                # Wait for next cycle
                if self.running:
                    logger.info(f"Waiting {self.interval_minutes} minutes until next cycle...")
                    # Sleep in smaller intervals to allow graceful shutdown
                    for _ in range(self.interval_minutes * 60):
                        if not self.running:
                            break
                        time.sleep(1)
                        
        except KeyboardInterrupt:
            logger.info("Monitoring stopped by user")
        finally:
            self.cleanup()
            
    def update_server_status(self):
        """Update status of all active servers"""
        try:
            servers = DatabaseServer.objects.filter(is_active=True)
            logger.info(f"Checking {servers.count()} server(s)...")
            
            online_count = 0
            for server in servers:
                try:
                    # Test connection using monitoring service
                    is_online = self.monitoring_service.test_server_connection(server)
                    
                    # Update status
                    if is_online:
                        if server.status != 'online':
                            server.status = 'online'
                            server.last_online = timezone.now()
                            server.save(update_fields=['status', 'last_online'])
                        online_count += 1
                        logger.info(f"   [OK] {server.name}: ONLINE")
                    else:
                        if server.status != 'offline':
                            server.status = 'offline'
                            server.save(update_fields=['status'])
                        logger.info(f"   [ERROR] {server.name}: OFFLINE")
                        
                except Exception as e:
                    logger.error(f"   [WARNING] {server.name}: ERROR - {str(e)}")
                    if server.status != 'error':
                        server.status = 'error'
                        server.save(update_fields=['status'])
            
            logger.info(f"Status Summary: {online_count}/{servers.count()} online")
            
        except Exception as e:
            logger.error(f"Error updating server status: {str(e)}")
            
    def collect_metrics_and_sql_stats(self):
        """Collect metrics and SQL statement stats for online servers"""
        try:
            online_servers = DatabaseServer.objects.filter(status='online', is_active=True)
            
            if not online_servers.exists():
                logger.info("No online servers to collect metrics from")
                return
            
            logger.info(f"Collecting metrics for {online_servers.count()} server(s)...")
            
            for server in online_servers:
                try:
                    # Collect SQL Server metrics (includes SQL statement stats)
                    call_command('collect_sqlserver_metrics', server_id=str(server.id))
                    logger.info(f"   [OK] Collected metrics for {server.name}")
                    
                except Exception as e:
                    logger.error(f"   [ERROR] Error collecting metrics for {server.name}: {str(e)}")
            
            logger.info("Metrics collection completed")
            
        except Exception as e:
            logger.error(f"Error collecting metrics: {str(e)}")
            
    def cleanup(self):
        """Cleanup resources"""
        try:
            if self.monitoring_service.is_running:
                self.monitoring_service.stop()
                logger.info("Monitoring service stopped")
        except Exception as e:
            logger.error(f"Error during cleanup: {e}")
        
        logger.info("Continuous monitoring service stopped")

def main():
    """Main function"""
    import argparse
    
    parser = argparse.ArgumentParser(description='ActMon Continuous Monitoring Service')
    parser.add_argument(
        '--interval',
        type=int,
        default=10,
        help='Monitoring interval in minutes (default: 10)'
    )
    parser.add_argument(
        '--daemon',
        action='store_true',
        help='Run as daemon process'
    )
    
    args = parser.parse_args()
    
    # Create and start the monitor
    monitor = ContinuousMonitor(interval_minutes=args.interval)
    
    if args.daemon:
        # Run as daemon (background process)
        import daemon
        with daemon.DaemonContext():
            monitor.start()
    else:
        # Run in foreground
        monitor.start()

if __name__ == "__main__":
    main() 