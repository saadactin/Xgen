#!/usr/bin/env python3
"""
Monitor script to check if program stats collection is working
"""

import os
import sys
import django
import time

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from django.utils import timezone
from datetime import timedelta
from database_monitoring.models import SQLProgramStats

def monitor_program_stats():
    print("📊 Monitoring SQL Program Stats Collection")
    print("=" * 50)
    print("This script will check for new program stats data every 30 seconds")
    print("Press Ctrl+C to stop")
    print()
    
    last_count = SQLProgramStats.objects.count()
    print(f"📋 Initial record count: {last_count}")
    
    try:
        while True:
            time.sleep(30)  # Check every 30 seconds
            
            current_count = SQLProgramStats.objects.count()
            new_records = current_count - last_count
            
            if new_records > 0:
                print(f"✅ [{timezone.now().strftime('%H:%M:%S')}] New records detected: +{new_records}")
                print(f"   Total records: {current_count}")
                
                # Show the newest records
                recent_records = SQLProgramStats.objects.order_by('-collected_at')[:3]
                for record in recent_records:
                    print(f"   - {record.program_name}: {record.cpu_time_sec:.2f}s at {record.collected_at.strftime('%H:%M')}")
                print()
            else:
                print(f"⏳ [{timezone.now().strftime('%H:%M:%S')}] No new records yet...")
            
            last_count = current_count
            
    except KeyboardInterrupt:
        print("\n🛑 Monitoring stopped")
        print(f"📊 Final record count: {SQLProgramStats.objects.count()}")

if __name__ == "__main__":
    monitor_program_stats() 