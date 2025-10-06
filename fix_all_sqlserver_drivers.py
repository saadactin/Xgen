#!/usr/bin/env python3
"""
Force all SQL Server DatabaseType entries to use pymssql.connect and clear connection strings for all SQL Server servers
"""

import os
import sys
import django

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from database_monitoring.models import DatabaseType, DatabaseServer

def fix_sqlserver_types_and_servers():
    print("🔧 Fixing all SQL Server database types and servers...")
    print("=" * 60)
    # Step 1: Update DatabaseType
    try:
        sqlserver_type = DatabaseType.objects.get(name='sqlserver')
        old_driver = sqlserver_type.driver_class
        sqlserver_type.driver_class = 'pymssql.connect'
        sqlserver_type.save()
        print(f"✅ Updated SQL Server DatabaseType driver from '{old_driver}' to 'pymssql.connect'")
    except DatabaseType.DoesNotExist:
        print("❌ SQL Server DatabaseType not found!")
        return
    # Step 2: Update all SQL Server servers
    servers = DatabaseServer.objects.filter(database_type__name='sqlserver')
    print(f"📋 Found {servers.count()} SQL Server(s) to update.")
    for server in servers:
        changed = False
        if server.connection_string:
            print(f"  - Clearing connection string for {server.name} ({server.hostname}:{server.port})")
            server.connection_string = ''
            changed = True
        # Optionally, force status to 'unknown' to trigger re-check
        if server.status != 'unknown':
            print(f"  - Resetting status for {server.name} to 'unknown'")
            server.status = 'unknown'
            changed = True
        if changed:
            server.save()
    print(f"✅ All SQL Server servers updated to use pymssql.connect and cleared connection strings.")
    print(f"\n💡 Next steps:")
    print(f"1. Test connection: python test_pymssql_connection.py")
    print(f"2. Re-run your monitoring script: python start_connection_collection.py")

def main():
    print("🚀 Fix All SQL Server Drivers Tool")
    print("=" * 60)
    fix_sqlserver_types_and_servers()

if __name__ == "__main__":
    main() 