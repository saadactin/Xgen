#!/usr/bin/env python
"""
Test script to verify round-trip time implementation
"""
import os
import sys
import django
import json

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from database_monitoring.models import DatabaseServer, SQLServerMetricHistory
from django.contrib.auth import get_user_model
from django.test import RequestFactory
from database_monitoring.views.monitoring_charts_views import cpu_monitoring_api

def test_round_trip_time():
    """Test the round-trip time implementation"""
    print("🔍 Testing Round-trip Time Implementation")
    print("=" * 50)
    
    # Get the first server
    server = DatabaseServer.objects.first()
    if not server:
        print("❌ No servers found")
        return
    
    print(f"✅ Testing with server: {server.name}")
    
    # Check latest metrics
    latest_metrics = SQLServerMetricHistory.objects.filter(server=server).order_by('-timestamp').first()
    if latest_metrics:
        print(f"📊 Latest metrics timestamp: {latest_metrics.timestamp}")
        print(f"📊 Round-trip time in metrics: {latest_metrics.metrics.get('round_trip_time_ms', 'Not found')} ms")
    else:
        print("❌ No metrics found")
        return
    
    # Test the API
    User = get_user_model()
    user = User.objects.first()
    
    rf = RequestFactory()
    request = rf.get('/')
    request.user = user
    
    response = cpu_monitoring_api(request, server.id)
    data = json.loads(response.content)
    
    print(f"\n🔗 API Response:")
    print(f"  Success: {data.get('success')}")
    print(f"  Data points: {len(data.get('timestamps', []))}")
    
    if data.get('success') and data.get('round_trip_time_ms'):
        round_trip_times = data['round_trip_time_ms']
        print(f"  Round-trip time data points: {len(round_trip_times)}")
        print(f"  Latest round-trip time: {round_trip_times[-1] if round_trip_times else 'N/A'} ms")
        print(f"  Average round-trip time: {sum(round_trip_times) / len(round_trip_times) if round_trip_times else 0:.2f} ms")
        print(f"  Max round-trip time: {max(round_trip_times) if round_trip_times else 0} ms")
        print(f"  Min round-trip time: {min(round_trip_times) if round_trip_times else 0} ms")
        
        print("\n✅ Round-trip time implementation is working correctly!")
    else:
        print("❌ Round-trip time data not found in API response")
        print(f"  Available keys: {list(data.keys())}")

def test_sql_query():
    """Test the SQL query directly"""
    print("\n🔍 Testing SQL Query Directly")
    print("=" * 30)
    
    try:
        from database_monitoring.utils import SQLServerConnector
        
        server = DatabaseServer.objects.first()
        if not server:
            print("❌ No servers found")
            return
        
        connector = SQLServerConnector(server)
        conn = connector._get_connection()
        cursor = conn.cursor()
        
        # Test the round-trip time query multiple times
        query = "SELECT DATEDIFF(MILLISECOND, SYSDATETIME(), (SELECT SYSDATETIME())) AS round_trip_time_ms"
        print(f"🔗 Executing query: {query}")
        
        results = []
        for i in range(5):
            cursor.execute(query)
            result = cursor.fetchone()
            if result:
                results.append(result[0])
                print(f"  Test {i+1}: {result[0]} ms")
        
        if results:
            print(f"\n📊 Summary:")
            print(f"  Average: {sum(results) / len(results):.2f} ms")
            print(f"  Min: {min(results)} ms")
            print(f"  Max: {max(results)} ms")
        else:
            print("❌ No results from query")
        
        cursor.close()
        conn.close()
        
    except Exception as e:
        print(f"❌ Error testing SQL query: {str(e)}")

if __name__ == "__main__":
    test_round_trip_time()
    test_sql_query() 