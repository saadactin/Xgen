#!/usr/bin/env python3
"""
Check the very latest SQL statement data to confirm timestamp fix
"""

import os
import sys
import django
from datetime import datetime, timedelta

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from database_monitoring.models import SQLStatementStats, DatabaseServer

def check_latest_sql_stats():
    """Check the very latest SQL statement data"""
    print("🔍 Checking very latest SQLStatementStats data...")
    
    # Get the most recent record
    latest_stat = SQLStatementStats.objects.order_by('-collected_at').first()
    
    if latest_stat:
        print(f"📊 Most recent SQLStatementStats record:")
        print(f"  SQL Hash: {latest_stat.sql_hash}")
        print(f"  Avg Elapsed Time: {latest_stat.avg_elapsed_time_sec:.6f}s")
        print(f"  Query Text: {latest_stat.query_text[:100]}...")
        print(f"  Server: {latest_stat.server.name}")
        print(f"  Collected At: {latest_stat.collected_at}")
        
        # Check if it's from the last 10 minutes
        now = datetime.now(latest_stat.collected_at.tzinfo)
        time_diff = now - latest_stat.collected_at
        
        if time_diff.total_seconds() < 600:  # Less than 10 minutes
            print(f"✅ Recent data found! Collected {time_diff.total_seconds():.0f} seconds ago")
        else:
            print(f"⚠️  Data is {time_diff.total_seconds()/60:.1f} minutes old")
    else:
        print("❌ No SQLStatementStats records found")
    
    # Check records from the last 10 minutes
    ten_minutes_ago = datetime.now() - timedelta(minutes=10)
    recent_stats = SQLStatementStats.objects.filter(
        collected_at__gte=ten_minutes_ago
    ).order_by('-collected_at')[:5]
    
    print(f"\n📊 Recent SQLStatementStats records (last 10 minutes): {recent_stats.count()}")
    for stat in recent_stats:
        print(f"  {stat.collected_at} - {stat.sql_hash}")

if __name__ == "__main__":
    check_latest_sql_stats() 