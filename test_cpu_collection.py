#!/usr/bin/env python3
"""
Test CPU metrics collection
"""

import os
import sys
import django
import pytz

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from django.core.management import call_command
from database_monitoring.models import SQLServerMetricHistory, DatabaseServer

def test_cpu_collection():
    """Test CPU metrics collection"""
    print("🧪 Testing CPU Metrics Collection")
    print("=" * 50)
    
    # Get current metrics count
    initial_count = SQLServerMetricHistory.objects.count()
    print(f"📊 Initial metrics count: {initial_count}")
    
    # Run collection
    print(f"\n🔄 Running CPU metrics collection...")
    try:
        call_command('collect_sqlserver_metrics')
        print("✅ CPU metrics collection completed successfully")
        
        # Check new metrics count
        final_count = SQLServerMetricHistory.objects.count()
        print(f"\n📊 Final metrics count: {final_count} (+{final_count - initial_count})")
        
        # Show latest CPU data
        show_latest_cpu_data()
        
    except Exception as e:
        print(f"❌ CPU metrics collection failed: {e}")

def show_latest_cpu_data():
    """Show the latest CPU metrics data"""
    print(f"\n📈 Latest CPU Metrics Data:")
    print("-" * 50)
    
    servers = DatabaseServer.objects.filter(status='online')
    
    for server in servers:
        latest_metrics = SQLServerMetricHistory.objects.filter(server=server).order_by('-timestamp').first()
        
        if latest_metrics and latest_metrics.metrics:
            ist_tz = pytz.timezone('Asia/Kolkata')
            timestamp = latest_metrics.timestamp.astimezone(ist_tz).strftime('%Y-%m-%d %H:%M:%S IST')
            
            metrics = latest_metrics.metrics
            
            print(f"🖥️  {server.name}:")
            print(f"    ⏰ Timestamp: {timestamp}")
            print(f"    🔧 Core Count: {metrics.get('core_count', 'N/A')}")
            print(f"    💻 Instance CPU: {metrics.get('instance_cpu_utilization', 0):.1f}%")
            print(f"    🖥️  OS CPU: {metrics.get('os_cpu_utilization', 0):.1f}%")
            print(f"    ⏳ Signal Waits: {metrics.get('signal_waits', 0):.1f}%")
            print(f"    🔄 Round-trip: {metrics.get('round_trip_time_ms', 0):.1f}ms")
            print()
        else:
            print(f"🖥️  {server.name}: No CPU metrics available")
            print()

if __name__ == "__main__":
    test_cpu_collection() 