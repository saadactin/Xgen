from django.core.management.base import BaseCommand
import pyodbc

class Command(BaseCommand):
    help = 'Test different SQL Server connection methods to find what works'

    def add_arguments(self, parser):
        parser.add_argument('--hostname', type=str, required=True, help='SQL Server hostname')
        parser.add_argument('--port', type=int, default=1433, help='Port number (default: 1433)')
        parser.add_argument('--username', type=str, required=True, help='Username')
        parser.add_argument('--password', type=str, required=True, help='Password')

    def handle(self, *args, **options):
        hostname = options['hostname']
        port = options['port']
        username = options['username']
        password = options['password']
        
        self.stdout.write(f"Testing connection to {hostname}:{port} with user {username}")
        
        # Get available ODBC drivers
        try:
            drivers = pyodbc.drivers()
            self.stdout.write(f"\nAvailable ODBC drivers:")
            for i, driver in enumerate(drivers, 1):
                self.stdout.write(f"  {i}. {driver}")
        except Exception as e:
            self.stdout.write(f"Error getting drivers: {e}")
            return
        
        # Test different connection string formats
        test_configs = [
            {
                'name': 'TCP/IP with comma format',
                'conn_str': f"DRIVER={{ODBC Driver 17 for SQL Server}};SERVER={hostname},{port};DATABASE=master;UID={username};PWD={password};Encrypt=no;TrustServerCertificate=yes"
            },
            {
                'name': 'TCP/IP with colon format',
                'conn_str': f"DRIVER={{ODBC Driver 17 for SQL Server}};SERVER={hostname}:{port};DATABASE=master;UID={username};PWD={password};Encrypt=no;TrustServerCertificate=yes"
            },
            {
                'name': 'Named pipes',
                'conn_str': f"DRIVER={{ODBC Driver 17 for SQL Server}};SERVER={hostname};DATABASE=master;UID={username};PWD={password};Encrypt=no;TrustServerCertificate=yes"
            },
            {
                'name': 'With SQL Server Native Client',
                'conn_str': f"DRIVER={{SQL Server Native Client 11.0}};SERVER={hostname},{port};DATABASE=master;UID={username};PWD={password};Encrypt=no;TrustServerCertificate=yes"
            },
            {
                'name': 'Basic SQL Server driver',
                'conn_str': f"DRIVER={{SQL Server}};SERVER={hostname},{port};DATABASE=master;UID={username};PWD={password};Encrypt=no;TrustServerCertificate=yes"
            }
        ]
        
        for config in test_configs:
            self.stdout.write(f"\n🔍 Testing: {config['name']}")
            safe_conn_str = config['conn_str'].replace(f"PWD={password}", "PWD=***")
            self.stdout.write(f"   Connection string: {safe_conn_str}")
            
            try:
                conn = pyodbc.connect(config['conn_str'], timeout=10)
                cursor = conn.cursor()
                cursor.execute("SELECT @@VERSION")
                version = cursor.fetchone()[0]
                cursor.close()
                conn.close()
                
                self.stdout.write(
                    self.style.SUCCESS(f"   ✅ SUCCESS!")
                )
                self.stdout.write(f"   📋 SQL Server Version: {version[:100]}...")
                
                # If this works, show the recommended settings
                self.stdout.write(
                    self.style.SUCCESS(
                        f"\n🎯 RECOMMENDED: Use this connection method in your server configuration!"
                    )
                )
                break
                
            except Exception as e:
                self.stdout.write(
                    self.style.ERROR(f"   ❌ Failed: {str(e)}")
                )
        
        # Additional troubleshooting info
        self.stdout.write(f"\n🔧 Additional troubleshooting tips:")
        self.stdout.write(f"1. Check if SQL Server is running: services.msc -> SQL Server service")
        self.stdout.write(f"2. Verify SQL Server accepts remote connections:")
        self.stdout.write(f"   - SQL Server Configuration Manager -> SQL Server Network Configuration")
        self.stdout.write(f"   - Enable TCP/IP protocol")
        self.stdout.write(f"3. Check Windows Firewall allows port {port}")
        self.stdout.write(f"4. Verify SQL Server Authentication is enabled (not just Windows Auth)")
        self.stdout.write(f"5. Test connection from command line: sqlcmd -S {hostname},{port} -U {username}") 