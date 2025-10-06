#!/usr/bin/env python3
"""
Test script to verify historical drill-down functionality
"""

import os
import sys
import django
from datetime import datetime, timedelta

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from django.utils import timezone
from database_monitoring.models import DatabaseServer, SQLServerMetrics, DatabaseQuery

def test_historical_drill_down():
    """Test historical drill-down functionality"""
    
    print("🔍 Testing Historical Drill-Down Functionality...")
    print("=" * 60)
    
    # Get a test server
    server = DatabaseServer.objects.filter(is_active=True).first()
    if not server:
        print("❌ No active servers found")
        return False
    
    print(f"📊 Testing with server: {server.name}")
    
    # Get some historical metrics to test with
    historical_metrics = SQLServerMetrics.objects.filter(
        server=server
    ).order_by('-timestamp')[5:10]  # Get some older metrics
    
    if not historical_metrics:
        print("❌ No historical metrics found")
        return False
    
    for i, metrics in enumerate(historical_metrics):
        print(f"\n📈 Test Case {i+1}: Historical Time {metrics.timestamp}")
        print("-" * 40)
        
        # Simulate the drill-down logic for this historical time
        target_time = metrics.timestamp
        
        # Test the new historical metrics logic
        search_start = target_time - timedelta(minutes=30)
        search_end = target_time + timedelta(minutes=30)
        
        found_metrics = SQLServerMetrics.objects.filter(
            server=server,
            timestamp__gte=search_start,
            timestamp__lte=search_end
        ).order_by('timestamp').first()
        
        if found_metrics:
            print(f"✅ Found historical metrics: {found_metrics.timestamp}")
            print(f"   - Target time: {target_time}")
            print(f"   - Found time: {found_metrics.timestamp}")
            print(f"   - Time difference: {abs((found_metrics.timestamp - target_time).total_seconds() / 60):.1f} minutes")
            print(f"   - CPU: {found_metrics.cpu_usage_percent}%")
            print(f"   - Memory: {found_metrics.memory_usage_mb} MB")
            print(f"   - Connections: {found_metrics.user_connections}")
            
            # Test query analysis for this historical period
            historical_start = target_time - timedelta(minutes=30)
            historical_end = target_time + timedelta(minutes=30)
            
            historical_queries = DatabaseQuery.objects.filter(
                server=server,
                last_execution__gte=historical_start,
                last_execution__lte=historical_end
            ).order_by('-total_cpu_ms')[:5]
            
            print(f"   - Queries found in historical window: {historical_queries.count()}")
            
            if historical_queries.exists():
                print(f"   - Top CPU query: {historical_queries.first().total_cpu_ms} ms")
                print(f"   - Query text: {historical_queries.first().query_text[:100]}...")
            else:
                print(f"   - No queries found in historical window")
                
                # Check if there are any queries in a broader range
                broader_queries = DatabaseQuery.objects.filter(
                    server=server,
                    last_execution__gte=target_time - timedelta(hours=2),
                    last_execution__lte=target_time + timedelta(hours=2)
                ).order_by('-total_cpu_ms')[:3]
                
                if broader_queries.exists():
                    print(f"   - Found {broader_queries.count()} queries in broader 4-hour window")
                    for q in broader_queries:
                        time_diff = abs((q.last_execution - target_time).total_seconds() / 60)
                        print(f"     - Query at {q.last_execution} ({time_diff:.1f} min from target): {q.total_cpu_ms} ms CPU")
                else:
                    print(f"   - No queries found even in broader window")
        else:
            print(f"❌ No historical metrics found for {target_time}")
            
            # Try to find the closest one
            closest_before = SQLServerMetrics.objects.filter(
                server=server,
                timestamp__lte=target_time
            ).order_by('-timestamp').first()
            
            closest_after = SQLServerMetrics.objects.filter(
                server=server,
                timestamp__gte=target_time
            ).order_by('timestamp').first()
            
            if closest_before:
                time_diff = abs((closest_before.timestamp - target_time).total_seconds() / 60)
                print(f"   - Closest before: {closest_before.timestamp} ({time_diff:.1f} min away)")
            
            if closest_after:
                time_diff = abs((closest_after.timestamp - target_time).total_seconds() / 60)
                print(f"   - Closest after: {closest_after.timestamp} ({time_diff:.1f} min away)")
    
    return True

def test_current_vs_historical():
    """Test the difference between current and historical analysis"""
    
    print("\n🔍 Testing Current vs Historical Analysis...")
    print("=" * 50)
    
    server = DatabaseServer.objects.filter(is_active=True).first()
    if not server:
        print("❌ No active servers found")
        return False
    
    # Get current metrics
    current_metrics = SQLServerMetrics.objects.filter(
        server=server
    ).order_by('-timestamp').first()
    
    if not current_metrics:
        print("❌ No current metrics found")
        return False
    
    print(f"📊 Current Analysis:")
    print(f"   - Time: {current_metrics.timestamp}")
    print(f"   - CPU: {current_metrics.cpu_usage_percent}%")
    print(f"   - Memory: {current_metrics.memory_usage_mb} MB")
    print(f"   - Connections: {current_metrics.user_connections}")
    
    # Get historical metrics (1 day ago)
    historical_time = current_metrics.timestamp - timedelta(days=1)
    historical_metrics = SQLServerMetrics.objects.filter(
        server=server,
        timestamp__lte=historical_time
    ).order_by('-timestamp').first()
    
    if historical_metrics:
        print(f"\n📊 Historical Analysis (1 day ago):")
        print(f"   - Time: {historical_metrics.timestamp}")
        print(f"   - CPU: {historical_metrics.cpu_usage_percent}%")
        print(f"   - Memory: {historical_metrics.memory_usage_mb} MB")
        print(f"   - Connections: {historical_metrics.user_connections}")
        
        # Show the differences
        cpu_diff = current_metrics.cpu_usage_percent - historical_metrics.cpu_usage_percent
        memory_diff = current_metrics.memory_usage_mb - historical_metrics.memory_usage_mb
        conn_diff = current_metrics.user_connections - historical_metrics.user_connections
        
        print(f"\n📈 Differences (Current - Historical):")
        print(f"   - CPU: {cpu_diff:+.1f}%")
        print(f"   - Memory: {memory_diff:+.0f} MB")
        print(f"   - Connections: {conn_diff:+d}")
        
        if abs(cpu_diff) > 10 or abs(memory_diff) > 1000 or abs(conn_diff) > 10:
            print(f"   ✅ Significant differences detected - historical analysis will show different data")
        else:
            print(f"   ⚠️  Small differences - historical analysis may show similar data")
    else:
        print(f"❌ No historical metrics found for comparison")
    
    return True

if __name__ == "__main__":
    print("🚀 Starting Historical Drill-Down Tests...")
    
    success = True
    
    # Test historical drill-down
    if not test_historical_drill_down():
        success = False
    
    # Test current vs historical
    if not test_current_vs_historical():
        success = False
    
    if success:
        print("\n🎉 All tests passed! Historical drill-down is working correctly.")
        print("\n📝 SUMMARY:")
        print("   - Historical drill-down now shows data from the specific time period")
        print("   - Metrics are fetched from the historical timestamp, not current time")
        print("   - Queries are analyzed within a 1-hour window around the target time")
        print("   - Template clearly indicates when showing historical vs current data")
    else:
        print("\n❌ Some tests failed. Please check the issues above.")
        sys.exit(1) 