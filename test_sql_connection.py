import os
import django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from database_monitoring.models import DatabaseServer

print("=== SQL Server Connection Test ===")

# Get the server from database
try:
    server = DatabaseServer.objects.get(name='server2')
    print(f"Found server: {server.name}")
    print(f"Hostname: {server.hostname}")
    print(f"Port: {server.port}")
    print(f"Username: {server.username}")
    print(f"Database type: {server.database_type.name}")
    
    # Test if there's actually a SQL Server running locally
    print("\n=== Testing local SQL Server instances ===")
    
    import subprocess
    try:
        # Check if SQL Server service is running
        result = subprocess.run(['sc', 'query', 'MSSQLSERVER'], 
                              capture_output=True, text=True)
        if result.returncode == 0:
            print("✅ SQL Server service (MSSQLSERVER) found")
            print(result.stdout)
        else:
            print("❌ SQL Server service (MSSQLSERVER) not found")
            
        # Also check for SQL Server Express
        result = subprocess.run(['sc', 'query', 'MSSQL$SQLEXPRESS'], 
                              capture_output=True, text=True)
        if result.returncode == 0:
            print("✅ SQL Server Express service found")
            print(result.stdout)
        else:
            print("❌ SQL Server Express service not found")
            
    except Exception as e:
        print(f"Error checking services: {e}")
    
    # Test pyodbc connection instead of pymssql
    print("\n=== Testing pyodbc connection ===")
    import pyodbc
    
    # List available drivers
    drivers = pyodbc.drivers()
    print(f"Available ODBC drivers: {drivers}")
    
    sql_drivers = [d for d in drivers if 'SQL Server' in d]
    print(f"SQL Server drivers: {sql_drivers}")
    
    if sql_drivers:
        driver = sql_drivers[0]
        print(f"Using driver: {driver}")
        
        try:
            conn_str = f"DRIVER={{{driver}}};SERVER={server.hostname},{server.port};UID={server.username};PWD={server.password};TrustServerCertificate=yes;"
            print(f"Connection string: {conn_str}")
            
            conn = pyodbc.connect(conn_str, timeout=5)
            print("✅ pyodbc connection successful!")
            conn.close()
            
        except Exception as e:
            print(f"❌ pyodbc connection failed: {e}")
            print("This likely means SQL Server is not running locally")
    else:
        print("❌ No SQL Server ODBC drivers found")
        
except Exception as e:
    print(f"Error: {e}")

print("\n=== Recommendations ===")
print("1. If you don't have SQL Server installed locally, you can:")
print("   - Install SQL Server Express (free)")
print("   - Use SQL Server in Docker")
print("   - Connect to a remote SQL Server instance")
print("2. If you have SQL Server, make sure the service is running")
print("3. Check if the credentials (username/password) are correct")
print("4. Make sure SQL Server authentication is enabled (not just Windows auth)")