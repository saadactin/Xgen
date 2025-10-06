from django.core.management.base import BaseCommand
from django.utils import timezone
from database_monitoring.models import DatabaseServer, DatabaseType
from monitoring.models import User

class Command(BaseCommand):
    help = 'Add MySQL server with root credentials'

    def add_arguments(self, parser):
        parser.add_argument(
            '--hostname',
            type=str,
            default='localhost',
            help='MySQL server hostname (default: localhost)',
        )
        parser.add_argument(
            '--port',
            type=int,
            default=3306,
            help='MySQL server port (default: 3306)',
        )
        parser.add_argument(
            '--username',
            type=str,
            default='root',
            help='MySQL username (default: root)',
        )
        parser.add_argument(
            '--password',
            type=str,
            default='root',
            help='MySQL password (default: root)',
        )
        parser.add_argument(
            '--name',
            type=str,
            default='Local MySQL Server',
            help='Friendly name for the server (default: Local MySQL Server)',
        )

    def handle(self, *args, **options):
        hostname = options['hostname']
        port = options['port']
        username = options['username']
        password = options['password']
        name = options['name']
        
        self.stdout.write(f"🚀 Adding MySQL server: {name}")
        self.stdout.write(f"   📍 Host: {hostname}:{port}")
        self.stdout.write(f"   👤 User: {username}")
        
        try:
            # Get MySQL database type
            mysql_type = DatabaseType.objects.get(name='mysql')
            
            # Get or create admin user
            admin_user = User.objects.filter(is_superuser=True).first()
            if not admin_user:
                self.stdout.write("⚠️ No admin user found, creating one...")
                admin_user = User.objects.create_superuser('admin', 'admin@example.com', 'admin123')
                self.stdout.write("✅ Created admin user: admin/admin123")
            
            # Create or update MySQL server
            server, created = DatabaseServer.objects.get_or_create(
                hostname=hostname,
                port=port,
                database_type=mysql_type,
                defaults={
                    'name': name,
                    'username': username,
                    'password': password,
                    'environment': 'development',
                    'description': f'MySQL server at {hostname}:{port}',
                    'created_by': admin_user,
                    'status': 'offline',
                    'is_active': True
                }
            )
            
            if created:
                self.stdout.write(
                    self.style.SUCCESS(f'✅ Successfully created MySQL server: {server.name}')
                )
            else:
                # Update credentials if server already exists
                server.username = username
                server.password = password
                server.name = name
                server.is_active = True
                server.save()
                self.stdout.write(
                    self.style.SUCCESS(f'✅ Updated existing MySQL server: {server.name}')
                )
            
            self.stdout.write(f"📊 Server ID: {server.id}")
            self.stdout.write(f"🔧 Environment: {server.environment}")
            
            # Test the connection
            self.stdout.write("\n🔍 Testing connection...")
            from django.core.management import call_command
            
            try:
                call_command('test_database_connections', 
                           server_id=str(server.id), 
                           update_status=True,
                           verbose=True)
            except Exception as e:
                self.stdout.write(f"⚠️ Connection test failed: {e}")
                self.stdout.write("💡 Make sure MySQL is running and credentials are correct")
            
            self.stdout.write("\n🎯 Next steps:")
            self.stdout.write("   1. Ensure MySQL server is running")
            self.stdout.write("   2. Test connection: python manage.py test_database_connections --verbose")
            self.stdout.write("   3. Collect metrics: python manage.py collect_mysql_metrics --verbose")
            self.stdout.write("   4. Start monitoring: python manage.py start_continuous_collections --once")
            
        except DatabaseType.DoesNotExist:
            self.stdout.write(
                self.style.ERROR('❌ MySQL database type not found. Run: python manage.py setup_database_types')
            )
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'❌ Error adding MySQL server: {str(e)}')
            )