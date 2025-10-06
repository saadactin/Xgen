"""
Management command to store chart data for all active servers
This should be run every minute via cron job
"""
from django.core.management.base import BaseCommand
from django.utils import timezone
from database_monitoring.models import DatabaseServer
from database_monitoring.chart_data_service import ChartDataService
import logging

logger = logging.getLogger(__name__)

class Command(BaseCommand):
    help = 'Store chart data for all active servers - run every minute'
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--server-id',
            type=str,
            help='Store data for specific server ID only',
        )
        
        parser.add_argument(
            '--cleanup',
            action='store_true',
            help='Clean up old chart data (older than 7 days)',
        )
    
    def handle(self, *args, **options):
        chart_service = ChartDataService()
        
        # Handle cleanup if requested
        if options['cleanup']:
            self.stdout.write('🧹 Cleaning up old chart data...')
            chart_service.cleanup_old_data()
            self.stdout.write(self.style.SUCCESS('✅ Cleanup completed'))
            return
        
        # Get servers to process
        if options['server_id']:
            try:
                servers = [DatabaseServer.objects.get(id=options['server_id'])]
                self.stdout.write(f'📊 Processing specific server: {servers[0].name}')
            except DatabaseServer.DoesNotExist:
                self.stdout.write(self.style.ERROR(f'❌ Server {options["server_id"]} not found'))
                return
        else:
            servers = DatabaseServer.objects.filter(is_active=True)
            self.stdout.write(f'📊 Processing {servers.count()} active servers')
        
        # Store chart data for each server
        success_count = 0
        error_count = 0
        
        for server in servers:
            try:
                self.stdout.write(f'📈 Storing chart data for {server.name}...')
                success = chart_service.store_chart_data_for_server(server.id)
                
                if success:
                    success_count += 1
                    self.stdout.write(self.style.SUCCESS(f'✅ {server.name} - Success'))
                else:
                    error_count += 1
                    self.stdout.write(self.style.WARNING(f'⚠️ {server.name} - No data available'))
                    
            except Exception as e:
                error_count += 1
                self.stdout.write(self.style.ERROR(f'❌ {server.name} - Error: {e}'))
        
        # Summary
        self.stdout.write('\n' + '='*50)
        self.stdout.write(f'📊 Chart Data Storage Summary')
        self.stdout.write(f'   Time: {timezone.now().strftime("%Y-%m-%d %H:%M:%S")}')
        self.stdout.write(f'   Processed: {len(servers)} servers')
        self.stdout.write(f'   Successful: {success_count}')
        self.stdout.write(f'   Errors: {error_count}')
        self.stdout.write('='*50)
        
        if error_count == 0:
            self.stdout.write(self.style.SUCCESS('🎉 All servers processed successfully!'))
        else:
            self.stdout.write(self.style.WARNING(f'⚠️ {error_count} servers had issues')) 