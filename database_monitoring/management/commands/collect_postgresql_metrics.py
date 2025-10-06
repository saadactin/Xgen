from django.core.management.base import BaseCommand
from django.utils import timezone
from database_monitoring.models import DatabaseServer
from database_monitoring.utils import get_database_connector
import logging

logger = logging.getLogger(__name__)

class Command(BaseCommand):
    help = 'Collect metrics from all configured PostgreSQL server instances'

    def add_arguments(self, parser):
        parser.add_argument(
            '--server-id',
            type=str,
            help='Collect metrics for a specific server only',
        )
        parser.add_argument(
            '--verbose',
            action='store_true',
            help='Enable verbose output',
        )
        parser.add_argument(
            '--once',
            action='store_true',
            help='Run collection once and exit',
        )

    def handle(self, *args, **options):
        verbose = options['verbose']
        server_id = options.get('server_id')
        
        if verbose:
            self.stdout.write(f"🚀 Starting PostgreSQL metrics collection at {timezone.now()}")
        
        if server_id:
            # Collect metrics for specific server
            try:
                server = DatabaseServer.objects.get(id=server_id, database_type__name='postgresql')
                success, error = self.collect_server_metrics(server, verbose)
                
                if success:
                    self.stdout.write(
                        self.style.SUCCESS(f'✅ Successfully collected PostgreSQL metrics for {server.name}')
                    )
                else:
                    self.stdout.write(
                        self.style.ERROR(f'❌ Failed to collect PostgreSQL metrics for {server.name}: {error}')
                    )
            except DatabaseServer.DoesNotExist:
                self.stdout.write(
                    self.style.ERROR(f'❌ PostgreSQL server with ID {server_id} not found')
                )
        else:
            # Collect metrics for all PostgreSQL servers
            postgresql_servers = DatabaseServer.objects.filter(
                database_type__name='postgresql', 
                is_active=True
            )
            
            if not postgresql_servers.exists():
                self.stdout.write(
                    self.style.WARNING('⚠️ No active PostgreSQL servers found')
                )
                return
            
            success_count = 0
            total_count = postgresql_servers.count()
            
            for server in postgresql_servers:
                success, error = self.collect_server_metrics(server, verbose)
                if success:
                    success_count += 1
                elif verbose:
                    self.stdout.write(
                        self.style.WARNING(f'⚠️ Failed to collect metrics for {server.name}: {error}')
                    )
            
            self.stdout.write(
                self.style.SUCCESS(
                    f'📊 PostgreSQL metrics collection completed: {success_count}/{total_count} servers successful'
                )
            )

    def collect_server_metrics(self, server, verbose=False):
        """Collect metrics for a single PostgreSQL server"""
        try:
            if verbose:
                self.stdout.write(f"🔄 Connecting to PostgreSQL server: {server.name}")
            
            connector = get_database_connector(server)
            
            # Test connection first
            connection_success, connection_message = connector.test_connection()
            if not connection_success:
                return False, connection_message
            
            if verbose:
                self.stdout.write(f"✅ Connection successful for {server.name}")
            
            # Collect metrics
            metrics = connector.collect_metrics()
            
            if verbose:
                self.stdout.write(f"📊 PostgreSQL metrics collected for {server.name}:")
                self.stdout.write(f"  🔗 Connections: {metrics.active_connections}/{metrics.max_connections}")
                self.stdout.write(f"  💾 Buffer hit ratio: {metrics.buffer_hit_ratio:.2f}%")
                self.stdout.write(f"  🔐 Locks waiting: {metrics.locks_waiting}")
                self.stdout.write(f"  📝 WAL files: {metrics.wal_files}")
            
            # Update server status to online
            server.status = 'online'
            server.last_monitored = timezone.now()
            server.save(update_fields=['status', 'last_monitored'])
            
            return True, "Success"
            
        except Exception as e:
            logger.error(f"Failed to collect PostgreSQL metrics for {server.name}: {str(e)}")
            
            # Update server status to error
            server.status = 'error'
            server.last_monitored = timezone.now()
            server.save(update_fields=['status', 'last_monitored'])
            
            return False, str(e)