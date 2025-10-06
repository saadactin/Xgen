#!/usr/bin/env python3
"""
Debug data storage issue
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

def debug_data_storage():
    """Debug data storage issue"""
    
    print("🔍 Debugging Data Storage Issue")
    print("=" * 50)
    
    # Get ACTIN_TEST server
    server = DatabaseServer.objects.filter(name='ACTIN_TEST').first()
    if not server:
        print("❌ ACTIN_TEST server not found")
        return
    
    print(f"📊 Server: {server.name}")
    
    # Check all metrics for this server
    all_metrics = SQLServerMetrics.objects.filter(server=server).order_by('-timestamp')
    
    print(f"\n📈 All Metrics for ACTIN_TEST:")
    print("-" * 40)
    print(f"   Total records: {all_metrics.count()}")
    
    if all_metrics.exists():
        ist_tz = pytz.timezone('Asia/Kolkata')
        current_ist = timezone.now().astimezone(ist_tz)
        
        print(f"\n🕐 Current IST time: {current_ist.strftime('%Y-%m-%dT%H:%M:%S+05:30')}")
        print(f"\n📊 Latest 10 records:")
        
        for i, metric in enumerate(all_metrics[:10]):
            ist_time = metric.timestamp.astimezone(ist_tz)
            time_diff = current_ist.replace(tzinfo=None) - ist_time.replace(tzinfo=None)
            
            print(f"   {i+1}. {ist_time.strftime('%Y-%m-%dT%H:%M:%S+05:30')} - {metric.buffer_cache_hit_ratio}% (age: {time_diff})")
    
    # Check if there are any metrics with recent timestamps
    recent_threshold = timezone.now() - timedelta(minutes=30)
    recent_metrics = SQLServerMetrics.objects.filter(
        server=server,
        timestamp__gte=recent_threshold
    ).order_by('-timestamp')
    
    print(f"\n⏰ Data from last 30 minutes: {recent_metrics.count()} records")
    
    if recent_metrics.exists():
        for metric in recent_metrics:
            ist_tz = pytz.timezone('Asia/Kolkata')
            ist_time = metric.timestamp.astimezone(ist_tz)
            print(f"   ✅ Recent record: {ist_time.strftime('%Y-%m-%dT%H:%M:%S+05:30')} - {metric.buffer_cache_hit_ratio}%")
    else:
        print("   ❌ No recent data found")
        
        # Check what's the most recent timestamp in the database
        if all_metrics.exists():
            latest = all_metrics.first()
            ist_tz = pytz.timezone('Asia/Kolkata')
            ist_time = latest.timestamp.astimezone(ist_tz)
            print(f"   📅 Most recent timestamp in DB: {ist_time.strftime('%Y-%m-%dT%H:%M:%S+05:30')}")

if __name__ == "__main__":
    debug_data_storage() 