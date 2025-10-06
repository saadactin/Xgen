#!/usr/bin/env python3
"""
Check recent data for ACTIN_TEST server
"""

import os
import sys
import django
from datetime import datetime, timedelta

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from database_monitoring.models import SQLServerMetrics, DatabaseServer
from django.utils import timezone
import pytz

def check_recent_data():
    """Check recent data for ACTIN_TEST server"""
    
    print("🔍 Checking Recent Data for ACTIN_TEST")
    print("=" * 50)
    
    # Get ACTIN_TEST server
    server = DatabaseServer.objects.filter(name='ACTIN_TEST').first()
    if not server:
        print("❌ ACTIN_TEST server not found")
        return
    
    print(f"📊 Server: {server.name}")
    
    # Get recent metrics
    time_threshold = timezone.now() - timedelta(hours=24)
    recent_metrics = SQLServerMetrics.objects.filter(
        server=server,
        timestamp__gte=time_threshold
    ).order_by('-timestamp')
    
    print(f"\n📈 Recent Metrics (Last 24 hours):")
    print("-" * 40)
    print(f"   Total records: {recent_metrics.count()}")
    
    if recent_metrics.exists():
        ist_tz = pytz.timezone('Asia/Kolkata')
        current_ist = timezone.now().astimezone(ist_tz)
        
        print(f"\n🕐 Current IST time: {current_ist.strftime('%Y-%m-%dT%H:%M:%S+05:30')}")
        print(f"\n📊 Latest 5 records:")
        
        for i, metric in enumerate(recent_metrics[:5]):
            ist_time = metric.timestamp.astimezone(ist_tz)
            time_diff = current_ist.replace(tzinfo=None) - ist_time.replace(tzinfo=None)
            
            print(f"   {i+1}. {ist_time.strftime('%Y-%m-%dT%H:%M:%S+05:30')} - {metric.buffer_cache_hit_ratio}% (age: {time_diff})")
    else:
        print("   ❌ No recent data found")
    
    # Check if there's data from the last hour
    hour_threshold = timezone.now() - timedelta(hours=1)
    recent_hour_metrics = SQLServerMetrics.objects.filter(
        server=server,
        timestamp__gte=hour_threshold
    ).order_by('-timestamp')
    
    print(f"\n⏰ Data from last hour: {recent_hour_metrics.count()} records")
    
    if recent_hour_metrics.exists():
        latest = recent_hour_metrics.first()
        ist_tz = pytz.timezone('Asia/Kolkata')
        ist_time = latest.timestamp.astimezone(ist_tz)
        print(f"   ✅ Latest record: {ist_time.strftime('%Y-%m-%dT%H:%M:%S+05:30')} - {latest.buffer_cache_hit_ratio}%")
    else:
        print("   ❌ No data from last hour")

if __name__ == "__main__":
    check_recent_data() 