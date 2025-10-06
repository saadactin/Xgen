#!/usr/bin/env python3
"""
Diagnostic script to identify and fix SQL Server connection issues
"""

import os
import sys
import django
import pyodbc

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from database_monitoring.models import DatabaseServer, DatabaseType
from monitoring.models import User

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
            print("   - Linux: sudo apt-get install msodbcsql17")
            print("   - Windows: Download from Microsoft")
            print("   - macOS: brew install microsoft/mssql-release/msodbcsql17")
            return False
        
        return sql_server_drivers
        
    except Exception as e:
        print(f"❌ Error checking ODBC drivers: {e}")
        return False

def check_database_types():
    """Check database types configuration"""
    print("\n🔍 Checking database types configuration...")
    print("=" * 50)
    
    try:
        db_types = DatabaseType.objects.all()
        print(f"Found {db_types.count()} database type(s):")
        
        for db_type in db_types:
            print(f"  - {db_type.name}: {db_type.display_name}")
            print(f"    Driver: {db_type.driver_class}")
            print(f"    Port: {db_type.default_port}")
            print(f"    Active: {db_type.is_active}")
        
        sqlserver_type = DatabaseType.objects.filter(name='sqlserver').first()
        if sqlserver_type:
            print(f"\n✅ SQL Server database type found:")
            print(f"   Name: {sqlserver_type.name}")
            print(f"   Display: {sqlserver_type.display_name}")
            print(f"   Driver: {sqlserver_type.driver_class}")
            print(f"   Port: {sqlserver_type.default_port}")
        else:
            print(f"\n❌ SQL Server database type not found!")
            print("   Run: python manage.py setup_database_types")
            return False
        
        return sqlserver_type
        
    except Exception as e:
        print(f"❌ Error checking database types: {e}")
        return False

def check_servers():
    """Check configured servers"""
    print("\n🔍 Checking configured servers...")
    print("=" * 50)
    
    try:
        servers = DatabaseServer.objects.all()
        print(f"Found {servers.count()} server(s):")
        
        for server in servers:
            print(f"\n  Server: {server.name}")
            print(f"    Type: {server.database_type.name}")
            print(f"    Host: {server.hostname}:{server.port}")
            print(f"    Status: {server.status}")
            print(f"    Environment: {server.environment}")
        
        return servers
        
    except Exception as e:
        print(f"❌ Error checking servers: {e}")
        return []

def test_connection_strings(server, sql_server_drivers):
    """Test different connection string formats"""
    print(f"\n🔍 Testing connection strings for: {server.name}")
    print("=" * 50)
    
    # Test different connection string formats
    test_configs = []
    
    for driver in sql_server_drivers:
        # Format 1: TCP/IP with comma format
        test_configs.append({
            'name': f'{driver} - TCP/IP with comma',
            'driver': driver,
            'server_format': f"{server.hostname},{server.port}",
            'conn_str': f"DRIVER={{{driver}}};SERVER={server.hostname},{server.port};DATABASE=master;UID={server.username};PWD={server.password};Encrypt=no;TrustServerCertificate=yes;Connection Timeout=10"
        })
        
        # Format 2: TCP/IP without port (default 1433)
        if server.port == 1433:
            test_configs.append({
                'name': f'{driver} - TCP/IP default port',
                'driver': driver,
                'server_format': server.hostname,
                'conn_str': f"DRIVER={{{driver}}};SERVER={server.hostname};DATABASE=master;UID={server.username};PWD={server.password};Encrypt=no;TrustServerCertificate=yes;Connection Timeout=10"
            })
    
    successful_configs = []
    
    for config in test_configs:
        print(f"\n  Testing: {config['name']}")
        print(f"    Server format: {config['server_format']}")
        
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
            
            successful_configs.append(config)
            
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
    
    return successful_configs

