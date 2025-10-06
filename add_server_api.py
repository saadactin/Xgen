#!/usr/bin/env python3
"""
API-based script to add database servers via REST API
Provides endpoints for programmatic server addition
"""

import os
import sys
import django
import json
import logging
from typing import Dict, Any, List, Tuple
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
import threading
import time

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from database_monitoring.models import DatabaseType, DatabaseServer
from monitoring.models import User
from django.utils import timezone
from django.db import IntegrityError
from django.core.exceptions import ValidationError

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ServerAPIHandler(BaseHTTPRequestHandler):
    """HTTP request handler for server management API"""
    
    def __init__(self, *args, **kwargs):
        self.database_types = {}
        self.users = {}
        self.load_data()
        super().__init__(*args, **kwargs)
    
    def load_data(self):
        """Load database types and users"""
        try:
            # Load database types
            types = DatabaseType.objects.filter(is_active=True)
            for db_type in types:
                self.database_types[db_type.name] = db_type
            
            # Load users
            admin_users = User.objects.filter(role__in=['admin', 'database_admin'])
            for user in admin_users:
                self.users[user.username] = user
            
            # If no users with proper roles found, check for superusers
            if not admin_users.exists():
                superusers = User.objects.filter(is_superuser=True)
                if superusers.exists():
                    logger.info(f"Found {superusers.count()} superuser(s) without proper roles, fixing...")
                    
                    # Try to fix roles automatically
                    for user in superusers:
                        if user.role != 'admin':
                            user.role = 'admin'
                            user.save()
                            logger.info(f"Updated {user.username} role to 'admin'")
                    
                    # Reload users after fixing roles
                    admin_users = User.objects.filter(role__in=['admin', 'database_admin'])
                    for user in admin_users:
                        self.users[user.username] = user
                
        except Exception as e:
            logger.error(f"Error loading data: {e}")
    
    def send_response(self, status_code: int, data: Dict[str, Any] = None):
        """Send JSON response"""
        self.send_response(status_code)
        self.send_header('Content-type', 'application/json')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, PUT, DELETE, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type, Authorization')
        self.end_headers()
        
        if data is None:
            data = {}
        
        response = json.dumps(data, indent=2)
        self.wfile.write(response.encode('utf-8'))
    
    def send_error_response(self, status_code: int, message: str):
        """Send error response"""
        self.send_response(status_code, {
            'error': True,
            'message': message,
            'status_code': status_code
        })
    
    def send_success_response(self, data: Dict[str, Any] = None):
        """Send success response"""
        response_data = {
            'success': True,
            'timestamp': timezone.now().isoformat()
        }
        if data:
            response_data.update(data)
        self.send_response(200, response_data)
    
    def get_request_body(self) -> Dict[str, Any]:
        """Get JSON request body"""
        try:
            content_length = int(self.headers.get('Content-Length', 0))
            if content_length > 0:
                body = self.rfile.read(content_length)
                return json.loads(body.decode('utf-8'))
            return {}
        except Exception as e:
            logger.error(f"Error parsing request body: {e}")
            return {}
    
    def validate_server_data(self, data: Dict[str, Any]) -> Tuple[bool, str]:
        """Validate server configuration data"""
        required_fields = ['name', 'hostname', 'port', 'username', 'password', 'database_type']
        
        for field in required_fields:
            if field not in data or not data[field]:
                return False, f"Missing required field: {field}"
        
        # Validate database type
        if data['database_type'] not in self.database_types:
            available_types = ', '.join(self.database_types.keys())
            return False, f"Invalid database type: {data['database_type']}. Available: {available_types}"
        
        # Validate port
        try:
            port = int(data['port'])
            if not (1 <= port <= 65535):
                return False, f"Invalid port number: {port}"
        except (ValueError, TypeError):
            return False, f"Invalid port: {data['port']}"
        
        # Validate environment
        valid_environments = ['production', 'staging', 'development', 'testing']
        if 'environment' in data and data['environment'] not in valid_environments:
            return False, f"Invalid environment: {data['environment']}"
        
        return True, ""
    
    def create_server(self, data: Dict[str, Any]) -> Tuple[bool, str, DatabaseServer]:
        """Create a database server"""
        try:
            # Validate data
            is_valid, error_msg = self.validate_server_data(data)
            if not is_valid:
                return False, error_msg, None
            
            db_type = self.database_types[data['database_type']]
            
            # Get assigned users
            assigned_users = []
            if 'assigned_users' in data:
                for username in data['assigned_users']:
                    if username in self.users:
                        assigned_users.append(self.users[username])
            
            # Default to database admins if no users specified
            if not assigned_users:
                assigned_users = [user for user in self.users.values() 
                                if hasattr(user, 'role') and user.role == 'database_admin']
            
            if not assigned_users:
                return False, "No users available for assignment", None
            
            # Get created_by user
            created_by = assigned_users[0]
            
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
            
            return True, "Server created successfully", server
            
        except IntegrityError:
            return False, f"Server with hostname {data['hostname']} and port {data['port']} already exists", None
        except Exception as e:
            logger.error(f"Error creating server: {e}")
            return False, f"Failed to create server: {str(e)}", None
    
    def test_connection(self, server: DatabaseServer) -> Tuple[bool, str]:
        """Test server connection"""
        try:
            from database_monitoring.utils import test_server_connection
            success, message = test_server_connection(server.id)
            
            if success:
                server.status = 'online'
                status_msg = "Connection successful"
            else:
                server.status = 'offline'
                status_msg = f"Connection failed: {message}"
            
            server.last_monitored = timezone.now()
            server.save(update_fields=['status', 'last_monitored'])
            
            return success, status_msg
            
        except Exception as e:
            logger.error(f"Connection test error: {e}")
            server.status = 'error'
            server.last_monitored = timezone.now()
            server.save(update_fields=['status', 'last_monitored'])
            return False, f"Connection test error: {str(e)}"
    
    def handle_add_server(self):
        """Handle POST /add-server endpoint"""
        if self.command != 'POST':
            self.send_error_response(405, "Method not allowed")
            return
        
        data = self.get_request_body()
        if not data:
            self.send_error_response(400, "Invalid JSON data")
            return
        
        # Create server
        success, message, server = self.create_server(data)
        if not success:
            self.send_error_response(400, message)
            return
        
        # Test connection if requested
        test_connection = data.get('test_connection', True)
        connection_success = False
        connection_message = ""
        
        if test_connection:
            connection_success, connection_message = self.test_connection(server)
        
        # Prepare response
        response_data = {
            'server_id': str(server.id),
            'server_name': server.name,
            'hostname': server.hostname,
            'port': server.port,
            'environment': server.environment,
            'status': server.status,
            'assigned_users_count': server.assigned_admins.count(),
            'connection_tested': test_connection,
            'connection_success': connection_success,
            'connection_message': connection_message
        }
        
        self.send_success_response(response_data)
    
    def handle_list_servers(self):
        """Handle GET /servers endpoint"""
        if self.command != 'GET':
            self.send_error_response(405, "Method not allowed")
            return
        
        try:
            servers = DatabaseServer.objects.filter(is_active=True).order_by('-created_at')
            
            servers_data = []
            for server in servers:
                servers_data.append({
                    'id': str(server.id),
                    'name': server.name,
                    'hostname': server.hostname,
                    'port': server.port,
                    'database_type': server.database_type.name,
                    'environment': server.environment,
                    'status': server.status,
                    'last_monitored': server.last_monitored.isoformat() if server.last_monitored else None,
                    'created_at': server.created_at.isoformat(),
                    'assigned_users_count': server.assigned_admins.count()
                })
            
            self.send_success_response({
                'servers': servers_data,
                'total_count': len(servers_data)
            })
            
        except Exception as e:
            logger.error(f"Error listing servers: {e}")
            self.send_error_response(500, f"Error listing servers: {str(e)}")
    
    def handle_get_server(self, server_id: str):
        """Handle GET /servers/{id} endpoint"""
        if self.command != 'GET':
            self.send_error_response(405, "Method not allowed")
            return
        
        try:
            server = DatabaseServer.objects.get(id=server_id, is_active=True)
            
            server_data = {
                'id': str(server.id),
                'name': server.name,
                'hostname': server.hostname,
                'port': server.port,
                'database_type': server.database_type.name,
                'environment': server.environment,
                'status': server.status,
                'location': server.location,
                'description': server.description,
                'last_monitored': server.last_monitored.isoformat() if server.last_monitored else None,
                'created_at': server.created_at.isoformat(),
                'updated_at': server.updated_at.isoformat(),
                'assigned_users': [user.username for user in server.assigned_admins.all()],
                'created_by': server.created_by.username
            }
            
            self.send_success_response(server_data)
            
        except DatabaseServer.DoesNotExist:
            self.send_error_response(404, f"Server with ID {server_id} not found")
        except Exception as e:
            logger.error(f"Error getting server: {e}")
            self.send_error_response(500, f"Error getting server: {str(e)}")
    
    def handle_test_connection(self, server_id: str):
        """Handle POST /servers/{id}/test-connection endpoint"""
        if self.command != 'POST':
            self.send_error_response(405, "Method not allowed")
            return
        
        try:
            server = DatabaseServer.objects.get(id=server_id, is_active=True)
            success, message = self.test_connection(server)
            
            self.send_success_response({
                'server_id': str(server.id),
                'server_name': server.name,
                'connection_success': success,
                'message': message,
                'status': server.status
            })
            
        except DatabaseServer.DoesNotExist:
            self.send_error_response(404, f"Server with ID {server_id} not found")
        except Exception as e:
            logger.error(f"Error testing connection: {e}")
            self.send_error_response(500, f"Error testing connection: {str(e)}")
    
    def handle_options(self):
        """Handle OPTIONS requests for CORS"""
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, PUT, DELETE, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type, Authorization')
        self.end_headers()
    
    def do_GET(self):
        """Handle GET requests"""
        try:
            parsed_url = urlparse(self.path)
            path = parsed_url.path
            
            if path == '/servers':
                self.handle_list_servers()
            elif path.startswith('/servers/') and len(path.split('/')) == 3:
                server_id = path.split('/')[2]
                self.handle_get_server(server_id)
            elif path == '/health':
                self.send_success_response({'status': 'healthy'})
            else:
                self.send_error_response(404, "Endpoint not found")
                
        except Exception as e:
            logger.error(f"Error handling GET request: {e}")
            self.send_error_response(500, f"Internal server error: {str(e)}")
    
    def do_POST(self):
        """Handle POST requests"""
        try:
            parsed_url = urlparse(self.path)
            path = parsed_url.path
            
            if path == '/add-server':
                self.handle_add_server()
            elif path.startswith('/servers/') and path.endswith('/test-connection'):
                server_id = path.split('/')[2]
                self.handle_test_connection(server_id)
            else:
                self.send_error_response(404, "Endpoint not found")
                
        except Exception as e:
            logger.error(f"Error handling POST request: {e}")
            self.send_error_response(500, f"Internal server error: {str(e)}")
    
    def do_OPTIONS(self):
        """Handle OPTIONS requests"""
        self.handle_options()

def start_api_server(host: str = 'localhost', port: int = 8080):
    """Start the API server"""
    server_address = (host, port)
    httpd = HTTPServer(server_address, ServerAPIHandler)
    
    print(f"🚀 Starting ActMon Server API on http://{host}:{port}")
    print("Available endpoints:")
    print("  POST /add-server          - Add a new server")
    print("  GET  /servers             - List all servers")
    print("  GET  /servers/{id}        - Get server details")
    print("  POST /servers/{id}/test-connection - Test server connection")
    print("  GET  /health              - Health check")
    print()
    print("Press Ctrl+C to stop the server")
    
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n👋 Shutting down server...")
        httpd.shutdown()

def main():
    """Main function"""
    import argparse
    
    parser = argparse.ArgumentParser(description='ActMon Server Management API')
    parser.add_argument('--host', default='localhost', help='Host to bind to (default: localhost)')
    parser.add_argument('--port', type=int, default=8080, help='Port to bind to (default: 8080)')
    
    args = parser.parse_args()
    
    start_api_server(args.host, args.port)

if __name__ == "__main__":
    main() 