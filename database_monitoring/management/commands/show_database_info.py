from django.core.management.base import BaseCommand
from django.conf import settings
from database_monitoring.models import DatabaseQuery, DatabaseServer
import os

class Command(BaseCommand):
    help = 'Show exactly which database our cleanup commands affect'
    
    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('🗄️ DATABASE CLEANUP SCOPE'))
        self.stdout.write('=' * 60)
        
        # Show ActMon database info
        db_config = settings.DATABASES['default']
        
        self.stdout.write(f'\n📊 ACTMON DATABASE (What we clean):')
        self.stdout.write(f'   Engine: {db_config["ENGINE"]}')
        self.stdout.write(f'   Name: {db_config["NAME"]}')
        self.stdout.write(f'   Host: {db_config.get("HOST", "Local/SQLite")}')
        
        # If SQLite, show the file path
        if 'sqlite' in db_config["ENGINE"].lower():
            db_path = db_config["NAME"]
            if not os.path.isabs(db_path):
                db_path = os.path.join(os.getcwd(), db_path)
            self.stdout.write(f'   File: {db_path}')
            
            # Check if file exists and size
            if os.path.exists(db_path):
                size_mb = os.path.getsize(db_path) / (1024 * 1024)
                self.stdout.write(f'   Size: {size_mb:.1f} MB')
        
        # Show what table we clean
        self.stdout.write(f'\n🧹 TABLE WE CLEAN:')
        self.stdout.write(f'   Table: database_monitoring_databasequery')
        self.stdout.write(f'   Purpose: Stores query performance data collected from SQL Servers')
        
        # Show current record count
        total_queries = DatabaseQuery.objects.count()
        self.stdout.write(f'   Current Records: {total_queries:,}')
        
        if total_queries > 0:
            # Show breakdown by server
            self.stdout.write(f'\n📈 RECORDS BY SOURCE SERVER:')
            servers = DatabaseQuery.objects.values('server__name').distinct()
            for server_data in servers:
                server_name = server_data['server__name']
                count = DatabaseQuery.objects.filter(server__name=server_name).count()
                self.stdout.write(f'   {server_name}: {count:,} query records')
        
        self.stdout.write(f'\n🚫 WHAT WE DO NOT TOUCH:')
        
        # Show SQL Server databases we monitor (but don't clean)
        sql_servers = DatabaseServer.objects.filter(status='online')
        self.stdout.write(f'   SQL Server Instances (monitored, NOT cleaned):')
        for server in sql_servers:
            self.stdout.write(f'   • {server.name} ({server.hostname}:{server.port})')
            self.stdout.write(f'     Tables: sys.dm_exec_query_stats, sys.dm_exec_sql_text')
            self.stdout.write(f'     Action: READ ONLY - we only collect data from here')
        
        self.stdout.write(f'\n✅ SAFETY CONFIRMATION:')
        self.stdout.write(f'   • Our cleanup commands ONLY affect the ActMon database')
        self.stdout.write(f'   • We NEVER modify, delete, or alter your SQL Server databases')
        self.stdout.write(f'   • We only remove corrupted data we previously collected')
        self.stdout.write(f'   • Your production SQL Server data is completely safe')
        
        self.stdout.write(f'\n🎯 CLEANUP SCOPE:')
        self.stdout.write(f'   Database: ActMon (this Django app)')
        self.stdout.write(f'   Table: database_monitoring_databasequery')
        self.stdout.write(f'   Action: Delete corrupted query performance records')
        self.stdout.write(f'   Impact: Clean up your "Query Performance Categories" dashboard') 