from django.core.management.base import BaseCommand
from django.utils import timezone
import logging

logger = logging.getLogger(__name__)

class Command(BaseCommand):
    help = 'Start ActMon monitoring services manually'

    def add_arguments(self, parser):
        parser.add_argument(
            '--check-status',
            action='store_true',
            help='Check current server status after starting services',
        )
        parser.add_argument(
            '--force',
            action='store_true',
            help='Force restart of monitoring services',
        )

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('🚀 Starting ActMon monitoring services...'))
        
        try:
            # Start the scheduler
            from database_monitoring import scheduler
            if options['force'] and scheduler.scheduler and scheduler.scheduler.running:
                self.stdout.write('🔄 Stopping existing scheduler...')
                scheduler.scheduler.shutdown()
                scheduler.scheduler = None
            
            scheduler.start()
            self.stdout.write(self.style.SUCCESS('✅ Scheduler started successfully'))
            
            # Start the monitoring service
            from database_monitoring.monitoring_service import monitoring_service
            if options['force'] and monitoring_service.is_running:
                self.stdout.write('🔄 Stopping existing monitoring service...')
                monitoring_service.stop()
            
            if not monitoring_service.is_running:
                monitoring_service.start()
                self.stdout.write(self.style.SUCCESS('✅ Database monitoring service started'))
            else:
                self.stdout.write(self.style.WARNING('⚠️  Database monitoring service already running'))
            
            # Check current status if requested
            if options['check_status']:
                self.stdout.write('\n📊 Checking current server status...')
                from database_monitoring.models import DatabaseServer
                from database_monitoring.utils import SQLServerConnector
                
                servers = DatabaseServer.objects.filter(is_active=True)
                if not servers.exists():
                    self.stdout.write(self.style.WARNING('⚠️  No active servers found'))
                    return
                
                online_count = 0
                for server in servers:
                    try:
                        connector = SQLServerConnector(server)
                        success, message = connector.test_connection()
                        
                        if success:
                            status_icon = '🟢'
                            status_text = 'ONLINE'
                            online_count += 1
                        else:
                            status_icon = '🔴'
                            status_text = 'OFFLINE'
                        
                        self.stdout.write(f'{status_icon} {server.name}: {status_text}')
                        
                    except Exception as e:
                        self.stdout.write(f'🟡 {server.name}: ERROR - {str(e)}')
                
                self.stdout.write(f'\n📈 Summary: {online_count}/{servers.count()} servers online')
            
            self.stdout.write(self.style.SUCCESS('\n✅ ActMon monitoring services are now running!'))
            self.stdout.write('📊 Services:')
            self.stdout.write('   - Metrics collection: every 10 minutes')
            self.stdout.write('   - Server status monitoring: every 5 minutes')
            self.stdout.write('   - Real-time monitoring service: active')
            
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'❌ Failed to start monitoring services: {str(e)}'))
            logger.error(f'Failed to start monitoring services: {str(e)}') 