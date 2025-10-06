#!/usr/bin/env python3
"""
Management command to collect SQL average wait stats every 10 minutes
"""

import os
import sys
import django
import time
import schedule
from datetime import datetime, timedelta

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from django.core.management.base import BaseCommand
from django.utils import timezone
from database_monitoring.models import DatabaseServer
from database_monitoring.utils import SQLServerConnector

class Command(BaseCommand):
    help = 'Collect SQL average wait stats every 10 minutes'

    def add_arguments(self, parser):
        parser.add_argument(
            '--continuous',
            action='store_true',
            help='Run continuously every 10 minutes',
        )
        parser.add_argument(
            '--once',
            action='store_true',
            help='Run once and exit',
        )

    def handle(self, *args, **options):
        if options['once']:
            self.collect_stats_once()
        elif options['continuous']:
            self.run_continuously()
        else:
            self.stdout.write(
                self.style.ERROR('Please specify --once or --continuous')
            )

    def collect_stats_once(self):
        """Collect stats once for all active servers"""
        self.stdout.write("🔄 Starting SQL average wait stats collection...")
        
        servers = DatabaseServer.objects.filter(is_active=True)
        
        if not servers.exists():
            self.stdout.write(
                self.style.WARNING("❌ No active servers found")
            )
            return
        
        success_count = 0
        total_servers = servers.count()
        
        for server in servers:
            try:
                self.stdout.write(f"📊 Processing server: {server.name}")
                
                connector = SQLServerConnector(server)
                result = connector.collect_sql_average_wait_stats()
                
                if result:
                    self.stdout.write(
                        self.style.SUCCESS(f"✅ Successfully collected stats for {server.name}")
                    )
                    success_count += 1
                else:
                    self.stdout.write(
                        self.style.ERROR(f"❌ Failed to collect stats for {server.name}")
                    )
                    
            except Exception as e:
                self.stdout.write(
                    self.style.ERROR(f"❌ Error processing server {server.name}: {str(e)}")
                )
                continue
        
        self.stdout.write(
            self.style.SUCCESS(f"📊 Collection Summary: {success_count}/{total_servers} servers processed")
        )

    def run_continuously(self):
        """Run the collection continuously every 10 minutes"""
        self.stdout.write("🔄 Starting continuous SQL average wait stats collection (every 10 minutes)...")
        self.stdout.write("Press Ctrl+C to stop")
        
        # Schedule the job to run every 10 minutes
        schedule.every(10).minutes.do(self.collect_stats_once)
        
        # Run once immediately
        self.collect_stats_once()
        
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