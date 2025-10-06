#!/usr/bin/env python3
"""
Batch script to add database servers programmatically
Supports command-line arguments and configuration files
"""

import os
import sys
import django
import argparse
import json
import yaml
from typing import Dict, Any, List

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from database_monitoring.models import DatabaseType, DatabaseServer
from monitoring.models import User
from django.utils import timezone
from django.db import IntegrityError

class BatchServerAdder:
    """Class to handle batch server addition"""
    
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
        except Exception as e:
            print(f"❌ Error loading database types: {e}")
            sys.exit(1)
    
    def load_users(self):
        """Load available users for assignment"""
        try:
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
                        
        except Exception as e:
            print(f"❌ Error loading users: {e}")
            sys.exit(1)
    
    def validate_server_data(self, data: Dict[str, Any]) -> bool:
        """Validate server configuration data"""
        required_fields = ['name', 'hostname', 'port', 'username', 'password', 'database_type']
        
        for field in required_fields:
            if field not in data or not data[field]:
                print(f"❌ Missing required field: {field}")
                return False
        
        # Validate database type
        if data['database_type'] not in self.database_types:
            print(f"❌ Invalid database type: {data['database_type']}")
            print(f"   Available types: {', '.join(self.database_types.keys())}")
            return False
        
        # Validate port
        try:
            port = int(data['port'])
            if not (1 <= port <= 65535):
                print(f"❌ Invalid port number: {port}")
                return False
        except (ValueError, TypeError):
            print(f"❌ Invalid port: {data['port']}")
            return False
        
        # Validate environment
        valid_environments = ['production', 'staging', 'development', 'testing']
        if 'environment' in data and data['environment'] not in valid_environments:
            print(f"❌ Invalid environment: {data['environment']}")
            print(f"   Valid environments: {', '.join(valid_environments)}")
            return False
        
        return True
    
    def get_assigned_users(self, usernames: List[str] = None) -> List[User]:
        """Get users to assign to the server"""
        if not usernames:
            # Default to database admins
            return [user for user in self.users.values() if hasattr(user, 'role') and user.role == 'database_admin']
        
        assigned_users = []
        for username in usernames:
            if username in self.users:
                assigned_users.append(self.users[username])
            else:
                print(f"⚠️  User not found: {username}")
        
        return assigned_users
    
    def create_server(self, data: Dict[str, Any], assigned_users: List[User] = None) -> DatabaseServer:
        """Create a database server"""
        try:
            db_type = self.database_types[data['database_type']]
            
            # Get created_by user
            created_by = assigned_users[0] if assigned_users else list(self.users.values())[0]
            
            # Set defaults
            environment = data.get('environment', 'development')
            location = data.get('location', '')
            description = data.get('description', '')
            
            # Create the server
            server = DatabaseServer.objects.create(
                name=data['name'],
                hostname=data['hostname'],
                port=int(data['port']),
                username=data['username'],
                password=data['password'],
                database_type=db_type,
                environment=environment,
                location=location,
                description=description,
                status='unknown',
                created_by=created_by,
                created_at=timezone.now()
            )
            
            # Assign users
            if assigned_users:
                server.assigned_admins.set(assigned_users)
            
            return server
            
        except IntegrityError:
            print(f"❌ Server with hostname {data['hostname']} and port {data['port']} already exists")
            return None
        except Exception as e:
            print(f"❌ Failed to create server: {e}")
            return None
    
    def test_connection(self, server: DatabaseServer) -> bool:
        """Test server connection"""
        try:
            from database_monitoring.utils import test_server_connection
            success, message = test_server_connection(server.id)
            
            if success:
                server.status = 'online'
                print(f"✅ Connection successful: {message}")
            else:
                server.status = 'offline'
                print(f"❌ Connection failed: {message}")
            
            server.last_monitored = timezone.now()
            server.save(update_fields=['status', 'last_monitored'])
            return success
            
        except Exception as e:
            print(f"❌ Connection test error: {e}")
            server.status = 'error'
            server.last_monitored = timezone.now()
            server.save(update_fields=['status', 'last_monitored'])
            return False
    
    def add_single_server(self, data: Dict[str, Any], test_connection: bool = True) -> bool:
        """Add a single server"""
        print(f"\n=== Adding Server: {data['name']} ===")
        
        # Validate data
        if not self.validate_server_data(data):
            return False
        
        # Get assigned users
        assigned_users = self.get_assigned_users(data.get('assigned_users', []))
        
        # Create server
        server = self.create_server(data, assigned_users)
        if not server:
            return False
        
        print(f"✅ Server created successfully!")
        print(f"   ID: {server.id}")
        print(f"   Connection: {server.hostname}:{server.port}")
        print(f"   Environment: {server.environment}")
        print(f"   Assigned to {len(assigned_users)} user(s)")
        
        # Test connection if requested
        if test_connection:
            self.test_connection(server)
        
        return True
    
    def add_servers_from_file(self, file_path: str, test_connection: bool = True) -> int:
        """Add multiple servers from a file"""
        print(f"📁 Loading servers from: {file_path}")
        
        try:
            if file_path.endswith('.json'):
                with open(file_path, 'r') as f:
                    servers_data = json.load(f)
            elif file_path.endswith(('.yml', '.yaml')):
                with open(file_path, 'r') as f:
                    servers_data = yaml.safe_load(f)
            else:
                print(f"❌ Unsupported file format: {file_path}")
                return 0
            
            # Handle both single server and list of servers
            if isinstance(servers_data, dict):
                servers_data = [servers_data]
            
            print(f"📋 Found {len(servers_data)} server(s) to add")
            
            success_count = 0
            for i, server_data in enumerate(servers_data, 1):
                print(f"\n--- Server {i}/{len(servers_data)} ---")
                if self.add_single_server(server_data, test_connection):
                    success_count += 1
            
            print(f"\n📊 Summary: {success_count}/{len(servers_data)} servers added successfully")
            return success_count
            
        except FileNotFoundError:
            print(f"❌ File not found: {file_path}")
            return 0
        except Exception as e:
            print(f"❌ Error reading file: {e}")
            return 0

