#!/usr/bin/env python3
"""
Test script to verify that the SQL statements API returns IST timestamps
"""

import os
import sys
import django
import requests
from datetime import datetime

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from database_monitoring.models import DatabaseServer

def test_sql_api_ist():
    """Test the SQL statements API to verify IST timestamps"""
    print("🔍 Testing SQL statements API for IST timestamps...")
    
    # Get the first server
    server = DatabaseServer.objects.first()
    if not server:
        print("❌ No servers found")
        return
    
    print(f"📊 Testing with server: {server.name} (ID: {server.id})")
    
    # Test the API endpoint
    url = f"http://127.0.0.1:8000/database/top-sql-statements-data/{server.id}/?hours=24"
    
    try:
        response = requests.get(url)
        if response.status_code == 200:
            data = response.json()
            print("✅ API call successful")
            print(f"📊 Total statements: {data.get('total_statements', 0)}")
            print(f"📊 Periods count: {data.get('periods_count', 0)}")
            
            # Check the time range
            time_range = data.get('time_range', {})
            print(f"📊 Time range type: {time_range.get('type', 'unknown')}")
            print(f"📊 Start time: {time_range.get('start', 'N/A')}")
            print(f"📊 End time: {time_range.get('end', 'N/A')}")
            
            # Check the periods
            sql_statements = data.get('sql_statements', [])
            if sql_statements:
                print(f"\n📊 Sample periods:")
                for i, period in enumerate(sql_statements[:3]):  # Show first 3 periods
                    print(f"  Period {i+1}: {period.get('period', 'N/A')}")
                    statements = period.get('sql_statements', [])
                    print(f"    Statements count: {len(statements)}")
                    if statements:
                        first_stmt = statements[0]
                        print(f"    First SQL Hash: {first_stmt.get('sql_hash', 'N/A')}")
                        print(f"    Avg Elapsed Time: {first_stmt.get('avg_elapsed_time', 'N/A')}ms")
            
            # Check if timestamps are in IST format
            print(f"\n🔍 Checking timestamp format...")
            if sql_statements:
                first_period = sql_statements[0].get('period', '')
                print(f"  First period: {first_period}")
                
                # Check if it looks like IST format (should be YYYY-MM-DD HH:00)
                if first_period and len(first_period) >= 16:
                    try:
                        # Parse the timestamp
                        parsed_time = datetime.strptime(first_period, '%Y-%m-%d %H:%M')
                        print(f"  ✅ Timestamp parsed successfully: {parsed_time}")
                        print(f"  📅 Date: {parsed_time.strftime('%Y-%m-%d')}")
                        print(f"  🕐 Hour: {parsed_time.strftime('%H:%M')}")
                        
                        # Check if it's a recent time (should be around current IST time)
                        now = datetime.now()
                        time_diff = abs((now - parsed_time).total_seconds() / 3600)  # hours
                        if time_diff < 24:
                            print(f"  ✅ Timestamp is recent (within {time_diff:.1f} hours)")
                        else:
                            print(f"  ⚠️  Timestamp seems old ({time_diff:.1f} hours ago)")
                            
                    except ValueError as e:
                        print(f"  ❌ Failed to parse timestamp: {e}")
                else:
                    print(f"  ❌ Timestamp format doesn't look correct: {first_period}")
            else:
                print("  ⚠️  No SQL statements data available")
                
        else:
            print(f"❌ API call failed with status code: {response.status_code}")
            print(f"Response: {response.text}")
            
    except Exception as e:
        print(f"❌ Error testing API: {e}")

if __name__ == "__main__":
    test_sql_api_ist() 