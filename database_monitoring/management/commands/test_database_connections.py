from django.core.management.base import BaseCommand
from django.utils import timezone
from database_monitoring.models import DatabaseServer, DatabaseType
from database_monitoring.utils import get_database_connector
import logging

logger = logging.getLogger(__name__)

class Command(BaseCommand):
    help = 'Test connections to all configured database servers or specific server'

    def add_arguments(self, parser):
        parser.add_argument(
            '--server-id',
            type=str,
            help='Test connection for a specific server only',
        )
        parser.add_argument(
            '--database-type',
            type=str,
            choices=['sqlserver', 'mysql', 'postgresql', 'mongodb'],
            help='Test connections for a specific database type only',
        )
        parser.add_argument(
            '--verbose',
            action='store_true',
            help='Enable verbose output',
        )
        parser.add_argument(
            '--update-status',
            action='store_true',
            help='Update server status based on connection test results',
        )

    def handle(self, *args, **options):
        verbose = options['verbose']
        server_id = options.get('server_id')
        database_type = options.get('database_type')
        update_status = options.get('update_status', False)
        
        if verbose:
            self.stdout.write(f"🔍 Starting database connection tests at {timezone.now()}")
        
        if server_id:
            # Test connection for specific server
            self.test_specific_server(server_id, verbose, update_status)
        elif database_type:
            # Test connections for specific database type
            self.test_database_type(database_type, verbose, update_status)
        else:
            # Test connections for all servers
            self.test_all_servers(verbose, update_status)

    def test_specific_server(self, server_id, verbose=False, update_status=False):
        """Test connection for a specific server"""
        try:
            server = DatabaseServer.objects.get(id=server_id)
            success, message = self.test_server_connection(server, verbose, update_status)
            
            if success:
                self.stdout.write(
                    self.style.SUCCESS(f'✅ Connection test passed for {server.name}')
                )
                if verbose:
                    self.stdout.write(f"   {message}")
            else:
                self.stdout.write(
                    self.style.ERROR(f'❌ Connection test failed for {server.name}')
                )
                self.stdout.write(f"   {message}")
                
        except DatabaseServer.DoesNotExist:
            self.stdout.write(
                self.style.ERROR(f'❌ Server with ID {server_id} not found')
            )

    def test_database_type(self, db_type, verbose=False, update_status=False):
        """Test connections for all servers of a specific database type"""
        servers = DatabaseServer.objects.filter(
            database_type__name=db_type,
            is_active=True
        ).select_related('database_type')
        
        if not servers.exists():
            self.stdout.write(
                self.style.WARNING(f'⚠️ No active {db_type} servers found')
            )
            return
        
        self.stdout.write(f"🔍 Testing {servers.count()} {db_type.upper()} server(s)...")
        
        success_count = 0
        for server in servers:
            success, message = self.test_server_connection(server, verbose, update_status)
            if success:
                success_count += 1
        
        self.stdout.write(
            self.style.SUCCESS(
                f'📊 {db_type.upper()} connection tests: {success_count}/{servers.count()} successful'
            )
        )

    def test_all_servers(self, verbose=False, update_status=False):
        """Test connections for all active servers grouped by database type"""
        servers = DatabaseServer.objects.filter(is_active=True).select_related('database_type')
        
        if not servers.exists():
            self.stdout.write(
                self.style.WARNING('⚠️ No active servers found')
            )
            return
        
        # Group servers by database type
        servers_by_type = {}
        for server in servers:
            db_type = server.database_type.name.lower()
            if db_type not in servers_by_type:
                servers_by_type[db_type] = []
            servers_by_type[db_type].append(server)
        
        self.stdout.write(f"🔍 Testing {servers.count()} server(s) across {len(servers_by_type)} database types...")
        
        total_success = 0
        total_servers = 0
        
        for db_type, type_servers in servers_by_type.items():
            self.stdout.write(f"\n🗄️ Testing {len(type_servers)} {db_type.upper()} server(s)...")
            
            success_count = 0
            for server in type_servers:
                success, message = self.test_server_connection(server, verbose, update_status)
                if success:
                    success_count += 1
                total_servers += 1
            
            total_success += success_count
            self.stdout.write(f"   📊 {db_type.upper()}: {success_count}/{len(type_servers)} successful")
        
        self.stdout.write(f"\n🎯 Overall Results: {total_success}/{total_servers} servers online")
        
        if update_status:
            self.stdout.write("📝 Server statuses have been updated based on connection test results.")

    def test_server_connection(self, server, verbose=False, update_status=False):
        """Test connection for a single server"""
        try:
            if verbose:
                self.stdout.write(f"🔄 Testing {server.database_type.name} server: {server.name} ({server.hostname}:{server.port})")
            
            connector = get_database_connector(server)
            success, message = connector.test_connection()
            
            if verbose:
                if success:
                    self.stdout.write(f"  ✅ {message}")
                else:
                    self.stdout.write(f"  ❌ {message}")
            
            if update_status:
                # Update server status based on connection test
                if success:
                    server.status = 'online'
                else:
                    server.status = 'offline'
                server.last_monitored = timezone.now()
                server.save(update_fields=['status', 'last_monitored'])
            
            return success, message
            
        except Exception as e:
            error_message = f"Connection test error: {str(e)}"
            logger.error(f"Failed to test connection for {server.name}: {error_message}")
            
            if update_status:
                server.status = 'error'
                server.last_monitored = timezone.now()
                server.save(update_fields=['status', 'last_monitored'])
            
            return False, error_message

    def add_arguments(self, parser):
        parser.add_argument(
            '--server-id',
            type=str,
            help='Test connection for a specific server only',
        )
        parser.add_argument(
            '--database-type',
            type=str,
            choices=['sqlserver', 'mysql', 'postgresql', 'mongodb'],
            help='Test connections for a specific database type only',
        )
        parser.add_argument(
            '--verbose',
            action='store_true',
            help='Enable verbose output',
        )
        parser.add_argument(
            '--update-status',
            action='store_true',
            help='Update server status based on connection test results',
        )
        parser.add_argument(
            '--setup-sample-servers',
            action='store_true',
            help='Create sample server configurations for testing (requires setup_database_types first)',
        )

    def handle(self, *args, **options):
        if options.get('setup_sample_servers'):
            self.setup_sample_servers()
            return
        
        verbose = options['verbose']
        server_id = options.get('server_id')
        database_type = options.get('database_type')
        update_status = options.get('update_status', False)
        
        if verbose:
            self.stdout.write(f"🔍 Starting database connection tests at {timezone.now()}")
        
        if server_id:
            # Test connection for specific server
            self.test_specific_server(server_id, verbose, update_status)
        elif database_type:
            # Test connections for specific database type
            self.test_database_type(database_type, verbose, update_status)
        else:
            # Test connections for all servers
            self.test_all_servers(verbose, update_status)

    def setup_sample_servers(self):
        """Create sample server configurations for testing different database types"""
        self.stdout.write("🚀 Setting up sample database servers for testing...")
        
        # First ensure database types exist
        from django.core.management import call_command
        call_command('setup_database_types')
        
        # Get database types
        try:
            sqlserver_type = DatabaseType.objects.get(name='sqlserver')
            mysql_type = DatabaseType.objects.get(name='mysql')
            postgresql_type = DatabaseType.objects.get(name='postgresql')
            mongodb_type = DatabaseType.objects.get(name='mongodb')
        except DatabaseType.DoesNotExist as e:
            self.stdout.write(
                self.style.ERROR(f"❌ Database type not found: {e}")
            )
            return
        
        from monitoring.models import User
        admin_user = User.objects.filter(is_superuser=True).first()
        if not admin_user:
            self.stdout.write(
                self.style.WARNING("⚠️ No admin user found, creating default admin user...")
            )
            admin_user = User.objects.create_superuser('admin', 'admin@example.com', 'admin123')
        
        sample_servers = [
            {
                'name': 'Sample SQL Server',
                'hostname': 'localhost',
                'port': 1433,
                'database_type': sqlserver_type,
                'username': 'sa',
                'password': 'YourPassword123',
                'environment': 'development',
                'description': 'Sample SQL Server for testing'
            },
            {
                'name': 'Sample MySQL Server',
                'hostname': 'localhost',
                'port': 3306,
                'database_type': mysql_type,
                'username': 'root',
                'password': 'password',
                'environment': 'development',
                'description': 'Sample MySQL server for testing'
            },
            {
                'name': 'Sample PostgreSQL Server',
                'hostname': 'localhost',
                'port': 5432,
                'database_type': postgresql_type,
                'username': 'postgres',
                'password': 'password',
                'environment': 'development',
                'description': 'Sample PostgreSQL server for testing'
            },
            {
                'name': 'Sample MongoDB Server',
                'hostname': 'localhost',
                'port': 27017,
                'database_type': mongodb_type,
                'username': '',
                'password': '',
                'environment': 'development',
                'description': 'Sample MongoDB server for testing (no auth)'
            }
        ]
        
        created_count = 0
        for server_config in sample_servers:
            server, created = DatabaseServer.objects.get_or_create(
                name=server_config['name'],
                hostname=server_config['hostname'],
                port=server_config['port'],
                defaults={
                    **server_config,
                    'created_by': admin_user,
                    'status': 'offline'
                }
            )
            
            if created:
                created_count += 1
                self.stdout.write(f"  ✅ Created: {server.name}")
            else:
                self.stdout.write(f"  ℹ️ Already exists: {server.name}")
        
        self.stdout.write(
            self.style.SUCCESS(f"📊 Sample server setup complete! Created {created_count} new servers.")
        )
        self.stdout.write("\n💡 You can now test connections using:")
        self.stdout.write("   python manage.py test_database_connections")
        self.stdout.write("   python manage.py test_database_connections --verbose")
        self.stdout.write("   python manage.py test_database_connections --database-type mysql")