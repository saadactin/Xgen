#!/usr/bin/env python3
"""
Test script to verify wait statistics implementation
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

def test_wait_stats():
    """Test the wait statistics functionality"""
    print("Testing Wait Statistics Implementation")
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
        
        # Test the wait stats function
        connector = SQLServerConnector(server)
        wait_stats = connector.get_sql_hash_wait_stats(sql_hash)
        
        if wait_stats:
            print(f"✅ Successfully retrieved {len(wait_stats)} wait statistics:")
            for i, stat in enumerate(wait_stats[:5], 1):  # Show first 5
                print(f"   {i}. {stat['wait_type']}: {stat['wait_time_ms']:.1f}ms ({stat['percentage']:.1f}%)")
            
            if len(wait_stats) > 5:
                print(f"   ... and {len(wait_stats) - 5} more wait types")
        else:
            print("❌ No wait statistics returned")
        
        # Test with a specific time period
        period_datetime = latest_stat.collected_at.replace(minute=0, second=0, microsecond=0)
        print(f"\n🔍 Testing with specific period: {period_datetime}")
        
        period_wait_stats = connector.get_sql_hash_wait_stats(sql_hash, period_datetime)
        
        if period_wait_stats:
            print(f"✅ Period-specific wait stats: {len(period_wait_stats)} wait types found")
        else:
            print("❌ No period-specific wait stats found")
            
    except Exception as e:
        print(f"❌ Error during testing: {e}")
        import traceback
        traceback.print_exc()

def test_api_endpoint():
    """Test the API endpoint directly"""
    print("\n" + "=" * 50)
    print("Testing API Endpoint")
    print("=" * 50)
    
    try:
        from django.test import Client
        from django.urls import reverse
        
        client = Client()
        
        # Get the first server and SQL hash
        server = DatabaseServer.objects.first()
        if not server:
            print("❌ No servers available for API test")
            return
            
        recent_stat = SQLStatementStats.objects.filter(server=server).first()
        if not recent_stat:
            print("❌ No SQL stats available for API test")
            return
        
        # Test the API endpoint
        url = reverse('database_monitoring:sql_hash_wait_stats_api', kwargs={
            'server_id': server.id,
            'sql_hash': recent_stat.sql_hash
        })
        
        print(f"✅ Testing API endpoint: {url}")
        
        response = client.get(url)
        
        if response.status_code == 200:
            data = response.json()
            print(f"✅ API response successful")
            print(f"   Data available: {data.get('data_available', False)}")
            print(f"   Data source: {data.get('data_source', 'Unknown')}")
            print(f"   Wait stats count: {len(data.get('wait_stats', {}))}")
            print(f"   Total executions: {data.get('total_executions', 0)}")
            
            if data.get('wait_stats'):
                print("   Sample wait stats:")
                for key, stat in list(data['wait_stats'].items())[:3]:
                    print(f"     - {stat['label']}: {stat['value']:.1f}ms")
        else:
            print(f"❌ API response failed: {response.status_code}")
            print(f"   Response: {response.content.decode()[:200]}...")
            
    except Exception as e:
        print(f"❌ Error during API test: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_wait_stats()
    test_api_endpoint()
    print("\n" + "=" * 50)
    print("Test completed!") 