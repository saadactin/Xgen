from django.core.management.base import BaseCommand
from database_monitoring.models import DatabaseServer, Database
from database_monitoring.utils import SQLServerConnector
import logging

logger = logging.getLogger(__name__)

class Command(BaseCommand):
    help = 'Test database metrics collection for debugging overflow issues'

    def add_arguments(self, parser):
        parser.add_argument('--server-id', type=str, help='Specific server ID to test')
        parser.add_argument('--database-name', type=str, help='Specific database name to test')

    def handle(self, *args, **options):
        self.stdout.write("🧪 Testing Database Metrics Collection...")
        
        try:
            if options['server_id']:
                servers = DatabaseServer.objects.filter(id=options['server_id'])
            else:
                servers = DatabaseServer.objects.filter(status='online')
            
            for server in servers:
                self.stdout.write(f"\n📊 Testing server: {server.name}")
                connector = SQLServerConnector(server)
                
                # Test connection first
                try:
                    result = connector.test_connection()
                    if not result['success']:
                        self.stdout.write(f"❌ Connection failed: {result['message']}")
                        continue
                    else:
                        self.stdout.write(f"✅ Connection successful")
                except Exception as e:
                    self.stdout.write(f"❌ Connection error: {str(e)}")
                    continue
                
                # Get databases for this server
                databases = server.databases.filter(is_online=True)
                if options['database_name']:
                    databases = databases.filter(name=options['database_name'])
                
                for database in databases:
                    self.stdout.write(f"\n  🗃️ Testing database: {database.name}")
                    
                    try:
                        # Test database metrics collection
                        db_metrics = connector.collect_database_specific_metrics(database)
                        if db_metrics:
                            self.stdout.write(f"    ✅ Database metrics collected successfully")
                            self.stdout.write(f"       Sessions: {db_metrics.current_sessions}")
                            self.stdout.write(f"       DB Size: {db_metrics.database_size_mb:.2f} MB")
                        else:
                            self.stdout.write(f"    ⚠️ No metrics returned")
                            
                    except Exception as e:
                        error_msg = str(e)
                        self.stdout.write(f"    ❌ Failed to collect database metrics")
                        
                        if "Arithmetic overflow" in error_msg or "8115" in error_msg:
                            self.stdout.write(f"    🔍 ARITHMETIC OVERFLOW DETECTED")
                            self.stdout.write(f"       This indicates SQL Server performance counters have values too large for INT")
                            self.stdout.write(f"       Error: {error_msg}")
                            self.stdout.write(f"       Solution: Use BIGINT casting in SQL or safe type conversion")
                        else:
                            self.stdout.write(f"       Error: {error_msg}")
                        
                        # Continue with other databases
                        continue
                    
                    try:
                        # Test wait stats collection
                        wait_count = connector.collect_database_wait_stats(database)
                        self.stdout.write(f"    ✅ Wait stats collected: {wait_count} records")
                        
                    except Exception as e:
                        self.stdout.write(f"    ❌ Wait stats failed: {str(e)}")
                    
                    try:
                        # Test blocking info collection
                        block_count = connector.collect_database_blocking_info(database)
                        self.stdout.write(f"    ✅ Blocking info collected: {block_count} records")
                        
                    except Exception as e:
                        self.stdout.write(f"    ❌ Blocking info failed: {str(e)}")
            
            self.stdout.write(f"\n🎯 Database metrics collection test completed!")
            
        except Exception as e:
            self.stdout.write(f"❌ Test failed: {str(e)}")
            raise e 