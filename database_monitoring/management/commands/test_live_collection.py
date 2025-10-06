from django.core.management.base import BaseCommand
from django.utils import timezone
from database_monitoring.models import DatabaseServer
from database_monitoring.utils import SQLServerConnector
import logging

logger = logging.getLogger(__name__)

class Command(BaseCommand):
    help = 'Test live data collection from SQL Server (no sample data)'

    def add_arguments(self, parser):
        parser.add_argument(
            '--server-id',
            type=str,
            help='Test specific server by ID',
        )
        parser.add_argument(
            '--test-connection',
            action='store_true',
            help='Only test connection without collecting data',
        )

    def handle(self, *args, **options):
        server_id = options.get('server_id')
        test_only = options['test_connection']
        
        if server_id:
            try:
                server = DatabaseServer.objects.get(id=server_id)
                servers = [server]
            except DatabaseServer.DoesNotExist:
                self.stdout.write(
                    self.style.ERROR(f'Server with ID {server_id} not found')
                )
                return
        else:
            servers = DatabaseServer.objects.all()
            
        if not servers:
            self.stdout.write(
                self.style.ERROR('No database servers found. Please add a server first.')
            )
            return
        
        self.stdout.write(f"Testing live data collection for {len(servers)} server(s)...")
        
        for server in servers:
            self.stdout.write(f"\n🔍 Testing server: {server.name}")
            self.stdout.write(f"   Connection: {server.hostname}:{server.port}")
            self.stdout.write(f"   Database Type: {server.database_type.display_name}")
            
            try:
                connector = SQLServerConnector(server)
                
                # Show connection details for debugging
                self.stdout.write(f"   Connection details:")
                connection_info = connector._build_connection_string()
                self.stdout.write(f"   Driver: {connection_info['driver']}")
                if connection_info['driver'] == 'pyodbc':
                    # Show connection string but hide password
                    conn_str = connection_info['connection_string']
                    safe_conn_str = conn_str.replace(f"PWD={server.password}", "PWD=***")
                    self.stdout.write(f"   Connection String: {safe_conn_str}")
                
                # Test connection
                self.stdout.write("   📡 Testing connection...")
                success, message = connector.test_connection()
                if success:
                    self.stdout.write(
                        self.style.SUCCESS("   ✅ Connection successful!")
                    )
                    self.stdout.write(f"   📋 {message}")
                    
                    if not test_only:
                        # Collect live metrics
                        self.stdout.write("   📊 Collecting live metrics...")
                        try:
                            metrics = connector.collect_metrics()
                            self.stdout.write(
                                self.style.SUCCESS(
                                    f"   ✅ Metrics collected - CPU: {metrics.cpu_usage_percent}%, "
                                    f"Memory: {metrics.memory_usage_mb}/{metrics.total_memory_mb}MB, "
                                    f"Connections: {metrics.user_connections}"
                                )
                            )
                            
                            # Collect query performance data
                            self.stdout.write("   🔍 Collecting live query data...")
                            try:
                                queries_collected = connector.collect_query_performance()
                                self.stdout.write(
                                    self.style.SUCCESS(
                                        f"   ✅ Query data collected - {queries_collected} queries found"
                                    )
                                )
                                
                                if queries_collected > 0:
                                    self.stdout.write(
                                        self.style.SUCCESS(
                                            "   🎯 Live drill-down data is now available!"
                                        )
                                    )
                                else:
                                    self.stdout.write(
                                        self.style.WARNING(
                                            "   ⚠️  No recent queries found. Execute some queries on your SQL Server and try again."
                                        )
                                    )
                            except Exception as qe:
                                self.stdout.write(
                                    self.style.WARNING(f"   ⚠️  Query collection failed: {str(qe)}")
                                )
                        except Exception as me:
                            self.stdout.write(
                                self.style.ERROR(f"   ❌ Metrics collection failed: {str(me)}")
                            )
                else:
                    self.stdout.write(
                        self.style.ERROR("   ❌ Connection failed!")
                    )
                    self.stdout.write(f"   📋 Error details: {message}")
                    
                    # Provide troubleshooting suggestions
                    self.stdout.write("\n   🔧 Troubleshooting suggestions:")
                    self.stdout.write("   • Check if SQL Server is running and accessible")
                    self.stdout.write("   • Verify hostname and port are correct")
                    self.stdout.write("   • Ensure SQL Server authentication is enabled")
                    self.stdout.write("   • Check firewall settings for the port")
                    self.stdout.write("   • Verify username and password are correct")
                    
            except Exception as e:
                self.stdout.write(
                    self.style.ERROR(f"   ❌ Error: {str(e)}")
                )
        
        if not test_only:
            self.stdout.write(
                self.style.SUCCESS(
                    "\n🎯 Live data collection test completed! "
                    "You can now use the drill-down functionality with real data."
                )
            )
        else:
            self.stdout.write(
                self.style.SUCCESS("\n📡 Connection test completed!")
            ) 