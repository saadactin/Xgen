from django.core.management.base import BaseCommand
from django.utils import timezone
from database_monitoring.models import DatabaseServer
from datetime import timedelta

class Command(BaseCommand):
    help = 'Show database server status summary'

    def handle(self, *args, **options):
        self.stdout.write("🚀 XgenDB-ActBranch Multi-Database Server Status")
        self.stdout.write("=" * 50)
        
        servers = DatabaseServer.objects.filter(is_active=True).select_related('database_type')
        
        if not servers.exists():
            self.stdout.write("❌ No active servers found")
            return
        
        online_count = 0
        offline_count = 0
        
        for server in servers:
            # Calculate last monitored time
            if server.last_monitored:
                time_diff = timezone.now() - server.last_monitored
                if time_diff.days > 0:
                    last_monitored = f"{time_diff.days} day(s) ago"
                elif time_diff.seconds > 3600:
                    hours = time_diff.seconds // 3600
                    last_monitored = f"{hours} hour(s) ago"
                elif time_diff.seconds > 60:
                    minutes = time_diff.seconds // 60
                    last_monitored = f"{minutes} minute(s) ago"
                else:
                    last_monitored = "Just now"
            else:
                last_monitored = "Never monitored"
            
            # Status icon
            if server.status == 'online':
                status_icon = "🟢"
                online_count += 1
            elif server.status == 'offline':
                status_icon = "🔴"
                offline_count += 1
            else:
                status_icon = "🟡"
                offline_count += 1
            
            # Database type icon
            db_type = server.database_type.name.lower()
            if db_type == 'sqlserver':
                db_icon = "🗃️"
            elif db_type == 'mysql':
                db_icon = "🐬"
            elif db_type == 'postgresql':
                db_icon = "🐘"
            elif db_type == 'mongodb':
                db_icon = "🍃"
            else:
                db_icon = "🗄️"
            
            self.stdout.write(f"\n{status_icon} {db_icon} {server.name}")
            self.stdout.write(f"   📍 {server.hostname}:{server.port}")
            self.stdout.write(f"   🏷️  {server.database_type.display_name}")
            self.stdout.write(f"   🏢 {server.get_environment_display()}")
            self.stdout.write(f"   ⏰ Last: {last_monitored}")
            if server.status != 'online':
                self.stdout.write(f"   ⚠️  Status: {server.status.upper()}")
        
        self.stdout.write("\n" + "=" * 50)
        self.stdout.write(f"📊 Summary: {online_count} Online, {offline_count} Offline")
        
        if online_count == servers.count():
            self.stdout.write(self.style.SUCCESS("🎉 All servers are online and monitoring!"))
        elif online_count > 0:
            self.stdout.write(self.style.WARNING(f"⚠️  {offline_count} server(s) need attention"))
        else:
            self.stdout.write(self.style.ERROR("❌ No servers are currently online"))
        
        # Show collection status
        self.stdout.write("\n💡 To collect metrics from all servers:")
        self.stdout.write("   python manage.py start_continuous_collections --once")
        
        self.stdout.write("\n🌐 To view in browser:")
        self.stdout.write("   python manage.py runserver")
        self.stdout.write("   Then visit: http://127.0.0.1:8000/database/")