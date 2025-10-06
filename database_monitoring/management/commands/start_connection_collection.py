#!/usr/bin/env python3
"""
Management command to start continuous connection data collection every 10 minutes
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
    help = 'Start continuous connection data collection every 10 minutes'

    def add_arguments(self, parser):
        parser.add_argument(
            '--once',
            action='store_true',
            help='Run once and exit',
        )
        parser.add_argument(
            '--server-id',
            type=str,
            help='Collect data for a specific server ID only',
        )

    def handle(self, *args, **options):
        if options['once']:
            self.collect_connection_data_once(options['server_id'])
        else:
            self.run_continuously(options['server_id'])

    def collect_connection_data_once(self, server_id=None):
        """Collect connection data once"""
        self.stdout.write(f"🔄 [{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] Starting connection data collection...")
        
        try:
            if server_id:
                call_command('collect_connection_data', '--server-id', server_id)
            else:
                call_command('collect_connection_data')
            
            self.stdout.write(
                self.style.SUCCESS(f"✅ [{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] Connection data collection completed")
            )
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f"❌ [{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] Error collecting connection data: {e}")
            )

    def run_continuously(self, server_id=None):
        """Run the collection continuously every 10 minutes"""
        self.stdout.write("🔄 Starting continuous connection data collection (every 10 minutes)...")
        self.stdout.write("Press Ctrl+C to stop")
        
        # Schedule the job to run every 10 minutes
        schedule.every(10).minutes.do(self.collect_connection_data_once, server_id)
        
        # Run once immediately
        self.collect_connection_data_once(server_id)
        
        try:
            while True:
                schedule.run_pending()
                time.sleep(60)  # Check every minute
        except KeyboardInterrupt:
            self.stdout.write("\n🛑 Stopping continuous connection data collection...")
            self.stdout.write(
                self.style.SUCCESS("✅ Connection data collection stopped")
            )

if __name__ == "__main__":
    command = Command()
    command.handle() 