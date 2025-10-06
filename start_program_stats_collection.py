#!/usr/bin/env python3
"""
Script to start continuous collection of SQL program stats every 10 minutes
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

from django.core.management import call_command
from database_monitoring.models import DatabaseServer

def collect_program_stats():
    """Collect program stats for all active servers"""
    print(f"\n🔄 [{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] Starting SQL program stats collection...")
    
    try:
        # Use the management command to collect program stats
        call_command('collect_sql_program_stats', '--once')
        print(f"✅ [{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] Program stats collection completed")
    except Exception as e:
        print(f"❌ [{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] Error collecting program stats: {e}")

def main():
    print("🚀 Starting continuous SQL program stats collection (every 10 minutes)")
    print("Press Ctrl+C to stop")
    
    # Schedule the job to run every 10 minutes
    schedule.every(10).minutes.do(collect_program_stats)
    
    # Run once immediately
    collect_program_stats()
    
    try:
        while True:
            schedule.run_pending()
            time.sleep(60)  # Check every minute
    except KeyboardInterrupt:
        print("\n🛑 Stopping continuous collection...")
        print("✅ Collection stopped")

if __name__ == "__main__":
    main() 