#!/usr/bin/env python3
"""
Debug script to understand why historical API isn't returning buffer cache data
"""

import os
import sys
import django
from datetime import datetime, timedelta
from django.utils import timezone

# Add the project directory to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from database_monitoring.models import SQLServerMetrics, DatabaseServer

def debug_historical_api():
    """Debug the historical API data retrieval"""
    
    print("🔍 Debugging Historical API Data Retrieval")
    print("=" * 60)
    
    # Check servers
    servers = DatabaseServer.objects.filter(is_active=True)
    print(f"📊 Active servers: {servers.count()}")
    for server in servers:
        print(f"   - {server.name} (status: {server.status})")
    
    # Check time ranges
    time_ranges = [
        ('1h', 1),
        ('6h', 6), 
        ('24h', 24),
        ('7d', 168)
    ]
    
    for range_name, hours in time_ranges:
        print(f"\n📊 Debugging range: {range_name} ({hours} hours)")
        
        # Calculate time threshold
        time_threshold = timezone.now() - timedelta(hours=hours)
        print(f"   - Time threshold: {time_threshold}")
        
        # Check raw metrics count
        total_metrics = SQLServerMetrics.objects.filter(
            timestamp__gte=time_threshold
        ).count()
        print(f"   - Total metrics in range: {total_metrics}")
        
        # Check metrics with buffer cache
        buffer_cache_metrics = SQLServerMetrics.objects.filter(
            timestamp__gte=time_threshold,
            buffer_cache_hit_ratio__isnull=False
        ).count()
        print(f"   - Metrics with buffer cache: {buffer_cache_metrics}")
        
        # Check metrics by server
        for server in servers:
            server_metrics = SQLServerMetrics.objects.filter(
                server=server,
                timestamp__gte=time_threshold,
                buffer_cache_hit_ratio__isnull=False
            ).count()
            print(f"   - {server.name}: {server_metrics} metrics with buffer cache")
        
        # Show sample data
        if buffer_cache_metrics > 0:
            sample = SQLServerMetrics.objects.filter(
                timestamp__gte=time_threshold,
                buffer_cache_hit_ratio__isnull=False
            ).order_by('-timestamp')[:3]
            
            print(f"   - Sample data:")
            for metric in sample:
                print(f"     {metric.timestamp}: {metric.buffer_cache_hit_ratio:.1f}% (Server: {metric.server.name})")
    
    # Check if there are any metrics at all
    print(f"\n📈 Overall Database Status:")
    print("-" * 50)
    
    total_all_metrics = SQLServerMetrics.objects.count()
    total_with_buffer_cache = SQLServerMetrics.objects.filter(
        buffer_cache_hit_ratio__isnull=False
    ).count()
    
    print(f"   - Total metrics in database: {total_all_metrics}")
    print(f"   - Metrics with buffer cache: {total_with_buffer_cache}")
    
    # Check recent data
    recent_1h = timezone.now() - timedelta(hours=1)
    recent_metrics = SQLServerMetrics.objects.filter(
        timestamp__gte=recent_1h
    ).count()
    
    print(f"   - Metrics in last 1 hour: {recent_metrics}")
    
    # Check timezone info
    print(f"\n🕐 Timezone Information:")
    print("-" * 50)
    print(f"   - Current timezone.now(): {timezone.now()}")
    print(f"   - Current datetime.now(): {datetime.now()}")
    
    # Check a few recent metrics for timezone info
    recent_sample = SQLServerMetrics.objects.order_by('-timestamp')[:3]
    print(f"   - Recent metric timestamps:")
    for metric in recent_sample:
        print(f"     {metric.timestamp} (tzinfo: {metric.timestamp.tzinfo})")
    
    return True

if __name__ == "__main__":
    print("🚀 Starting Historical API Debug")
    print("=" * 60)
    
    success = debug_historical_api()
    
    print("\n" + "=" * 60)
    if success:
        print("✅ Debug completed.")
        print("\n📝 Analysis:")
        print("- Check if metrics are being collected")
        print("- Verify timezone handling")
        print("- Ensure servers are active")
    else:
        print("❌ Debug failed.") 