def create_sample_config():
    """Create a sample configuration file"""
    sample_config = {
        "servers": [
            {
                "name": "Production SQL Server",
                "hostname": "prod-sql.company.com",
                "port": 1433,
                "username": "monitor_user",
                "password": "secure_password",
                "database_type": "sqlserver",
                "environment": "production",
                "location": "Data Center 1",
                "description": "Main production SQL Server",
                "assigned_users": ["admin", "dbadmin"]
            },
            {
                "name": "Development SQL Server",
                "hostname": "localhost",
                "port": 1433,
                "username": "sa",
                "password": "dev_password",
                "database_type": "sqlserver",
                "environment": "development",
                "description": "Local development server"
            }
        ]
    }
    
    # Save as JSON
    with open('sample_servers.json', 'w') as f:
        json.dump(sample_config, f, indent=2)
    
    # Save as YAML
    try:
        with open('sample_servers.yml', 'w') as f:
            yaml.dump(sample_config, f, default_flow_style=False, indent=2)
    except ImportError:
        print("⚠️  PyYAML not installed, skipping YAML sample")
    
    print("✅ Sample configuration files created:")
    print("   - sample_servers.json")
    print("   - sample_servers.yml")

def main():
    """Main function"""
    parser = argparse.ArgumentParser(description='Add database servers programmatically')
    parser.add_argument('--file', '-f', help='Configuration file (JSON or YAML)')
    parser.add_argument('--name', help='Server name')
    parser.add_argument('--hostname', help='Server hostname')
    parser.add_argument('--port', type=int, help='Server port')
    parser.add_argument('--username', help='Database username')
    parser.add_argument('--password', help='Database password')
    parser.add_argument('--database-type', help='Database type (sqlserver, mysql, etc.)')
    parser.add_argument('--environment', default='development', 
                       choices=['production', 'staging', 'development', 'testing'],
                       help='Server environment')
    parser.add_argument('--location', help='Server location')
    parser.add_argument('--description', help='Server description')
    parser.add_argument('--assigned-users', nargs='+', help='Usernames to assign')
    parser.add_argument('--no-test', action='store_true', help='Skip connection testing')
    parser.add_argument('--create-sample', action='store_true', help='Create sample configuration files')
    
    args = parser.parse_args()
    
    if args.create_sample:
        create_sample_config()
        return
    
    if args.file:
        # Add servers from file
        adder = BatchServerAdder()
        success_count = adder.add_servers_from_file(args.file, not args.no_test)
        sys.exit(0 if success_count > 0 else 1)
    
    elif args.name and args.hostname and args.port and args.username and args.password and args.database_type:
        # Add single server from command line
        server_data = {
            'name': args.name,
            'hostname': args.hostname,
            'port': args.port,
            'username': args.username,
            'password': args.password,
            'database_type': args.database_type,
            'environment': args.environment,
            'location': args.location or '',
            'description': args.description or '',
            'assigned_users': args.assigned_users or []
        }
        
        adder = BatchServerAdder()
        success = adder.add_single_server(server_data, not args.no_test)
        sys.exit(0 if success else 1)
    
    else:
        print("❌ Please provide either --file or all required server parameters")
        print("\nExamples:")
        print("  # Add from file:")
        print("  python add_server_batch.py --file servers.json")
        print("  python add_server_batch.py --file servers.yml")
        print("\n  # Add single server:")
        print("  python add_server_batch.py --name 'My Server' --hostname localhost --port 1433 --username sa --password mypass --database-type sqlserver")
        print("\n  # Create sample config:")
        print("  python add_server_batch.py --create-sample")
        sys.exit(1)

if __name__ == "__main__":
    main() 