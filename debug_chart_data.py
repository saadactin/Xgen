#!/usr/bin/env python3
"""
Debug chart data to identify why graphs show single points
"""

import os
import sys
import django
from datetime import datetime, timedelta

# Add the project directory to the Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from database_monitoring.models import DatabaseServer, SQLServerMetrics
from django.utils import timezone

def debug_chart_data():
    """Debug the chart data to see what's causing single point display"""
    
    print("🔍 Debugging Chart Data")
    print("=" * 60)
    
    # Get the first server
    server = DatabaseServer.objects.first()
    if not server:
        print("❌ No servers found")
        return
    
    print(f"📊 Analyzing data for server: {server.name}")
    print()
    
    # Get last 24 hours of data
    recent_data = SQLServerMetrics.objects.filter(
        server=server,
        timestamp__gte=timezone.now() - timedelta(hours=24)
    ).order_by('timestamp')
    
    print(f"📈 Total records in last 24 hours: {recent_data.count()}")
    
    if recent_data.count() == 0:
        print("❌ No recent data found")
        return
    
    # Show sample data points
    print("\n📋 Sample Data Points:")
    for i, metric in enumerate(recent_data[:10]):
        print(f"  {i+1}. {metric.timestamp} - CPU: {metric.cpu_usage_percent}%, Memory: {metric.memory_usage_mb}MB")
    
    # Check time intervals
    print("\n⏰ Time Interval Analysis:")
    timestamps = list(recent_data.values_list('timestamp', flat=True))
    
    if len(timestamps) > 1:
        intervals = []
        for i in range(1, len(timestamps)):
            interval = timestamps[i] - timestamps[i-1]
            intervals.append(interval.total_seconds())
        
        avg_interval = sum(intervals) / len(intervals)
        min_interval = min(intervals)
        max_interval = max(intervals)
        
        print(f"  Average interval: {avg_interval:.1f} seconds")
        print(f"  Min interval: {min_interval:.1f} seconds")
        print(f"  Max interval: {max_interval:.1f} seconds")
        
        if avg_interval < 60:
            print("  ⚠️ Very frequent data collection - may cause chart issues")
        elif avg_interval > 3600:
            print("  ⚠️ Infrequent data collection - may cause sparse charts")
        else:
            print("  ✅ Reasonable data collection frequency")
    
    # Check for duplicate timestamps
    print("\n🔍 Duplicate Timestamp Check:")
    unique_timestamps = set(timestamps)
    print(f"  Total timestamps: {len(timestamps)}")
    print(f"  Unique timestamps: {len(unique_timestamps)}")
    print(f"  Duplicates: {len(timestamps) - len(unique_timestamps)}")
    
    # Check data range
    print("\n📊 Data Range Analysis:")
    cpu_values = list(recent_data.values_list('cpu_usage_percent', flat=True))
    memory_values = list(recent_data.values_list('memory_usage_mb', flat=True))
    
    if cpu_values:
        print(f"  CPU Usage - Min: {min(cpu_values):.1f}%, Max: {max(cpu_values):.1f}%, Avg: {sum(cpu_values)/len(cpu_values):.1f}%")
    
    if memory_values:
        print(f"  Memory Usage - Min: {min(memory_values):.1f}MB, Max: {max(memory_values):.1f}MB, Avg: {sum(memory_values)/len(memory_values):.1f}MB")
    
    # Check for data clustering
    print("\n🎯 Data Clustering Analysis:")
    if len(timestamps) > 1:
        # Check if data is clustered in time
        time_range = timestamps[-1] - timestamps[0]
        data_density = len(timestamps) / (time_range.total_seconds() / 3600)  # records per hour
        
        print(f"  Time range: {time_range}")
        print(f"  Data density: {data_density:.1f} records per hour")
        
        if data_density > 60:
            print("  ⚠️ Very high data density - may cause chart rendering issues")
        elif data_density < 1:
            print("  ⚠️ Very low data density - may cause sparse charts")
        else:
            print("  ✅ Reasonable data density")
    
    print("\n" + "=" * 60)

if __name__ == "__main__":
    debug_chart_data() 