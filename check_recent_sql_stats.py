#!/usr/bin/env python3
"""
Check the most recent SQL statement data
"""

import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from database_monitoring.models import SQLStatementStats, DatabaseServer
from datetime import datetime, timedelta

def check_recent_sql_stats():
    """Check the most recent SQL statement data"""
    print("🔍 Checking recent SQLStatementStats data...")
    
    # Get the most recent records
    recent_stats = SQLStatementStats.objects.order_by('-collected_at')[:10]
    
    if recent_stats:
        print(f"📊 Most recent SQLStatementStats records:")
        for stat in recent_stats:
            print(f"  SQL Hash: {stat.sql_hash}")
            print(f"  Avg Elapsed Time: {stat.avg_elapsed_time_sec:.6f}s")
            print(f"  Query Text: {stat.query_text[:100]}...")
            print(f"  Server: {stat.server.name}")
            print(f"  Collected At: {stat.collected_at}")
            print(f"  ---")
    else:
        print("❌ No SQLStatementStats records found")
    
    # Check data from the last 24 hours
    yesterday = datetime.now() - timedelta(days=1)
    recent_24h = SQLStatementStats.objects.filter(collected_at__gte=yesterday).count()
    print(f"📊 SQLStatementStats records in last 24 hours: {recent_24h}")
    
    # Check data from the last hour
    last_hour = datetime.now() - timedelta(hours=1)
    recent_1h = SQLStatementStats.objects.filter(collected_at__gte=last_hour).count()
    print(f"📊 SQLStatementStats records in last hour: {recent_1h}")

if __name__ == "__main__":
    check_recent_sql_stats() 