def fix_server_configuration(server, successful_config):
    """Fix server configuration with working connection string"""
    print(f"\n🔧 Fixing server configuration for: {server.name}")
    print("=" * 50)
    
    try:
        # Update the server's connection string
        server.connection_string = successful_config['conn_str']
        server.save()
        
        print(f"✅ Updated connection string for {server.name}")
        print(f"   Driver: {successful_config['driver']}")
        print(f"   Server format: {successful_config['server_format']}")
        
        return True
        
    except Exception as e:
        print(f"❌ Error updating server configuration: {e}")
        return False

def create_test_server():
    """Create a test server with proper configuration"""
    print("\n🔧 Creating test server with proper configuration...")
    print("=" * 50)
    
    try:
        # Get SQL Server database type
        sqlserver_type = DatabaseType.objects.get(name='sqlserver')
        
        # Get admin user
        admin_user = User.objects.filter(role__in=['admin', 'database_admin']).first()
        if not admin_user:
            print("❌ No admin user found. Please run fix_user_role.py first.")
            return False
        
        # Create test server
        test_server = DatabaseServer.objects.create(
            name='Test SQL Server',
            hostname='localhost',
            port=1433,
            database_type=sqlserver_type,
            username='sa',
            password='your_password_here',  # You'll need to update this
            environment='testing',
            status='unknown',
            created_by=admin_user
        )
        
        # Assign admin user
        test_server.assigned_admins.add(admin_user)
        
        print(f"✅ Created test server: {test_server.name}")
        print(f"   ID: {test_server.id}")
        print(f"   Connection: {test_server.hostname}:{test_server.port}")
        print(f"   Type: {test_server.database_type.name}")
        
        return test_server
        
    except Exception as e:
        print(f"❌ Error creating test server: {e}")
        return False

def main():
    """Main diagnostic function"""
    print("🚀 SQL Server Connection Diagnostic Tool")
    print("=" * 60)
    
    # Step 1: Check ODBC drivers
    sql_server_drivers = check_odbc_drivers()
    if not sql_server_drivers:
        print("\n❌ Cannot proceed without SQL Server ODBC drivers")
        return
    
    # Step 2: Check database types
    sqlserver_type = check_database_types()
    if not sqlserver_type:
        print("\n❌ Cannot proceed without SQL Server database type")
        return
    
    # Step 3: Check existing servers
    servers = check_servers()
    
    if not servers.exists():
        print("\n📋 No servers configured. Creating test server...")
        test_server = create_test_server()
        if test_server:
            servers = [test_server]
        else:
            print("❌ Failed to create test server")
            return
    
    # Step 4: Test connections for each server
    all_successful_configs = []
    
    for server in servers:
        if server.database_type.name == 'sqlserver':
            successful_configs = test_connection_strings(server, sql_server_drivers)
            all_successful_configs.extend(successful_configs)
            
            # Fix configuration if we found a working one
            if successful_configs:
                fix_server_configuration(server, successful_configs[0])
    
    # Summary
    print(f"\n📊 Diagnostic Summary")
    print("=" * 60)
    print(f"✅ SQL Server ODBC drivers: {len(sql_server_drivers)}")
    print(f"✅ SQL Server database type: {'Yes' if sqlserver_type else 'No'}")
    print(f"✅ Configured servers: {servers.count()}")
    print(f"✅ Successful configurations: {len(all_successful_configs)}")
    
    if all_successful_configs:
        print(f"\n🎯 Recommended next steps:")
        print(f"1. Update server passwords with actual credentials")
        print(f"2. Test connection using: python add_server_manually.py")
        print(f"3. Start monitoring: python manage.py runserver")
    else:
        print(f"\n❌ No working configurations found!")
        print(f"   Please check:")
        print(f"   - SQL Server is running and accessible")
        print(f"   - Network connectivity and firewall settings")
        print(f"   - SQL Server authentication is enabled")
        print(f"   - Credentials are correct")

if __name__ == "__main__":
    main() 