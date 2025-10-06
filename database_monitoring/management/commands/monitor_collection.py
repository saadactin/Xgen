from django.core.management.base import BaseCommand
from django.utils import timezone
from database_monitoring.models import DatabaseServer
from database_monitoring.utils import SQLServerConnector
import time
import logging

# Set up logging to show real-time output
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class Command(BaseCommand):
    help = 'Monitor query performance collection with detailed progress information'
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--server',
            type=str,
            help='Specific server name to monitor (optional)',
        )
        parser.add_argument(
            '--timeout',
            type=int,
            default=300,
            help='Timeout in seconds (default: 300)',
        )
    
    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('🔍 Starting query performance collection monitoring...'))
        
        # Get servers to monitor
        if options['server']:
            servers = DatabaseServer.objects.filter(name=options['server'])
            if not servers.exists():
                self.stdout.write(self.style.ERROR(f'❌ Server "{options["server"]}" not found'))
                return
        else:
            servers = DatabaseServer.objects.filter(status='online')
        
        if not servers.exists():
            self.stdout.write(self.style.ERROR('❌ No online servers found'))
            return
        
        self.stdout.write(f'📊 Monitoring {servers.count()} server(s)...')
        
        for server in servers:
            self.stdout.write(f'\n🔄 Processing server: {server.name}')
            self.stdout.write(f'   Host: {server.hostname}:{server.port}')
            
            try:
                connector = SQLServerConnector(server)
                start_time = time.time()
                
                # Test connection first
                self.stdout.write('   ⏱️  Testing connection...')
                success, message = connector.test_connection()
                if not success:
                    self.stdout.write(self.style.ERROR(f'   ❌ Connection failed: {message}'))
                    continue
                
                conn_time = time.time() - start_time
                self.stdout.write(f'   ✅ Connected in {conn_time:.2f}s')
                
                # Check query count first
                self.stdout.write('   📊 Checking query count...')
                conn = connector._get_connection()
                cursor = conn.cursor()
                
                count_sql = """
                SELECT COUNT(*) as total_queries
                FROM sys.dm_exec_query_stats qs
                WHERE qs.last_execution_time >= DATEADD(hour, -24, GETDATE())
                  AND qs.execution_count > 0
                """
                cursor.execute(count_sql)
                total_queries = cursor.fetchone()[0]
                self.stdout.write(f'   📈 Found {total_queries:,} queries in last 24 hours')
                
                if total_queries > 50000:
                    self.stdout.write(self.style.WARNING(f'   ⚠️  LARGE DATASET! This will take longer...'))
                elif total_queries > 10000:
                    self.stdout.write(self.style.WARNING(f'   ⚠️  Moderate dataset - expect 30-60 seconds'))
                else:
                    self.stdout.write(f'   ✅ Reasonable dataset size')
                
                # Check for potential problems
                self.stdout.write('   🔍 Checking for data quality issues...')
                problem_sql = """
                SELECT 
                    COUNT(*) as overflow_queries,
                    MAX(execution_count) as max_executions,
                    MAX(total_worker_time/1000000.0) as max_cpu_seconds
                FROM sys.dm_exec_query_stats qs
                WHERE qs.last_execution_time >= DATEADD(hour, -24, GETDATE())
                  AND (qs.execution_count >= 100000 
                       OR qs.total_worker_time >= 3600000000000  -- >1 hour total CPU
                       OR qs.execution_count >= 2147483647)
                """
                cursor.execute(problem_sql)
                row = cursor.fetchone()
                overflow_count = row[0]
                max_executions = row[1] or 0
                max_cpu_seconds = row[2] or 0
                
                if overflow_count > 0:
                    self.stdout.write(self.style.WARNING(f'   ⚠️  Found {overflow_count} potentially corrupted queries'))
                    self.stdout.write(f'   📊 Max executions: {max_executions:,}')
                    self.stdout.write(f'   ⏱️  Max CPU time: {max_cpu_seconds:.1f} seconds')
                
                cursor.close()
                conn.close()
                
                # Now run the actual collection with timeout monitoring
                self.stdout.write('   🚀 Starting query performance collection...')
                collection_start = time.time()
                
                try:
                    # Run collection with timeout
                    queries_collected = self._run_with_timeout(
                        connector.collect_query_performance,
                        options['timeout']
                    )
                    
                    collection_time = time.time() - collection_start
                    self.stdout.write(self.style.SUCCESS(
                        f'   ✅ Collected {queries_collected} queries in {collection_time:.2f}s'
                    ))
                    
                    # Performance analysis
                    if collection_time > 60:
                        self.stdout.write(self.style.WARNING(f'   ⚠️  Slow collection time (>{collection_time:.1f}s)'))
                        if total_queries > 10000:
                            self.stdout.write('   💡 Large dataset is likely cause of slowness')
                        else:
                            self.stdout.write('   💡 Consider checking SQL Server performance')
                    
                except TimeoutError:
                    self.stdout.write(self.style.ERROR(
                        f'   ❌ Collection timed out after {options["timeout"]}s'
                    ))
                    self.stdout.write('   💡 Try reducing the dataset or increasing timeout')
                
            except Exception as e:
                self.stdout.write(self.style.ERROR(f'   [ERROR] Error: {str(e)}'))
        
        self.stdout.write(self.style.SUCCESS('\nMonitoring complete!'))
    
    def _run_with_timeout(self, func, timeout_seconds):
        """Run function with timeout"""
        import signal
        
        def timeout_handler(signum, frame):
            raise TimeoutError(f"Function timed out after {timeout_seconds} seconds")
        
        # Set up timeout (Unix/Linux only)
        try:
            signal.signal(signal.SIGALRM, timeout_handler)
            signal.alarm(timeout_seconds)
            
            result = func()
            
            signal.alarm(0)  # Cancel timeout
            return result
        except AttributeError:
            # Windows doesn't support SIGALRM, just run normally
            return func() 