from django.core.management.base import BaseCommand
import pyodbc

class Command(BaseCommand):
    help = 'Test SQL Server connection directly with your server details'

    def handle(self, *args, **options):
        self.stdout.write("🔍 Testing SQL Server connections...")
        
        # Get available ODBC drivers
        try:
            drivers = pyodbc.drivers()
            self.stdout.write(f"\nAvailable ODBC drivers:")
            for i, driver in enumerate(drivers, 1):
                self.stdout.write(f"  {i}. {driver}")
        except Exception as e:
            self.stdout.write(f"Error getting drivers: {e}")
            return
        
        # Test your specific server configurations
        test_servers = [
            {
                'name': 'ACTIN_TEST Server',
                'host': 'actin-cs-65',
                'port': 64854,
                'user': 'ActinMon',  # Assuming this based on the server name
                'password': 'your_password_here'  # You need to replace this
            },
            {
                'name': 'Ai Test Server',
                'host': 'localhost',
                'port': 1443,
                'user': 'your_username',  # You need to replace this
                'password': 'your_password_here'  # You need to replace this
            }
        ]
        
        for server in test_servers:
            self.stdout.write(f"\n🔍 Testing: {server['name']}")
            self.stdout.write(f"   Host: {server['host']}:{server['port']}")
            
            # Test different connection string formats
            test_configs = [
                {
                    'name': 'TCP/IP with comma format',
                    'conn_str': f"DRIVER={{ODBC Driver 17 for SQL Server}};SERVER={server['host']},{server['port']};DATABASE=master;UID={server['user']};PWD={server['password']};Encrypt=no;TrustServerCertificate=yes;Connection Timeout=10"
                },
                {
                    'name': 'TCP/IP without port (default 1433)',
                    'conn_str': f"DRIVER={{ODBC Driver 17 for SQL Server}};SERVER={server['host']};DATABASE=master;UID={server['user']};PWD={server['password']};Encrypt=no;TrustServerCertificate=yes;Connection Timeout=10"
                },
                {
                    'name': 'With SQL Server driver',
                    'conn_str': f"DRIVER={{SQL Server}};SERVER={server['host']},{server['port']};DATABASE=master;UID={server['user']};PWD={server['password']};Encrypt=no;TrustServerCertificate=yes;Connection Timeout=10"
                }
            ]
            
            for config in test_configs:
                self.stdout.write(f"     Testing: {config['name']}")
                
                try:
                    conn = pyodbc.connect(config['conn_str'], timeout=10)
                    cursor = conn.cursor()
                    cursor.execute("SELECT @@VERSION, @@SERVERNAME")
                    row = cursor.fetchone()
                    version = row[0]
                    servername = row[1]
                    cursor.close()
                    conn.close()
                    
                    self.stdout.write(
                        self.style.SUCCESS(f"     ✅ SUCCESS!")
                    )
                    self.stdout.write(f"     📋 Server: {servername}")
                    self.stdout.write(f"     📋 Version: {version[:80]}...")
                    break
                    
                except Exception as e:
                    self.stdout.write(
                        self.style.ERROR(f"     ❌ Failed: {str(e)[:100]}...")
                    )
        
        self.stdout.write(f"\n💡 Next steps:")
        self.stdout.write(f"1. Replace 'your_username' and 'your_password_here' with actual credentials")
        self.stdout.write(f"2. If none work, check SQL Server Configuration Manager settings")
        self.stdout.write(f"3. Verify TCP/IP is enabled for SQL Server")
        self.stdout.write(f"4. Check Windows Firewall settings")
        self.stdout.write(f"5. Test from SQL Server Management Studio first") 