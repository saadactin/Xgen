from django.core.management.base import BaseCommand
from django.utils import timezone
from database_monitoring.models import DatabaseServer
from database_monitoring.utils import SQLServerConnector, collect_all_metrics
import logging

logger = logging.getLogger(__name__)

class Command(BaseCommand):
    help = 'Collect metrics from all configured SQL Server instances'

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

    def handle(self, *args, **options):
        verbose = options['verbose']
        server_id = options.get('server_id')
        
        if verbose:
            self.stdout.write(f"Starting metrics collection at {timezone.now()}")
        
        if server_id:
            # Collect metrics for specific server
            try:
                server = DatabaseServer.objects.get(id=server_id)
                connector = SQLServerConnector(server)
                
                # Collect server metrics
                metrics = connector.collect_metrics()
                
                self.stdout.write(
                    self.style.SUCCESS(
                        f'Successfully collected server metrics for {server.name}'
                    )
                )
                
                if verbose:
                    self.stdout.write(f"  CPU: {metrics.cpu_usage_percent}%")
                    self.stdout.write(f"  Memory: {metrics.memory_usage_mb}/{metrics.total_memory_mb} MB")
                    self.stdout.write(f"  Connections: {metrics.user_connections}")
                    
                # Also collect query performance data for problem categories
                try:
                    queries_collected = connector.collect_query_performance()
                    self.stdout.write(
                        self.style.SUCCESS(f'Collected {queries_collected} query performance records for {server.name}')
                    )
                    if verbose and queries_collected > 0:
                        self.stdout.write(f"  Query data will be available in Top Problem Categories")
                except Exception as qe:
                    self.stdout.write(
                        self.style.WARNING(f'Failed to collect query data for {server.name}: {qe}')
                    )
                    self.stdout.write(f"  Server metrics were collected successfully, but query analysis may be limited")
            except DatabaseServer.DoesNotExist:
                self.stdout.write(
                    self.style.ERROR(f'Server with ID {server_id} not found')
                )
            except Exception as e:
                self.stdout.write(
                    self.style.ERROR(f'Failed to collect metrics for server {server_id}: {str(e)}')
                )
        else:
            # Collect metrics for all servers
            results = collect_all_metrics()
            
            success_count = sum(1 for r in results if r['success'])
            total_count = len(results)
            total_queries = sum(r.get('queries_collected', 0) for r in results if r['success'])
            
            self.stdout.write(
                self.style.SUCCESS(
                    f'Metrics collection completed: {success_count}/{total_count} servers successful'
                )
            )
            
            if total_queries > 0:
                self.stdout.write(
                    self.style.SUCCESS(
                        f'Query performance collection: {total_queries} total queries collected'
                    )
                )
            
            if verbose:
                for result in results:
                    if result['success']:
                        metrics = result['metrics']
                        queries = result.get('queries_collected', 0)
                        self.stdout.write(
                            f"[OK] {result['server']}: "
                            f"CPU {metrics.cpu_usage_percent}%, "
                            f"Memory {metrics.memory_usage_mb}MB, "
                            f"Connections {metrics.user_connections}"
                            f"{f', Queries {queries}' if queries > 0 else ''}"
                        )
                    else:
                        self.stdout.write(
                            self.style.WARNING(
                                f"[ERROR] {result['server']}: {result['error']}"
                            )
                        ) 