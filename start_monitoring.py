#!/usr/bin/env python
"""
Simple script to start ActMon continuous monitoring
"""
import os
import sys

# Add the project directory to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
import django
django.setup()

from database_monitoring.continuous_monitor import ContinuousMonitor

def main():
    print("🚀 Starting ActMon Continuous Monitoring...")
    print("📊 This will monitor servers and collect SQL stats every 10 minutes")
    print("🛑 Press Ctrl+C to stop")
    print()
    
    try:
        # Create and start the monitor
        monitor = ContinuousMonitor(interval_minutes=10)
        monitor.start()
    except KeyboardInterrupt:
        print("\n🛑 Monitoring stopped by user")
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    main() 