#!/usr/bin/env python
"""
Disk Monitoring Runner Script
This script runs the disk monitoring command automatically.
"""

import os
import sys
import django
import time
import schedule
from datetime import datetime

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from django.core.management import call_command
from django.core.management.base import CommandError

def run_disk_monitoring():
    """Run the disk monitoring command"""
    try:
        print(f"[{datetime.now()}] Running disk usage monitoring...")
        call_command('monitor_disk_usage', 
                    threshold=85.0, 
                    critical_threshold=95.0)
        print(f"[{datetime.now()}] Disk monitoring completed successfully")
    except CommandError as e:
        print(f"[{datetime.now()}] Error running disk monitoring: {e}")
    except Exception as e:
        print(f"[{datetime.now()}] Unexpected error: {e}")

def main():
    """Main function to run disk monitoring"""
    print("🚀 Starting Disk Usage Monitoring Service")
    print("=" * 50)
    print(f"Start time: {datetime.now()}")
    print("Monitoring disk usage every 5 minutes...")
    print("Press Ctrl+C to stop")
    print("=" * 50)
    
    # Run immediately
    run_disk_monitoring()
    
    # Schedule to run every 5 minutes
    schedule.every(5).minutes.do(run_disk_monitoring)
    
    try:
        while True:
            schedule.run_pending()
            time.sleep(60)  # Check every minute
    except KeyboardInterrupt:
        print("\n🛑 Disk monitoring service stopped by user")
    except Exception as e:
        print(f"\n❌ Error in monitoring service: {e}")

if __name__ == "__main__":
    main() 