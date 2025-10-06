#!/usr/bin/env python3
"""
Management command to start all continuous collections every 10 minutes
"""

import os
import sys
import django
import time
import schedule
from datetime import datetime

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from django.core.management.base import BaseCommand
from django.core.management import call_command
from django.utils import timezone
from database_monitoring.models import DatabaseServer

class Command(BaseCommand):
    help = 'Start all continuous collections every 10 minutes'

    def add_arguments(self, parser):
        parser.add_argument(
            '--program-stats-only',
            action='store_true',
            help='Only collect program stats (not other metrics)',
        )
        parser.add_argument(
            '--once',
            action='store_true',
            help='Run once and exit',
        )

    def handle(self, *args, **options):
        if options['once']:
            self.collect_all_once()
        else:
            self.run_continuously(options['program_stats_only'])

    def collect_all_once(self):
        """Collect all stats once for all active servers based on database type"""
        self.stdout.write("🔄 Starting multi-database collections...")
        
        servers = DatabaseServer.objects.filter(is_active=True).select_related('database_type')
        
        if not servers.exists():
            self.stdout.write(
                self.style.WARNING("❌ No active servers found")
            )
            return
        
        success_count = 0
        total_servers = servers.count()
        
        # Group servers by database type for efficient processing
        servers_by_type = {}
        for server in servers:
            db_type = server.database_type.name.lower()
            if db_type not in servers_by_type:
                servers_by_type[db_type] = []
            servers_by_type[db_type].append(server)
        
        self.stdout.write(f"📊 Found {total_servers} servers across {len(servers_by_type)} database types")
        
        for db_type, type_servers in servers_by_type.items():
            self.stdout.write(f"\n🗄️ Processing {len(type_servers)} {db_type.upper()} server(s)...")
            
            for server in type_servers:
                try:
                    self.stdout.write(f"📊 Processing {db_type} server: {server.name}")
                    
                    if db_type == 'sqlserver':
                        self._collect_sqlserver_metrics(server)
                    elif db_type == 'mysql':
                        self._collect_mysql_metrics(server)
                    elif db_type == 'postgresql':
                        self._collect_postgresql_metrics(server)
                    elif db_type == 'mongodb':
                        self._collect_mongodb_metrics(server)
                    else:
                        self.stdout.write(f"  ⚠️ Unsupported database type: {db_type}")
                        continue
                    
                    success_count += 1
                        
                except Exception as e:
                    self.stdout.write(
                        self.style.ERROR(f"❌ Error processing server {server.name}: {str(e)}")
                    )
                    continue
        
        self.stdout.write(
            self.style.SUCCESS(f"📊 Collection Summary: {success_count}/{total_servers} servers processed")
        )
    
    def _collect_sqlserver_metrics(self, server):
        """Collect SQL Server specific metrics"""
        try:
            # Core SQL Server metrics
            call_command('collect_sqlserver_metrics', '--server-id', str(server.id))
            self.stdout.write(f"  ✅ SQL Server core metrics collected")
            
            # SQL Server specific stats
            call_command('collect_sql_program_stats', '--once')
            self.stdout.write(f"  ✅ Program stats collected")
            
            call_command('collect_sql_average_wait_stats', '--once')
            self.stdout.write(f"  ✅ Average wait stats collected")
            
            call_command('collect_sql_user_wait_stats', '--once')
            self.stdout.write(f"  ✅ User wait stats collected")
            
            call_command('collect_drive_io_stats')
            self.stdout.write(f"  ✅ Drive I/O stats collected")
            
        except Exception as e:
            self.stdout.write(f"  ❌ SQL Server collection failed: {e}")
            raise
    
    def _collect_mysql_metrics(self, server):
        """Collect MySQL specific metrics"""
        try:
            call_command('collect_mysql_metrics', '--server-id', str(server.id))
            self.stdout.write(f"  ✅ MySQL metrics collected")
        except Exception as e:
            self.stdout.write(f"  ❌ MySQL collection failed: {e}")
            raise
    
    def _collect_postgresql_metrics(self, server):
        """Collect PostgreSQL specific metrics"""
        try:
            call_command('collect_postgresql_metrics', '--server-id', str(server.id))
            self.stdout.write(f"  ✅ PostgreSQL metrics collected")
        except Exception as e:
            self.stdout.write(f"  ❌ PostgreSQL collection failed: {e}")
            raise
    
    def _collect_mongodb_metrics(self, server):
        """Collect MongoDB specific metrics"""
        try:
            call_command('collect_mongodb_metrics', '--server-id', str(server.id))
            self.stdout.write(f"  ✅ MongoDB metrics collected")
        except Exception as e:
            self.stdout.write(f"  ❌ MongoDB collection failed: {e}")
            raise

    def collect_program_stats_only(self):
        """Collect only program stats"""
        self.stdout.write(f"🔄 [{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] Collecting program stats...")
        try:
            call_command('collect_sql_program_stats', '--once')
            self.stdout.write(f"✅ [{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] Program stats collected")
        except Exception as e:
            self.stdout.write(f"❌ [{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] Program stats failed: {e}")

    def collect_all_stats(self):
        """Collect all stats"""
        self.stdout.write(f"🔄 [{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] Collecting all stats...")
        try:
            # Collect program stats
            call_command('collect_sql_program_stats', '--once')
            
            # Collect average wait stats
            call_command('collect_sql_average_wait_stats', '--once')
            
            # Collect user wait stats
            call_command('collect_sql_user_wait_stats', '--once')
            
            # Collect drive I/O stats
            call_command('collect_drive_io_stats')
            
            self.stdout.write(f"✅ [{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] All stats collected")
        except Exception as e:
            self.stdout.write(f"❌ [{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] Collection failed: {e}")

    def run_continuously(self, program_stats_only=False):
        """Run the collection continuously every 10 minutes"""
        if program_stats_only:
            self.stdout.write("🔄 Starting continuous program stats collection (every 10 minutes)...")
            schedule.every(10).minutes.do(self.collect_program_stats_only)
        else:
            self.stdout.write("🔄 Starting continuous all stats collection (every 10 minutes)...")
            schedule.every(10).minutes.do(self.collect_all_stats)
        
        self.stdout.write("Press Ctrl+C to stop")
        
        # Run once immediately
        if program_stats_only:
            self.collect_program_stats_only()
        else:
            self.collect_all_once()
        
        try:
            while True:
                schedule.run_pending()
                time.sleep(60)  # Check every minute
        except KeyboardInterrupt:
            self.stdout.write("\n🛑 Stopping continuous collection...")
            self.stdout.write(
                self.style.SUCCESS("✅ Collection stopped")
            )

if __name__ == "__main__":
    command = Command()
    command.handle(once=True) 