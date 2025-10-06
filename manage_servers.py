#!/usr/bin/env python3
"""
Server management script to list, view, and remove database servers
"""

import os
import sys
import django

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from database_monitoring.models import DatabaseServer, DatabaseType
from monitoring.models import User
from django.utils import timezone

class ServerManager:
    """Class to manage database servers"""
    
    def __init__(self):
        self.servers = DatabaseServer.objects.all()
    
    def list_servers(self):
        """List all servers"""
        print("📋 Database Servers")
        print("=" * 60)
        
        if not self.servers.exists():
            print("No servers found.")
            return
        
        for i, server in enumerate(self.servers, 1):
            status_icon = "🟢" if server.status == 'online' else "🔴" if server.status == 'offline' else "🟡"
            print(f"{i:2d}. {status_icon} {server.name}")
            print(f"     Host: {server.hostname}:{server.port}")
            print(f"     Type: {server.database_type.display_name}")
            print(f"     Status: {server.status}")
            print(f"     Environment: {server.environment}")
            print(f"     Created: {server.created_at.strftime('%Y-%m-%d %H:%M')}")
            print(f"     ID: {server.id}")
            print()
    
    def view_server_details(self, server_id):
        """View detailed information about a specific server"""
        try:
            server = DatabaseServer.objects.get(id=server_id)
            
            print(f"📋 Server Details: {server.name}")
            print("=" * 60)
            print(f"ID: {server.id}")
            print(f"Name: {server.name}")
            print(f"Hostname: {server.hostname}")
            print(f"Port: {server.port}")
            print(f"Database Type: {server.database_type.display_name}")
            print(f"Username: {server.username}")
            print(f"Environment: {server.environment}")
            print(f"Location: {server.location or 'Not specified'}")
            print(f"Description: {server.description or 'Not specified'}")
            print(f"Status: {server.status}")
            print(f"Created By: {server.created_by.username if server.created_by else 'Unknown'}")
            print(f"Created At: {server.created_at}")
            print(f"Last Monitored: {server.last_monitored or 'Never'}")
            
            # Show assigned admins
            assigned_admins = server.assigned_admins.all()
            print(f"Assigned Admins: {assigned_admins.count()}")
            for admin in assigned_admins:
                print(f"  - {admin.username} ({admin.role})")
            
            # Show connection string (masked)
            if server.connection_string:
                masked_conn = server.connection_string.replace(server.password, "***")
                print(f"Connection String: {masked_conn}")
            else:
                print("Connection String: Not set")
            
            return server
            
        except DatabaseServer.DoesNotExist:
            print(f"❌ Server with ID {server_id} not found.")
            return None
    
    def remove_server(self, server_id):
        """Remove a server"""
        try:
            server = DatabaseServer.objects.get(id=server_id)
            
            print(f"🗑️  Removing server: {server.name}")
            print(f"   Host: {server.hostname}:{server.port}")
            print(f"   Type: {server.database_type.display_name}")
            
            # Confirm deletion
            confirm = input(f"\nAre you sure you want to delete '{server.name}'? (yes/no): ").strip().lower()
            if confirm in ['yes', 'y']:
                server_name = server.name
                server.delete()
                print(f"✅ Server '{server_name}' has been deleted.")
                return True
            else:
                print("❌ Deletion cancelled.")
                return False
                
        except DatabaseServer.DoesNotExist:
            print(f"❌ Server with ID {server_id} not found.")
            return False
    
    def remove_server_by_hostname_port(self, hostname, port):
        """Remove server by hostname and port"""
        try:
            server = DatabaseServer.objects.get(hostname=hostname, port=port)
            return self.remove_server(server.id)
        except DatabaseServer.DoesNotExist:
            print(f"❌ No server found with hostname '{hostname}' and port {port}")
            return False
    
    def cleanup_offline_servers(self):
        """Remove all offline servers"""
        offline_servers = self.servers.filter(status='offline')
        
        if not offline_servers.exists():
            print("✅ No offline servers found.")
            return
        
        print(f"🗑️  Found {offline_servers.count()} offline server(s):")
        for server in offline_servers:
            print(f"  - {server.name} ({server.hostname}:{server.port})")
        
        confirm = input(f"\nRemove all offline servers? (yes/no): ").strip().lower()
        if confirm in ['yes', 'y']:
            count = offline_servers.count()
            offline_servers.delete()
            print(f"✅ Removed {count} offline server(s).")
        else:
            print("❌ Cleanup cancelled.")
    
    def reset_server_status(self, server_id):
        """Reset server status to unknown"""
        try:
            server = DatabaseServer.objects.get(id=server_id)
            old_status = server.status
            server.status = 'unknown'
            server.save(update_fields=['status'])
            print(f"✅ Server '{server.name}' status reset from '{old_status}' to 'unknown'")
            return True
        except DatabaseServer.DoesNotExist:
            print(f"❌ Server with ID {server_id} not found.")
            return False
    
    def interactive_menu(self):
        """Interactive menu for server management"""
        while True:
            print("\n" + "=" * 60)
            print("🔧 Server Management Menu")
            print("=" * 60)
            print("1. List all servers")
            print("2. View server details")
            print("3. Remove server by ID")
            print("4. Remove server by hostname/port")
            print("5. Remove all offline servers")
            print("6. Reset server status")
            print("0. Exit")
            
            choice = input("\nSelect option (0-6): ").strip()
            
            if choice == '0':
                print("👋 Goodbye!")
                break
            elif choice == '1':
                self.list_servers()
            elif choice == '2':
                server_id = input("Enter server ID: ").strip()
                if server_id:
                    self.view_server_details(server_id)
            elif choice == '3':
                server_id = input("Enter server ID to remove: ").strip()
                if server_id:
                    self.remove_server(server_id)
            elif choice == '4':
                hostname = input("Enter hostname: ").strip()
                port_input = input("Enter port: ").strip()
                if hostname and port_input:
                    try:
                        port = int(port_input)
                        self.remove_server_by_hostname_port(hostname, port)
                    except ValueError:
                        print("❌ Invalid port number.")
            elif choice == '5':
                self.cleanup_offline_servers()
            elif choice == '6':
                server_id = input("Enter server ID to reset status: ").strip()
                if server_id:
                    self.reset_server_status(server_id)
            else:
                print("❌ Invalid choice. Please try again.")

def main():
    """Main function"""
    print("🚀 ActMon Server Management Tool")
    print("=" * 60)
    
    manager = ServerManager()
    
    # Check if any arguments provided
    if len(sys.argv) > 1:
        command = sys.argv[1].lower()
        
        if command == 'list':
            manager.list_servers()
        elif command == 'remove':
            if len(sys.argv) >= 4:
                hostname = sys.argv[2]
                port = int(sys.argv[3])
                manager.remove_server_by_hostname_port(hostname, port)
            else:
                print("Usage: python manage_servers.py remove <hostname> <port>")
        elif command == 'cleanup':
            manager.cleanup_offline_servers()
        elif command == 'details':
            if len(sys.argv) >= 3:
                server_id = sys.argv[2]
                manager.view_server_details(server_id)
            else:
                print("Usage: python manage_servers.py details <server_id>")
        else:
            print("Unknown command. Available commands:")
            print("  list     - List all servers")
            print("  remove   - Remove server by hostname and port")
            print("  cleanup  - Remove all offline servers")
            print("  details  - View server details")
            print("  menu     - Interactive menu")
    else:
        # Show interactive menu
        manager.interactive_menu()

if __name__ == "__main__":
    main() 