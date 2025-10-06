from django.core.management.base import BaseCommand
from django.utils import timezone
import time
import logging

logger = logging.getLogger(__name__)

class Command(BaseCommand):
    help = 'Run continuous monitoring for SQL Server instances'

    def add_arguments(self, parser):
        parser.add_argument(
            '--server',
            type=str,
            help='Monitor a specific server by name',
        )
        parser.add_argument(
            '--interval',
            type=int,
            default=10,
            help='Monitoring interval in minutes (default: 10)',
        )
        parser.add_argument(
            '--test-only',
            action='store_true',
            help='Run a single test and exit',
        )
        parser.add_argument(
            '--sql-stats-interval',
            type=int,
            default=10,
            help='SQL statement stats collection interval in minutes (default: 10)',
        )

    def handle(self, *args, **options):
        server_name = options.get('server')
        interval_minutes = options.get('interval')
        sql_stats_interval = options.get('sql_stats_interval')
        test_only = options.get('test_only')
        
        self.stdout.write(self.style.SUCCESS(f'🚀 Starting continuous monitoring...'))
        self.stdout.write(f'📊 Interval: {interval_minutes} minutes')
        self.stdout.write(f'📊 SQL Stats Interval: {sql_stats_interval} minutes')
        
        if server_name:
            self.stdout.write(f'🎯 Target server: {server_name}')
        else:
            self.stdout.write('🎯 Target: All active servers')
        
        try:
            from database_monitoring.models import DatabaseServer
            from database_monitoring.utils import SQLServerConnector
            
            # Get servers to monitor
            if server_name:
                servers = DatabaseServer.objects.filter(name=server_name, is_active=True)
                if not servers.exists():
                    self.stdout.write(self.style.ERROR(f'❌ Server "{server_name}" not found or not active'))
                    return
            else:
                servers = DatabaseServer.objects.filter(is_active=True)
                if not servers.exists():
                    self.stdout.write(self.style.ERROR('❌ No active servers found'))
                    return
            
            self.stdout.write(f'📋 Found {servers.count()} server(s) to monitor')
            
            if test_only:
                self.stdout.write('🧪 Running single test...')
                self._run_monitoring_cycle(servers)
                self.stdout.write(self.style.SUCCESS('✅ Test completed'))
                return
            
            # Continuous monitoring loop
            self.stdout.write('🔄 Starting continuous monitoring loop...')
            self.stdout.write('Press Ctrl+C to stop')
            
            cycle_count = 0
            while True:
                try:
                    cycle_count += 1
                    self.stdout.write(f'\n📊 Cycle {cycle_count} - {timezone.now().strftime("%Y-%m-%d %H:%M:%S")}')
                    
                    self._run_monitoring_cycle(servers)
                    
                    # Wait for next cycle
                    if interval_minutes > 0:
                        self.stdout.write(f'⏰ Waiting {interval_minutes} minutes until next cycle...')
                        time.sleep(interval_minutes * 60)
                    
                except KeyboardInterrupt:
                    self.stdout.write('\n🛑 Monitoring stopped by user')
                    break
                except Exception as e:
                    self.stdout.write(self.style.ERROR(f'❌ Error in monitoring cycle: {e}'))
                    logger.error(f'Error in monitoring cycle: {e}')
                    time.sleep(30)  # Wait 30 seconds before retrying
                    
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'❌ Failed to start monitoring: {e}'))
            logger.error(f'Failed to start monitoring: {e}')

    def _run_monitoring_cycle(self, servers):
        """Run a single monitoring cycle"""
        from database_monitoring.utils import SQLServerConnector
        from django.core.management import call_command
        
        online_count = 0
        metrics_collected = 0
        
        for server in servers:
            try:
                self.stdout.write(f'🔍 Checking {server.name}...')
                
                # Test connection
                connector = SQLServerConnector(server)
                success, message = connector.test_connection()
                
                if success:
                    online_count += 1
                    self.stdout.write(f'   ✅ {server.name}: ONLINE')
                    
                    # Collect metrics for online servers
                    try:
                        metrics = connector.collect_metrics()
                        if metrics:
                            metrics_collected += 1
                            self.stdout.write(f'   📊 Metrics collected')
                        else:
                            self.stdout.write(f'   ⚠️  No metrics collected')
                    except Exception as me:
                        self.stdout.write(f'   ❌ Metrics collection failed: {me}')
                    
                    # Collect SQL statement stats every 10 minutes
                    try:
                        from django.core.management import call_command
                        call_command('collect_sqlserver_metrics', server_id=str(server.id))
                        self.stdout.write(f'   📊 SQL statement stats collected')
                    except Exception as se:
                        self.stdout.write(f'   ❌ SQL stats collection failed: {se}')
                        
                else:
                    self.stdout.write(f'   ❌ {server.name}: OFFLINE - {message}')
                    
            except Exception as e:
                self.stdout.write(f'   💥 {server.name}: ERROR - {e}')
        
        # Summary
        self.stdout.write(f'\n📈 Cycle Summary: {online_count}/{servers.count()} online, {metrics_collected} metrics collected')
        
        # Also run the metrics collection command
        try:
            call_command('collect_sqlserver_metrics')
            self.stdout.write('✅ Metrics collection command completed')
        except Exception as e:
            self.stdout.write(f'❌ Metrics collection command failed: {e}') 