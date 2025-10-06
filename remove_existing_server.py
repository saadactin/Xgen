#!/usr/bin/env python3
"""
Quick script to remove the existing server that's causing the conflict
"""

import os
import sys
import django

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from database_monitoring.models import DatabaseServer

def remove_conflicting_server():
    """Remove the server that's causing the hostname/port conflict"""
    print("🔧 Removing conflicting server...")
    print("=" * 50)
    
    # The server that's causing the conflict
    hostname = "172.30.54.28"
    port = 1433
    
    try:
        # Find the server
        server = DatabaseServer.objects.get(hostname=hostname, port=port)
        
        print(f"📋 Found conflicting server:")
        print(f"   Name: {server.name}")
        print(f"   Host: {server.hostname}:{server.port}")
        print(f"   Type: {server.database_type.display_name}")
        print(f"   Status: {server.status}")
        print(f"   Created: {server.created_at}")
        print(f"   ID: {server.id}")
        
        # Show connection string if exists
        if server.connection_string:
            masked_conn = server.connection_string.replace(server.password, "***")
            print(f"   Connection String: {masked_conn[:100]}...")
        
        # Confirm deletion
        print(f"\n⚠️  This server will be permanently deleted!")
        confirm = input(f"Are you sure you want to delete '{server.name}'? (yes/no): ").strip().lower()
        
        if confirm in ['yes', 'y']:
            server_name = server.name
            server.delete()
            print(f"✅ Server '{server_name}' has been deleted successfully!")
            print(f"\n💡 You can now create a new server with the same hostname and port.")
            return True
        else:
            print("❌ Deletion cancelled.")
            return False
            
    except DatabaseServer.DoesNotExist:
        print(f"❌ No server found with hostname '{hostname}' and port {port}")
        print(f"   The conflict might be resolved already.")
        return True
    except Exception as e:
        print(f"❌ Error removing server: {e}")
        return False

def list_all_servers():
    """List all servers to see what's there"""
    print(f"\n📋 All Database Servers:")
    print("=" * 50)
    
    servers = DatabaseServer.objects.all()
    
    if not servers.exists():
        print("No servers found.")
        return
    
    for i, server in enumerate(servers, 1):
        status_icon = "🟢" if server.status == 'online' else "🔴" if server.status == 'offline' else "🟡"
        print(f"{i}. {status_icon} {server.name}")
        print(f"   Host: {server.hostname}:{server.port}")
        print(f"   Type: {server.database_type.display_name}")
        print(f"   Status: {server.status}")
        print(f"   ID: {server.id}")
        print()

def main():
    """Main function"""
    print("🚀 Remove Conflicting Server Tool")
    print("=" * 60)
    
    # First, show all servers
    list_all_servers()
    
    # Remove the conflicting server
    if remove_conflicting_server():
        print(f"\n✅ Ready to create new server!")
        print(f"\n💡 Next steps:")
        print(f"1. Run: python add_server_python_only.py")
        print(f"2. Or run: python test_pymssql_connection.py")
    else:
        print(f"\n❌ Could not remove conflicting server.")
        print(f"   You may need to use the interactive menu:")
        print(f"   python manage_servers.py")

if __name__ == "__main__":
    main() 