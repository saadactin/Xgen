#!/usr/bin/env python3
"""
Update SQL Server database type to use pymssql instead of pyodbc
"""

import os
import sys
import django

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from database_monitoring.models import DatabaseType

def update_sqlserver_database_type():
    """Update SQL Server database type to use pymssql"""
    print("🔧 Updating SQL Server database type to use pymssql...")
    print("=" * 60)
    
    try:
        # Get SQL Server database type
        sqlserver_type = DatabaseType.objects.get(name='sqlserver')
        
        print(f"📋 Current SQL Server configuration:")
        print(f"   Name: {sqlserver_type.name}")
        print(f"   Display: {sqlserver_type.display_name}")
        print(f"   Driver: {sqlserver_type.driver_class}")
        print(f"   Port: {sqlserver_type.default_port}")
        
        # Update to use pymssql
        old_driver = sqlserver_type.driver_class
        sqlserver_type.driver_class = 'pymssql.connect'
        sqlserver_type.save()
        
        print(f"\n✅ Updated SQL Server driver:")
        print(f"   From: {old_driver}")
        print(f"   To: {sqlserver_type.driver_class}")
        
        # Verify the change
        sqlserver_type.refresh_from_db()
        print(f"\n📋 Updated configuration:")
        print(f"   Name: {sqlserver_type.name}")
        print(f"   Display: {sqlserver_type.display_name}")
        print(f"   Driver: {sqlserver_type.driver_class}")
        print(f"   Port: {sqlserver_type.default_port}")
        
        return True
        
    except DatabaseType.DoesNotExist:
        print("❌ SQL Server database type not found!")
        print("   Please run: python manage.py setup_database_types")
        return False
    except Exception as e:
        print(f"❌ Error updating database type: {e}")
        return False

def check_pymssql_availability():
    """Check if pymssql is available"""
    try:
        import pymssql
        print(f"✅ pymssql library is available (version: {pymssql.__version__})")
        return True
    except ImportError:
        print("❌ pymssql library not found!")
        print("   Please install it:")
        print("   pip install pymssql")
        return False

def main():
    """Main function"""
    print("🚀 SQL Server Database Type Update Tool")
    print("=" * 60)
    print("✅ Switching from pyodbc to pymssql")
    print("✅ No Microsoft ODBC drivers required!")
    print()
    
    # Check pymssql availability
    if not check_pymssql_availability():
        return
    
    # Update database type
    if update_sqlserver_database_type():
        print(f"\n🎉 SUCCESS! SQL Server now uses pymssql driver.")
        print(f"\n💡 Next steps:")
        print(f"1. Test connection: python test_pymssql_connection.py")
        print(f"2. Add server: python add_server_python_only.py")
        print(f"3. Or update existing server connection strings")
    else:
        print(f"\n❌ Failed to update database type.")

if __name__ == "__main__":
    main() 