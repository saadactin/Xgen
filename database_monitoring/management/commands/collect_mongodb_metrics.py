from django.core.management.base import BaseCommand
from django.utils import timezone
from database_monitoring.models import DatabaseServer
from database_monitoring.utils import get_database_connector
import logging

logger = logging.getLogger(__name__)

class Command(BaseCommand):
    help = 'Collect metrics from all configured MongoDB server instances'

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
            self.stdout.write(f"🚀 Starting MongoDB metrics collection at {timezone.now()}")
        
        if server_id:
            # Collect metrics for specific server
            try:
                server = DatabaseServer.objects.get(id=server_id, database_type__name='mongodb')
                success, error = self.collect_server_metrics(server, verbose)
                
                if success:
                    self.stdout.write(
                        self.style.SUCCESS(f'✅ Successfully collected MongoDB metrics for {server.name}')
                    )
                else:
                    self.stdout.write(
                        self.style.ERROR(f'❌ Failed to collect MongoDB metrics for {server.name}: {error}')
                    )
            except DatabaseServer.DoesNotExist:
                self.stdout.write(
                    self.style.ERROR(f'❌ MongoDB server with ID {server_id} not found')
                )
        else:
            # Collect metrics for all MongoDB servers
            mongodb_servers = DatabaseServer.objects.filter(
                database_type__name='mongodb', 
                is_active=True
            )
            
            if not mongodb_servers.exists():
                self.stdout.write(
                    self.style.WARNING('⚠️ No active MongoDB servers found')
                )
                return
            
            success_count = 0
            total_count = mongodb_servers.count()
            
            for server in mongodb_servers:
                success, error = self.collect_server_metrics(server, verbose)
                if success:
                    success_count += 1
                elif verbose:
                    self.stdout.write(
                        self.style.WARNING(f'⚠️ Failed to collect metrics for {server.name}: {error}')
                    )
            
            self.stdout.write(
                self.style.SUCCESS(
                    f'📊 MongoDB metrics collection completed: {success_count}/{total_count} servers successful'
                )
            )

    def collect_server_metrics(self, server, verbose=False):
        """Collect metrics for a single MongoDB server"""
        try:
            if verbose:
                self.stdout.write(f"🔄 Connecting to MongoDB server: {server.name}")
            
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
                self.stdout.write(f"📊 MongoDB metrics collected for {server.name}:")
                self.stdout.write(f"  🔗 Connections: {metrics.current_connections}/{metrics.current_connections + metrics.available_connections}")
                self.stdout.write(f"  💾 Memory (resident): {metrics.resident_memory_mb:.2f} MB")
                self.stdout.write(f"  📈 Operations: I:{metrics.insert_operations} Q:{metrics.query_operations} U:{metrics.update_operations}")
                self.stdout.write(f"  🗃️ Total size: {metrics.total_size_mb:.2f} MB")
                if metrics.replication_set_name:
                    self.stdout.write(f"  🔄 Replica set: {metrics.replication_set_name}")
                    self.stdout.write(f"  👑 Master: {metrics.is_master}, Secondary: {metrics.is_secondary}")
                if metrics.is_shard:
                    self.stdout.write(f"  🎯 Sharded cluster: {metrics.chunks_count} chunks")
            
            # Update server status to online
            server.status = 'online'
            server.last_monitored = timezone.now()
            server.save(update_fields=['status', 'last_monitored'])
            
            return True, "Success"
            
        except Exception as e:
            logger.error(f"Failed to collect MongoDB metrics for {server.name}: {str(e)}")
            
            # Update server status to error
            server.status = 'error'
            server.last_monitored = timezone.now()
            server.save(update_fields=['status', 'last_monitored'])
            
            return False, str(e)