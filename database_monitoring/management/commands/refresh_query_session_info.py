from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import timedelta
from database_monitoring.models import DatabaseServer, DatabaseQuery
from database_monitoring.utils import SQLServerConnector
import logging

logger = logging.getLogger(__name__)

class Command(BaseCommand):
    help = 'Refresh query session information by clearing old data and collecting fresh data'

    def add_arguments(self, parser):
        parser.add_argument(
            '--clear-old',
            action='store_true',
            help='Clear existing query data before collecting fresh data',
        )

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('🔄 Starting query session info refresh...'))
        
        # Get all active servers
        servers = DatabaseServer.objects.filter(is_active=True, status='online')
        
        if not servers.exists():
            self.stdout.write(self.style.WARNING('No online servers found'))
            return
            
        total_queries_cleared = 0
        total_queries_collected = 0
        
        for server in servers:
            self.stdout.write(f'\n📊 Processing server: {server.name}')
            
            if options['clear_old']:
                # Clear old query data for this server
                old_count = DatabaseQuery.objects.filter(server=server).count()
                DatabaseQuery.objects.filter(server=server).delete()
                total_queries_cleared += old_count
                self.stdout.write(f'   🗑️  Cleared {old_count} old query records')
            
            try:
                # Collect fresh query data with improved session info
                connector = SQLServerConnector(server)
                queries_collected = connector.collect_query_performance()
                total_queries_collected += queries_collected
                self.stdout.write(f'   ✅ Collected {queries_collected} fresh query records')
                
            except Exception as e:
                self.stdout.write(
                    self.style.ERROR(f'   ❌ Failed to collect data for {server.name}: {str(e)}')
                )
        
        self.stdout.write(f'\n📈 Summary:')
        if options['clear_old']:
            self.stdout.write(f'   • Cleared: {total_queries_cleared} old query records')
        self.stdout.write(f'   • Collected: {total_queries_collected} fresh query records')
        self.stdout.write(
            self.style.SUCCESS('✅ Query session info refresh completed!')
        ) 