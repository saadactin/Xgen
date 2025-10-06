from django.core.management.base import BaseCommand
from database_monitoring.models import DatabaseServer, DatabaseType

class Command(BaseCommand):
    help = 'Fix MongoDB server configuration'

    def add_arguments(self, parser):
        parser.add_argument(
            '--server-name',
            type=str,
            default='servervikas',
            help='Name of the MongoDB server to fix',
        )
        parser.add_argument(
            '--no-auth',
            action='store_true',
            help='Configure MongoDB without authentication',
        )
        parser.add_argument(
            '--username',
            type=str,
            default='',
            help='MongoDB username (leave empty for no auth)',
        )
        parser.add_argument(
            '--password',
            type=str,
            default='',
            help='MongoDB password (leave empty for no auth)',
        )

    def handle(self, *args, **options):
        server_name = options['server_name']
        no_auth = options['no_auth']
        username = options['username']
        password = options['password']
        
        self.stdout.write(f"🔧 Fixing MongoDB server: {server_name}")
        
        try:
            # Find the MongoDB server
            server = DatabaseServer.objects.get(name=server_name)
            
            if no_auth or (not username and not password):
                # Configure for no authentication
                server.username = ''
                server.password = ''
                self.stdout.write("   🔓 Configured for no authentication")
            else:
                # Configure with authentication
                server.username = username
                server.password = password
                self.stdout.write(f"   🔐 Configured with authentication: {username}")
            
            server.save()
            self.stdout.write(
                self.style.SUCCESS(f'✅ Updated MongoDB server: {server.name}')
            )
            
            # Test the connection
            self.stdout.write("\n🔍 Testing connection...")
            from django.core.management import call_command
            
            try:
                call_command('test_database_connections', 
                           database_type='mongodb',
                           verbose=True,
                           update_status=True)
            except Exception as e:
                self.stdout.write(f"⚠️ Connection test failed: {e}")
            
        except DatabaseServer.DoesNotExist:
            self.stdout.write(
                self.style.ERROR(f'❌ MongoDB server "{server_name}" not found')
            )
            self.stdout.write("Available servers:")
            for server in DatabaseServer.objects.filter(database_type__name='mongodb'):
                self.stdout.write(f"   - {server.name}")
                
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'❌ Error fixing MongoDB server: {str(e)}')
            )