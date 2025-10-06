from django.core.management.base import BaseCommand
from django.utils import timezone
from django.db import transaction
from database_monitoring.models import DatabaseServer
from database_monitoring.monitoring_service import DatabaseMonitoringService
# from database_monitoring.services.metric_collector import MetricCollector  # Commented out - file doesn't exist
import threading
import time
import logging
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)

class Command(BaseCommand):
    help = 'Start monitoring services automatically in background'

    def add_arguments(self, parser):
        parser.add_argument(
            '--interval',
            type=int,
            default=5,
            help='Monitoring interval in minutes (default: 5)'
        )
        parser.add_argument(
            '--daemon',
            action='store_true',
            help='Run as daemon process'
        )

    def handle(self, *args, **options):
        interval = options['interval']
        daemon = options['daemon']
        
        self.stdout.write(
            self.style.SUCCESS(f'🚀 Starting automatic monitoring service...')
        )
        self.stdout.write(f'📊 Interval: {interval} minutes')
        self.stdout.write(f'🎯 Mode: {"Daemon" if daemon else "Background thread"}')
        
        if daemon:
            self.run_as_daemon(interval)
        else:
            self.run_as_background_thread(interval)

    def run_as_background_thread(self, interval):
        """Run monitoring as a background thread"""
        def monitoring_worker():
            self.stdout.write('🔄 Starting monitoring worker thread...')
            
            monitoring_service = DatabaseMonitoringService()
            # metric_collector = MetricCollector()  # Commented out - class doesn't exist
            
            while True:
                try:
                    # Update server status
                    self.update_server_status(monitoring_service)
                    
                                    # Collect metrics
                # self.collect_metrics(metric_collector)  # Commented out - MetricCollector doesn't exist
                    
                    # Wait for next cycle
                    time.sleep(interval * 60)
                    
                except KeyboardInterrupt:
                    self.stdout.write('⏹️ Monitoring worker stopped by user')
                    break
                except Exception as e:
                    logger.error(f"Error in monitoring worker: {str(e)}")
                    self.stdout.write(f'❌ Error in monitoring worker: {str(e)}')
                    time.sleep(60)  # Wait 1 minute before retrying
        
        # Start monitoring thread
        monitoring_thread = threading.Thread(target=monitoring_worker, daemon=True)
        monitoring_thread.start()
        
        self.stdout.write(
            self.style.SUCCESS('✅ Monitoring service started in background thread')
        )
        self.stdout.write('💡 The monitoring will continue running in the background')
        self.stdout.write('🛑 To stop, use Ctrl+C or restart the Django application')

    def run_as_daemon(self, interval):
        """Run monitoring as a daemon process"""
        self.stdout.write('🔄 Starting monitoring daemon...')
        
        monitoring_service = DatabaseMonitoringService()
        # metric_collector = MetricCollector()  # Commented out - class doesn't exist
        
        cycle_count = 0
        
        while True:
            try:
                cycle_count += 1
                current_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                
                self.stdout.write(f'📊 Cycle {cycle_count} - {current_time}')
                
                # Update server status
                self.update_server_status(monitoring_service)
                
                # Collect metrics
                # self.collect_metrics(metric_collector)  # Commented out - MetricCollector doesn't exist
                
                self.stdout.write(f'⏰ Waiting {interval} minutes until next cycle...')
                time.sleep(interval * 60)
                
            except KeyboardInterrupt:
                self.stdout.write('⏹️ Monitoring daemon stopped by user')
                break
            except Exception as e:
                logger.error(f"Error in monitoring daemon: {str(e)}")
                self.stdout.write(f'❌ Error in monitoring daemon: {str(e)}')
                time.sleep(60)  # Wait 1 minute before retrying

    def update_server_status(self, monitoring_service):
        """Update status of all servers"""
        try:
            servers = DatabaseServer.objects.filter(is_active=True)
            self.stdout.write(f'🔍 Checking {servers.count()} server(s)...')
            
            online_count = 0
            for server in servers:
                try:
                    # Test connection
                    is_online = monitoring_service.test_server_connection(server)
                    
                    # Update status
                    with transaction.atomic():
                        if is_online:
                            server.status = 'online'
                            server.last_online = timezone.now()
                            online_count += 1
                            self.stdout.write(f'   ✅ {server.name}: ONLINE')
                        else:
                            server.status = 'offline'
                            self.stdout.write(f'   ❌ {server.name}: OFFLINE')
                        server.save()
                        
                except Exception as e:
                    logger.error(f"Error checking server {server.name}: {str(e)}")
                    with transaction.atomic():
                        server.status = 'error'
                        server.save()
                    self.stdout.write(f'   ⚠️ {server.name}: ERROR - {str(e)}')
            
            self.stdout.write(f'📈 Status Summary: {online_count}/{servers.count()} online')
            
        except Exception as e:
            logger.error(f"Error updating server status: {str(e)}")
            self.stdout.write(f'❌ Error updating server status: {str(e)}')

    def collect_metrics(self, metric_collector):
        """Collect metrics for all online servers"""
        try:
            online_servers = DatabaseServer.objects.filter(status='online', is_active=True)
            
            if not online_servers.exists():
                self.stdout.write('ℹ️ No online servers to collect metrics from')
                return
            
            self.stdout.write(f'📊 Collecting metrics for {online_servers.count()} server(s)...')
            
            for server in online_servers:
                try:
                    # Collect SQL Server metrics
                    metric_collector.collect_sqlserver_metrics(server)
                    self.stdout.write(f'   ✓ Collected metrics for {server.name}')
                    
                except Exception as e:
                    logger.error(f"Error collecting metrics for {server.name}: {str(e)}")
                    self.stdout.write(f'   ❌ Error collecting metrics for {server.name}: {str(e)}')
            
            self.stdout.write('✅ Metrics collection completed')
            
        except Exception as e:
            logger.error(f"Error collecting metrics: {str(e)}")
            self.stdout.write(f'❌ Error collecting metrics: {str(e)}') 