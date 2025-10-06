#!/usr/bin/env python3
"""
Backend script to add database servers manually using Python
Supports interactive input, validation, and multiple database types
"""

import os
import sys
import django
import getpass
import socket
from typing import Optional, Dict, Any

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from database_monitoring.models import DatabaseType, DatabaseServer
from monitoring.models import User
from django.utils import timezone
from django.core.exceptions import ValidationError
from django.db import IntegrityError

class ServerAdder:
    """Class to handle manual server addition with validation and testing"""
    
    def __init__(self):
        self.database_types = {}
        self.users = {}
        self.load_database_types()
        self.load_users()
    
    def load_database_types(self):
        """Load available database types"""
        try:
            types = DatabaseType.objects.filter(is_active=True)
            for db_type in types:
                self.database_types[db_type.name] = db_type
            print(f"✓ Loaded {len(self.database_types)} database types")
        except Exception as e:
            print(f"❌ Error loading database types: {e}")
            sys.exit(1)
    
    def load_users(self):
        """Load available users for assignment"""
        try:
            # Get admin and database admin users
            admin_users = User.objects.filter(role__in=['admin', 'database_admin'])
            for user in admin_users:
                self.users[user.username] = user
            
            # If no users with proper roles found, check for superusers
            if not admin_users.exists():
                superusers = User.objects.filter(is_superuser=True)
                if superusers.exists():
                    print(f"⚠️  Found {superusers.count()} superuser(s) without proper roles")
                    print(f"   Running role fix script...")
                    
                    # Try to fix roles automatically
                    for user in superusers:
                        if user.role != 'admin':
                            user.role = 'admin'
                            user.save()
                            print(f"   ✅ Updated {user.username} role to 'admin'")
                    
                    # Reload users after fixing roles
                    admin_users = User.objects.filter(role__in=['admin', 'database_admin'])
                    for user in admin_users:
                        self.users[user.username] = user
            
            print(f"✓ Loaded {len(self.users)} users for assignment")
            
        except Exception as e:
            print(f"❌ Error loading users: {e}")
            sys.exit(1)
    
    def validate_hostname(self, hostname: str) -> bool:
        """Validate hostname format and connectivity"""
        if not hostname or not hostname.strip():
            return False
        
        hostname = hostname.strip().lower()
        
        # Basic format validation
        if len(hostname) > 255:
            return False
        
        # Try to resolve hostname
        try:
            socket.gethostbyname(hostname)
            return True
        except socket.gaierror:
            print(f"⚠️  Warning: Could not resolve hostname '{hostname}'")
            return True  # Allow anyway, might be local or internal
    
    def validate_port(self, port: int) -> bool:
        """Validate port number"""
        return 1 <= port <= 65535
    
    def test_connection(self, hostname: str, port: int, timeout: int = 5) -> bool:
        """Test basic TCP connection to hostname:port"""
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(timeout)
            result = sock.connect_ex((hostname, port))
            sock.close()
            return result == 0
        except Exception:
            return False
    
    def get_database_type(self) -> DatabaseType:
        """Get database type from user input"""
        print("\n=== Database Type Selection ===")
        
        if not self.database_types:
            print("❌ No database types available. Please run setup first.")
            sys.exit(1)
        
        print("Available database types:")
        for i, (name, db_type) in enumerate(self.database_types.items(), 1):
            print(f"  {i}. {db_type.display_name} (Port: {db_type.default_port})")
        
        while True:
            try:
                choice = input(f"\nSelect database type (1-{len(self.database_types)}): ").strip()
                if not choice:
                    # Default to SQL Server if available
                    if 'sqlserver' in self.database_types:
                        return self.database_types['sqlserver']
                    else:
                        return list(self.database_types.values())[0]
                
                choice_idx = int(choice) - 1
                if 0 <= choice_idx < len(self.database_types):
                    db_type = list(self.database_types.values())[choice_idx]
                    print(f"✓ Selected: {db_type.display_name}")
                    return db_type
                else:
                    print("❌ Invalid choice. Please try again.")
            except ValueError:
                print("❌ Please enter a valid number.")
    
    def get_server_details(self, db_type: DatabaseType) -> Dict[str, Any]:
        """Get server details from user input"""
        print(f"\n=== Server Configuration for {db_type.display_name} ===")
        
        # Server name
        while True:
            server_name = input("Server Name (e.g., 'Production SQL Server'): ").strip()
            if server_name:
                break
            print("❌ Server name is required.")
        
        # Hostname
        while True:
            hostname = input(f"Hostname/IP (default: localhost): ").strip()
            if not hostname:
                hostname = "localhost"
            
            if self.validate_hostname(hostname):
                break
            print("❌ Invalid hostname format.")
        
        # Port
        while True:
            port_input = input(f"Port (default: {db_type.default_port}): ").strip()
            try:
                port = int(port_input) if port_input else db_type.default_port
                if self.validate_port(port):
                    break
                else:
                    print("❌ Port must be between 1 and 65535.")
            except ValueError:
                print("❌ Please enter a valid port number.")
        
        # Username
        while True:
            username = input("Username (e.g., sa): ").strip()
            if username:
                break
            print("❌ Username is required.")
        
        # Password
        password = getpass.getpass("Password: ")
        if not password:
            print("❌ Password is required.")
            sys.exit(1)
        
        # Environment
        environments = ['production', 'staging', 'development', 'testing']
        print(f"\nAvailable environments: {', '.join(environments)}")
        while True:
            env_input = input(f"Environment (default: development): ").strip().lower()
            if not env_input:
                environment = 'development'
                break
            elif env_input in environments:
                environment = env_input
                break
            else:
                print(f"❌ Please choose from: {', '.join(environments)}")
        
        # Description
        description = input("Description (optional): ").strip()
        
        # Location
        location = input("Location (optional): ").strip()
        
        return {
            'name': server_name,
            'hostname': hostname,
            'port': port,
            'username': username,
            'password': password,
            'environment': environment,
            'description': description,
            'location': location
        }
    
    def get_user_assignment(self) -> list:
        """Get user assignment for the server"""
        print(f"\n=== User Assignment ===")
        
        if not self.users:
            print("⚠️  No users available for assignment.")
            return []
        
        print("Available users:")
        for i, (username, user) in enumerate(self.users.items(), 1):
            role_display = f"({user.role})" if hasattr(user, 'role') else ""
            print(f"  {i}. {username} {role_display}")
        
        assigned_users = []
        while True:
            choice = input(f"\nSelect users to assign (comma-separated numbers, or 'all' for all users): ").strip()
            
            if choice.lower() == 'all':
                assigned_users = list(self.users.values())
                break
            elif not choice:
                # Assign database admins by default
                db_admins = [user for user in self.users.values() if hasattr(user, 'role') and user.role == 'database_admin']
                if db_admins:
                    assigned_users = db_admins
                    print(f"✓ Assigned {len(assigned_users)} database admin(s) by default")
                break
            else:
                try:
                    indices = [int(x.strip()) - 1 for x in choice.split(',')]
                    if all(0 <= idx < len(self.users) for idx in indices):
                        assigned_users = [list(self.users.values())[idx] for idx in indices]
                        break
                    else:
                        print("❌ Invalid user selection.")
                except ValueError:
                    print("❌ Please enter valid numbers separated by commas.")
        
        return assigned_users
    
    def create_server(self, db_type: DatabaseType, server_data: Dict[str, Any], assigned_users: list) -> DatabaseServer:
        """Create the database server"""
        print(f"\n=== Creating Server ===")
        
        try:
            # Get the first available user as created_by
            created_by = assigned_users[0] if assigned_users else list(self.users.values())[0]
            
            # Create the server
            server = DatabaseServer.objects.create(
                name=server_data['name'],
                hostname=server_data['hostname'],
                port=server_data['port'],
                username=server_data['username'],
                password=server_data['password'],
                database_type=db_type,
                environment=server_data['environment'],
                location=server_data['location'],
                description=server_data['description'],
                status='unknown',
                created_by=created_by,
                created_at=timezone.now()
            )
            
            # Assign users
            if assigned_users:
                server.assigned_admins.set(assigned_users)
            
            print(f"✅ Server created successfully!")
            print(f"   ID: {server.id}")
            print(f"   Name: {server.name}")
            print(f"   Connection: {server.hostname}:{server.port}")
            print(f"   Environment: {server.environment}")
            print(f"   Assigned to {len(assigned_users)} user(s)")
            
            return server
            
        except IntegrityError as e:
            print(f"❌ Server creation failed: Server with this hostname and port already exists.")
            return None
        except Exception as e:
            print(f"❌ Server creation failed: {e}")
            return None
    
    def test_server_connection(self, server: DatabaseServer) -> bool:
        """Test the server connection"""
        print(f"\n=== Testing Connection ===")
        
        # Test basic connectivity first
        print(f"Testing basic connectivity to {server.hostname}:{server.port}...")
        if self.test_connection(server.hostname, server.port):
            print("✅ Basic connectivity successful")
        else:
            print("⚠️  Basic connectivity failed (server might be down or firewall blocked)")
        
        # Test database connection
        try:
            from database_monitoring.utils import test_server_connection
            success, message = test_server_connection(server.id)
            
            if success:
                print(f"✅ Database connection successful!")
                print(f"   {message}")
                
                # Update server status
                server.status = 'online'
                server.last_monitored = timezone.now()
                server.save(update_fields=['status', 'last_monitored'])
                
                return True
            else:
                print(f"❌ Database connection failed: {message}")
                server.status = 'offline'
                server.last_monitored = timezone.now()
                server.save(update_fields=['status', 'last_monitored'])
                return False
                
        except Exception as e:
            print(f"❌ Connection test error: {e}")
            server.status = 'error'
            server.last_monitored = timezone.now()
            server.save(update_fields=['status', 'last_monitored'])
            return False
    
    def collect_initial_metrics(self, server: DatabaseServer) -> bool:
        """Collect initial metrics from the server"""
        print(f"\n=== Collecting Initial Metrics ===")
        
        try:
            from database_monitoring.utils import SQLServerConnector
            connector = SQLServerConnector(server)
            metrics = connector.collect_metrics()
            
            print(f"✅ Initial metrics collected successfully!")
            print(f"   CPU Usage: {metrics.cpu_usage_percent:.1f}%")
            print(f"   Memory: {metrics.memory_usage_mb:.1f}/{metrics.total_memory_mb:.1f} MB")
            print(f"   Connections: {metrics.user_connections}")
            print(f"   Buffer Cache Hit Ratio: {metrics.buffer_cache_hit_ratio:.1f}%")
            
            return True
            
        except Exception as e:
            print(f"⚠️  Could not collect initial metrics: {e}")
            return False
    
    def discover_databases(self, server: DatabaseServer) -> bool:
        """Discover databases on the server"""
        print(f"\n=== Discovering Databases ===")
        
        try:
            from database_monitoring.utils import discover_server_databases
            created, updated, total = discover_server_databases(server.id)
            
            print(f"✅ Database discovery completed!")
            print(f"   Found: {total} databases")
            print(f"   New: {created}, Updated: {updated}")
            
            return True
            
        except Exception as e:
            print(f"⚠️  Could not discover databases: {e}")
            return False
    
    def run(self):
        """Main execution method"""
        print("🚀 ActMon Database Server Addition Tool")
        print("=" * 50)
        print()
        
        # Check prerequisites
        if not self.database_types:
            print("❌ No database types found. Please run setup first:")
            print("   python manage.py setup_database_types")
            return
        
        if not self.users:
            print("❌ No users with admin or database_admin roles found.")
            print("\nTo fix this, you can:")
            print("1. Run the role fix script:")
            print("   python fix_user_role.py")
            print("2. Or manually update user roles in Django admin")
            print("3. Or create a new user with proper role:")
            print("   python manage.py createsuperuser")
            return
        
        # Get database type
        db_type = self.get_database_type()
        
        # Get server details
        server_data = self.get_server_details(db_type)
        
        # Get user assignment
        assigned_users = self.get_user_assignment()
        
        # Create server
        server = self.create_server(db_type, server_data, assigned_users)
        if not server:
            return
        
        # Test connection
        connection_success = self.test_server_connection(server)
        
        # Collect initial metrics if connection successful
        if connection_success:
            self.collect_initial_metrics(server)
            self.discover_databases(server)
        
        # Summary
        print(f"\n=== Summary ===")
        print(f"✅ Server '{server.name}' has been added successfully!")
        print(f"   Connection: {server.hostname}:{server.port}")
        print(f"   Status: {server.status}")
        print(f"   Environment: {server.environment}")
        
        if connection_success:
            print(f"   ✅ Server is online and ready for monitoring")
        else:
            print(f"   ⚠️  Server is offline - please check connection details")
        
        print(f"\n=== Next Steps ===")
        print(f"1. Start the Django server: python manage.py runserver")
        print(f"2. Login as an assigned user")
        print(f"3. Go to: http://127.0.0.1:8000/database/")
        print(f"4. Click on '{server.name}' to view monitoring")
        
        if not connection_success:
            print(f"5. Check connection details and try testing again")

def main():
    """Main function"""
    try:
        adder = ServerAdder()
        adder.run()
    except KeyboardInterrupt:
        print("\n\n👋 Operation cancelled by user")
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main() 