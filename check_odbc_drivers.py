#!/usr/bin/env python3
"""
Simple script to check ODBC drivers and test SQL Server connectivity
"""

import pyodbc
import sys

def check_odbc_drivers():
    """Check available ODBC drivers"""
    print("🔍 Checking available ODBC drivers...")
    print("=" * 50)
    
    try:
        drivers = pyodbc.drivers()
        print(f"Found {len(drivers)} ODBC driver(s):")
        
        sql_server_drivers = []
        other_drivers = []
        
        for i, driver in enumerate(drivers, 1):
            if 'SQL Server' in driver or 'ODBC Driver' in driver:
                sql_server_drivers.append(driver)
                print(f"  {i}. ✅ {driver} (SQL Server)")
            else:
                other_drivers.append(driver)
                print(f"  {i}. {driver}")
        
        print(f"\n📊 Summary:")
        print(f"  SQL Server drivers: {len(sql_server_drivers)}")
        print(f"  Other drivers: {len(other_drivers)}")
        
        if not sql_server_drivers:
            print("\n❌ No SQL Server ODBC drivers found!")
            print("   Please install SQL Server ODBC Driver:")
            print("   sudo curl https://packages.microsoft.com/config/rhel/9/prod.repo > /etc/yum.repos.d/mssql-release.repo")
            print("   sudo yum install msodbcsql17")
            return False
        
        return sql_server_drivers
        
    except Exception as e:
        print(f"❌ Error checking ODBC drivers: {e}")
        return False

def test_sqlserver_connection(hostname, port, username, password):
    """Test SQL Server connection"""
    print(f"\n🔍 Testing SQL Server connection to {hostname}:{port}")
    print("=" * 50)
    
    sql_server_drivers = check_odbc_drivers()
    if not sql_server_drivers:
        return False
    
    # Test different connection string formats
    test_configs = []
    
    for driver in sql_server_drivers:
        # Format 1: TCP/IP with comma format
        test_configs.append({
            'name': f'{driver} - TCP/IP with comma',
            'conn_str': f"DRIVER={{{driver}}};SERVER={hostname},{port};DATABASE=master;UID={username};PWD={password};Encrypt=no;TrustServerCertificate=yes;Connection Timeout=10"
        })
        
        # Format 2: TCP/IP without port (default 1433)
        if port == 1433:
            test_configs.append({
                'name': f'{driver} - TCP/IP default port',
                'conn_str': f"DRIVER={{{driver}}};SERVER={hostname};DATABASE=master;UID={username};PWD={password};Encrypt=no;TrustServerCertificate=yes;Connection Timeout=10"
            })
    
    for config in test_configs:
        print(f"\n  Testing: {config['name']}")
        
        try:
            conn = pyodbc.connect(config['conn_str'], timeout=10)
            cursor = conn.cursor()
            cursor.execute("SELECT @@VERSION, @@SERVERNAME")
            result = cursor.fetchone()
            version = result[0]
            servername = result[1]
            cursor.close()
            conn.close()
            
            print(f"    ✅ SUCCESS!")
            print(f"    📋 Server: {servername}")
            print(f"    📋 Version: {version[:80]}...")
            
            # Show the working connection string
            safe_conn_str = config['conn_str'].replace(f"PWD={password}", "PWD=***")
            print(f"    🔧 Working connection string: {safe_conn_str}")
            
            return config
            
        except Exception as e:
            error_msg = str(e)
            print(f"    ❌ Failed: {error_msg[:100]}...")
            
            # Check for specific error patterns
            if 'psqlodbcw.so' in error_msg:
                print(f"    💡 Issue: System is using PostgreSQL driver instead of SQL Server")
                print(f"    💡 Solution: Check database type configuration")
            elif 'timeout' in error_msg.lower():
                print(f"    💡 Issue: Connection timeout - check network/firewall")
            elif 'authentication' in error_msg.lower():
                print(f"    💡 Issue: Authentication failed - check credentials")
    
    return None

if __name__ == "__main__":
    # Test with your server details
    hostname = "172.30.54.28"
    port = 1433
    username = "your_username"  # Replace with actual username
    password = "your_password"  # Replace with actual password
    
    print("🚀 ODBC Driver and SQL Server Connection Test")
    print("=" * 60)
    
    # Check drivers first
    drivers = check_odbc_drivers()
    
    if drivers:
        print(f"\n💡 To test connection, update username and password in this script and run:")
        print(f"   test_sqlserver_connection('{hostname}', {port}, 'actual_username', 'actual_password')")
        
        # Uncomment the line below and update credentials to test connection
        # test_sqlserver_connection(hostname, port, username, password) 