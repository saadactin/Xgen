#!/usr/bin/env python3
"""
Script to fix database type configuration issues
"""

import os
import sys
import django

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from database_monitoring.models import DatabaseServer, DatabaseType

def fix_database_types():
    """Fix database type configurations"""
    print("🔧 Fixing database type configurations...")
    print("=" * 50)
    
    # Check current database types
    print("📋 Current database types:")
    db_types = DatabaseType.objects.all()
    for db_type in db_types:
        print(f"  - {db_type.name}: {db_type.display_name}")
        print(f"    Driver: {db_type.driver_class}")
        print(f"    Port: {db_type.default_port}")
    
    # Check servers and their types
    print(f"\n📋 Current servers:")
    servers = DatabaseServer.objects.all()
    for server in servers:
        print(f"  - {server.name}: {server.database_type.name}")
    
    # Fix SQL Server database type if needed
    sqlserver_type = DatabaseType.objects.filter(name='sqlserver').first()
    if sqlserver_type:
        print(f"\n✅ SQL Server database type found:")
        print(f"   Name: {sqlserver_type.name}")
        print(f"   Display: {sqlserver_type.display_name}")
        print(f"   Driver: {sqlserver_type.driver_class}")
        
        # Update driver class if it's incorrect
        if sqlserver_type.driver_class != 'pyodbc.connect':
            print(f"   🔧 Updating driver class from '{sqlserver_type.driver_class}' to 'pyodbc.connect'")
            sqlserver_type.driver_class = 'pyodbc.connect'
            sqlserver_type.save()
            print(f"   ✅ Updated driver class")
    else:
        print(f"\n❌ SQL Server database type not found!")
        print(f"   Creating SQL Server database type...")
        
        sqlserver_type = DatabaseType.objects.create(
            name='sqlserver',
            display_name='Microsoft SQL Server',
            version='2019',
            driver_class='pyodbc.connect',
            default_port=1433,
            is_active=True
        )
        print(f"   ✅ Created SQL Server database type")
    
    # Check for servers with wrong database types
    print(f"\n🔍 Checking for servers with wrong database types...")
    for server in servers:
        if server.database_type.name != 'sqlserver':
            print(f"   ⚠️  Server '{server.name}' has type '{server.database_type.name}' instead of 'sqlserver'")
            
            # Ask if user wants to fix it
            response = input(f"   Do you want to change '{server.name}' to SQL Server type? (y/N): ").strip().lower()
            if response == 'y':
                server.database_type = sqlserver_type
                server.save()
                print(f"   ✅ Updated '{server.name}' to SQL Server type")
    
    print(f"\n✅ Database type configuration check completed!")

def check_connection_strings():
    """Check and fix connection strings"""
    print(f"\n🔍 Checking connection strings...")
    print("=" * 50)
    
    servers = DatabaseServer.objects.filter(database_type__name='sqlserver')
    
    for server in servers:
        print(f"\n  Server: {server.name}")
        print(f"    Host: {server.hostname}:{server.port}")
        
        if server.connection_string:
            print(f"    Connection string: {server.connection_string[:100]}...")
            
            # Check if connection string uses correct driver
            if 'psqlodbcw.so' in server.connection_string:
                print(f"    ❌ Connection string uses PostgreSQL driver!")
                print(f"    🔧 This needs to be fixed manually or recreate the server")
            elif 'SQL Server' in server.connection_string or 'ODBC Driver' in server.connection_string:
                print(f"    ✅ Connection string uses SQL Server driver")
            else:
                print(f"    ⚠️  Connection string driver unclear")
        else:
            print(f"    ℹ️  No connection string set")

if __name__ == "__main__":
    fix_database_types()
    check_connection_strings() 