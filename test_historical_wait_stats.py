#!/usr/bin/env python3
"""
Test script to verify historical wait statistics functionality
"""
import os
import sys
import django

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from database_monitoring.models import DatabaseServer, SQLStatementStats
from database_monitoring.utils import SQLServerConnector
from datetime import datetime, timedelta
import pytz

def test_historical_wait_stats():
    """Test the historical wait statistics functionality"""
    print("Testing Historical Wait Statistics")
    print("=" * 50)
    
    # Get the first available server
    try:
        server = DatabaseServer.objects.first()
        if not server:
            print("❌ No database servers found")
            return
        
        print(f"✅ Using server: {server.name} ({server.hostname})")
        
        # Get the most recent SQL statement stats
        recent_stats = SQLStatementStats.objects.filter(server=server).order_by('-collected_at')[:5]
        
        if not recent_stats.exists():
            print("❌ No SQL statement stats found")
            return
        
        print(f"✅ Found {recent_stats.count()} recent SQL statement stats")
        
        # Test with the most recent SQL hash
        latest_stat = recent_stats.first()
        sql_hash = latest_stat.sql_hash
        
        print(f"✅ Testing with SQL hash: {sql_hash}")
        print(f"   Query: {latest_stat.query_text[:100]}...")
        print(f"   Avg elapsed time: {latest_stat.avg_elapsed_time_sec:.3f}s")
        print(f"   Collected at: {latest_stat.collected_at}")
        
        # Test the wait stats function with current time
        connector = SQLServerConnector(server)
        current_wait_stats = connector.get_sql_hash_wait_stats(sql_hash)
        
        if current_wait_stats:
            print(f"✅ Current wait stats: {len(current_wait_stats)} wait types found")
            for i, stat in enumerate(current_wait_stats[:3], 1):
                print(f"   {i}. {stat['wait_type']}: {stat['wait_time_ms']:.1f}ms ({stat['percentage']:.1f}%)")
        else:
            print("❌ No current wait statistics returned")
        
        # Test with a specific historical time period
        period_datetime = latest_stat.collected_at.replace(minute=0, second=0, microsecond=0)
        print(f"\n🔍 Testing with historical period: {period_datetime}")
        
        historical_wait_stats = connector.get_sql_hash_wait_stats(sql_hash, period_datetime)
        
        if historical_wait_stats:
            print(f"✅ Historical wait stats: {len(historical_wait_stats)} wait types found")
            print(f"   Period: {historical_wait_stats[0].get('period', 'Not specified')}")
            
            for i, stat in enumerate(historical_wait_stats[:3], 1):
                print(f"   {i}. {stat['wait_type']}: {stat['wait_time_ms']:.1f}ms ({stat['percentage']:.1f}%)")
            
            # Compare current vs historical
            if current_wait_stats and historical_wait_stats:
                print(f"\n📊 Comparison:")
                print(f"   Current total wait time: {sum(s['wait_time_ms'] for s in current_wait_stats):.1f}ms")
                print(f"   Historical total wait time: {sum(s['wait_time_ms'] for s in historical_wait_stats):.1f}ms")
                
                # Check if the data is different (as it should be for historical analysis)
                current_total = sum(s['wait_time_ms'] for s in current_wait_stats)
                historical_total = sum(s['wait_time_ms'] for s in historical_wait_stats)
                
                if abs(current_total - historical_total) > 1.0:  # Allow for small differences
                    print("   ✅ Historical data differs from current data (expected)")
                else:
                    print("   ⚠️ Historical data is similar to current data (may need investigation)")
        else:
            print("❌ No historical wait stats found")
        
        # Test API endpoint
        print(f"\n🌐 Testing API endpoint...")
        from django.test import Client
        from django.urls import reverse
        
        client = Client()
        
        # Test with period - use the correct URL pattern
        url = reverse('database_monitoring:sql_hash_wait_stats_api_with_period', kwargs={
            'server_id': server.id,
            'sql_hash': latest_stat.sql_hash,
            'period': period_datetime.strftime('%Y-%m-%d %H:00')
        })
        
        print(f"   API URL: {url}")
        
        response = client.get(url)
        
        if response.status_code == 200:
            data = response.json()
            print(f"   ✅ API response successful")
            print(f"   Data available: {data.get('data_available', False)}")
            print(f"   Data source: {data.get('data_source', 'Unknown')}")
            print(f"   Period datetime: {data.get('period_datetime', 'Not specified')}")
            print(f"   Wait stats count: {len(data.get('wait_stats', {}))}")
            
            if data.get('wait_stats'):
                print("   Sample wait stats:")
                for key, stat in list(data['wait_stats'].items())[:3]:
                    print(f"     - {stat['label']}: {stat['value']:.1f}ms")
        else:
            print(f"   ❌ API response failed: {response.status_code}")
            print(f"   Response: {response.content.decode()[:200]}...")
            
    except Exception as e:
        print(f"❌ Error during testing: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_historical_wait_stats()
    print("\n" + "=" * 50)
    print("Test completed!") 