#!/usr/bin/env python3
"""
Quick fix for SQL Server connection issues
"""

import os
import sys
import django

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from database_monitoring.models import DatabaseServer, DatabaseType

def fix_server_connection():
    """Fix server connection configuration"""
    print("🔧 Quick fix for SQL Server connection...")
    print("=" * 50)
    
    # Get the server
    server = DatabaseServer.objects.filter(name='WVKGBPSMNTDBSRV').first()
    if not server:
        print("❌ Server WVKGBPSMNTDBSRV not found")
        return False
    
    print(f"📋 Server: {server.name}")
    print(f"   Host: {server.hostname}:{server.port}")
    print(f"   Type: {server.database_type.name}")
    print(f"   Username: {server.username}")
    
    # Check if it's using SQL Server type
    if server.database_type.name != 'sqlserver':
        print(f"❌ Server is using wrong database type: {server.database_type.name}")
        sqlserver_type = DatabaseType.objects.get(name='sqlserver')
        server.database_type = sqlserver_type
        server.save()
        print(f"✅ Fixed database type to SQL Server")
    
    # Create a proper connection string
    connection_string = (
        f"DRIVER={{ODBC Driver 17 for SQL Server}};"
        f"SERVER={server.hostname},{server.port};"
        f"DATABASE=master;"
        f"UID={server.username};"
        f"PWD={server.password};"
        f"Encrypt=no;"
        f"TrustServerCertificate=yes;"
        f"Connection Timeout=15"
    )
    
    # Update the server's connection string
    server.connection_string = connection_string
    server.save()
    
    print(f"✅ Updated connection string")
    print(f"   Driver: ODBC Driver 17 for SQL Server")
    print(f"   Server: {server.hostname},{server.port}")
    print(f"   Database: master")
    
    return True

def test_fixed_connection():
    """Test the fixed connection"""
    print(f"\n🔍 Testing fixed connection...")
    print("=" * 50)
    
    try:
        from database_monitoring.utils import test_server_connection
        success, message = test_server_connection(server.id)
        
        if success:
            print(f"✅ Connection successful!")
            print(f"   {message}")
            
            # Update server status
            server.status = 'online'
            server.save()
            
        else:
            print(f"❌ Connection failed: {message}")
            
    except Exception as e:
        print(f"❌ Error testing connection: {e}")

if __name__ == "__main__":
    if fix_server_connection():
        test_fixed_connection()
    
    print(f"\n💡 Next steps:")
    print(f"1. Install SQL Server ODBC Driver if not already installed")
    print(f"2. Run: python diagnose_sqlserver_connection.py")
    print(f"3. Test with: python add_server_manually.py") 