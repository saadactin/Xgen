#!/usr/bin/env python3
"""
Test script to directly test the SQL statements function for IST timestamps
"""

import os
import sys
import django
from datetime import datetime, timedelta

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from database_monitoring.models import DatabaseServer, SQLStatementStats
from django.utils import timezone
from collections import defaultdict
import pytz

def test_sql_ist_direct():
    """Test the SQL statements function directly for IST timestamps"""
    print("🔍 Testing SQL statements function directly for IST timestamps...")
    
    # Get the first server
    server = DatabaseServer.objects.first()
    if not server:
        print("❌ No servers found")
        return
    
    print(f"📊 Testing with server: {server.name} (ID: {server.id})")
    
    # Get time range (last 24 hours)
    now = timezone.now()
    start_time = now - timedelta(hours=24)
    
    print(f"📊 Time range: {start_time} to {now}")
    
    # Query SQLStatementStats for this server and time range
    stats = SQLStatementStats.objects.filter(
        server=server, 
        collected_at__gte=start_time
    ).order_by('collected_at', '-avg_elapsed_time_sec')
    
    print(f"📊 Found {stats.count()} SQL statement records")
    
    if stats.count() == 0:
        print("❌ No SQL statement records found in the last 24 hours")
        return
    
    # Test the IST conversion logic
    ist_tz = pytz.timezone('Asia/Kolkata')
    
    # Group by hour with IST conversion
    periods = defaultdict(list)
    for stat in stats:
        # Convert UTC to IST before formatting
        ist_time = stat.collected_at.astimezone(ist_tz)
        period_label = ist_time.strftime('%Y-%m-%d %H:00')
        periods[period_label].append(stat)
    
    print(f"📊 Grouped into {len(periods)} time periods")
    
    # Show the periods
    print(f"\n📊 Time periods (IST):")
    for i, (period, stat_list) in enumerate(sorted(periods.items())[:5]):  # Show first 5 periods
        print(f"  Period {i+1}: {period} ({len(stat_list)} statements)")
        
        # Show the first statement in this period
        if stat_list:
            first_stat = stat_list[0]
            print(f"    First SQL Hash: {first_stat.sql_hash}")
            print(f"    Avg Elapsed Time: {first_stat.avg_elapsed_time_sec:.6f}s")
            print(f"    UTC Time: {first_stat.collected_at}")
            print(f"    IST Time: {first_stat.collected_at.astimezone(ist_tz)}")
    
    # Check if the most recent period is recent
    if periods:
        most_recent_period = max(periods.keys())
        print(f"\n🔍 Most recent period: {most_recent_period}")
        
        try:
            # Parse the period timestamp
            parsed_time = datetime.strptime(most_recent_period, '%Y-%m-%d %H:%M')
            print(f"  ✅ Parsed timestamp: {parsed_time}")
            
            # Check if it's recent
            now_ist = datetime.now(ist_tz)
            time_diff = abs((now_ist - parsed_time).total_seconds() / 3600)  # hours
            if time_diff < 24:
                print(f"  ✅ Timestamp is recent (within {time_diff:.1f} hours)")
            else:
                print(f"  ⚠️  Timestamp seems old ({time_diff:.1f} hours ago)")
                
        except ValueError as e:
            print(f"  ❌ Failed to parse timestamp: {e}")

if __name__ == "__main__":
    test_sql_ist_direct() 