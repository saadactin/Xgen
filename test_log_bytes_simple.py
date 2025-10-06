#!/usr/bin/env python3
"""
Simple test to check Log Bytes Flushed values from the database
"""

import os
import sys
import django
from datetime import datetime, timedelta

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from database_monitoring.models import DatabaseServer, SQLServerMetrics

def check_log_bytes_flushed_values():
    """Check recent Log Bytes Flushed values from the database"""
    
    servers = DatabaseServer.objects.filter(status='online')
    
    for server in servers:
        print(f"\n🔍 Checking Log Bytes Flushed for: {server.name}")
        print("=" * 60)
        
        # Get the last 10 records
        recent_metrics = SQLServerMetrics.objects.filter(
            server=server
        ).order_by('-timestamp')[:10]
        
        if recent_metrics:
            print("📊 Recent Log Bytes Flushed values:")
            for metric in recent_metrics:
                timestamp = metric.timestamp.strftime('%Y-%m-%d %H:%M:%S')
                log_bytes = metric.log_bytes_flushed_per_sec
                print(f"   - {timestamp}: {log_bytes} bytes/sec")
            
            # Check for patterns
            values = [m.log_bytes_flushed_per_sec for m in recent_metrics]
            unique_values = set(values)
            print(f"\n📈 Value analysis:")
            print(f"   - Unique values: {sorted(unique_values)}")
            print(f"   - Most common value: {max(set(values), key=values.count)}")
            print(f"   - Range: {min(values)} to {max(values)}")
            
            # Check if we're getting 0 or 4096 consistently
            if len(unique_values) <= 2 and all(v in [0, 4096] for v in unique_values):
                print(f"\n⚠️  Pattern detected: Only getting 0 or 4096 values")
                print(f"   This suggests minimal log activity or query issues")
        else:
            print("❌ No recent metrics found")

if __name__ == "__main__":
    check_log_bytes_flushed_values() 