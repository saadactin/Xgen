#!/usr/bin/env python3
"""
Script to add a sample SQL Server for testing real-time monitoring
"""

import os
import sys
import django

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from database_monitoring.models import DatabaseType, DatabaseServer
from monitoring.models import User
from django.utils import timezone

def main():
    # Get SQL Server database type
    try:
        sqlserver_type = DatabaseType.objects.get(name='sqlserver')
        print(f"✓ Found SQL Server database type: {sqlserver_type.display_name}")
    except DatabaseType.DoesNotExist:
        print("❌ SQL Server database type not found. Run: python manage.py setup_database_types")
        return

    # Get database admin users
    db_admins = User.objects.filter(role='database_admin')
    if not db_admins.exists():
        print("❌ No database admin users found. Please create a database admin user first.")
        return

    print(f"✓ Found {db_admins.count()} database admin user(s)")

    # Server configuration
    print("\n=== SQL Server Configuration ===")
    print("Please provide your SQL Server connection details:")
    
    server_name = input("Server Name (e.g., 'Production SQL Server'): ").strip()
    if not server_name:
        server_name = "Local SQL Server"
    
    hostname = input("Hostname/IP (default: localhost): ").strip()
    if not hostname:
        hostname = "localhost"
    
    port_input = input("Port (default: 1433): ").strip()
    port = int(port_input) if port_input else 1433
    
    username = input("Username (e.g., sa): ").strip()
    if not username:
        print("❌ Username is required")
        return
    
    password = input("Password: ").strip()
    if not password:
        print("❌ Password is required")
        return
    
    env_input = input("Environment (production/staging/development) [default: development]: ").strip()
    environment = env_input if env_input in ['production', 'staging', 'development'] else 'development'

    # Create the server
    try:
        server = DatabaseServer.objects.create(
            name=server_name,
            hostname=hostname,
            port=port,
            username=username,
            password=password,  # In production, this should be encrypted
            database_type=sqlserver_type,
            environment=environment,
            status='unknown',
            created_at=timezone.now()
        )
        
        # Assign all database admins to this server
        server.assigned_admins.set(db_admins)
        
        print(f"\n✅ Successfully created SQL Server: {server.name}")
        print(f"   ID: {server.id}")
        print(f"   Connection: {hostname}:{port}")
        print(f"   Environment: {environment}")
        print(f"   Assigned to {db_admins.count()} database admin(s)")
        
        # Test connection
        print(f"\n=== Testing Connection ===")
        from database_monitoring.utils import test_server_connection
        
        success, message = test_server_connection(server.id)
        if success:
            print(f"✅ Connection successful!")
            print(f"   {message}")
            
            # Try to collect initial metrics
            print(f"\n=== Collecting Initial Metrics ===")
            from database_monitoring.utils import SQLServerConnector
            try:
                connector = SQLServerConnector(server)
                metrics = connector.collect_metrics()
                print(f"✅ Initial metrics collected!")
                print(f"   CPU Usage: {metrics.cpu_usage_percent}%")
                print(f"   Memory: {metrics.memory_usage_mb}/{metrics.total_memory_mb} MB")
                print(f"   Connections: {metrics.user_connections}")
            except Exception as e:
                print(f"⚠️  Could not collect initial metrics: {str(e)}")
                
            # Try to discover databases
            print(f"\n=== Discovering Databases ===")
            try:
                from database_monitoring.utils import discover_server_databases
                created, updated, total = discover_server_databases(server.id)
                print(f"✅ Database discovery completed!")
                print(f"   Found: {total} databases")
                print(f"   New: {created}, Updated: {updated}")
            except Exception as e:
                print(f"⚠️  Could not discover databases: {str(e)}")
                
        else:
            print(f"❌ Connection failed: {message}")
            print(f"   Please check your connection details and try again.")
            
    except Exception as e:
        print(f"❌ Failed to create server: {str(e)}")
        return

    print(f"\n=== Next Steps ===")
    print(f"1. Start the Django server: python manage.py runserver")
    print(f"2. Login as a database admin user")
    print(f"3. Go to: http://127.0.0.1:8000/database/")
    print(f"4. Click on '{server.name}' to view real-time monitoring")
    print(f"5. Use 'Test Connection' and 'Collect Metrics' buttons")
    print(f"\n=== Automated Metrics Collection ===")
    print(f"To collect metrics automatically every minute:")
    print(f"python manage.py collect_metrics --verbose")

if __name__ == "__main__":
    main() 