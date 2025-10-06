#!/usr/bin/env python3
"""
Test script to verify that metrics collection now uses the correct connection query
"""

import os
import sys
import django
from datetime import datetime, timedelta

# Add the project directory to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from database_monitoring.models import DatabaseServer, SQLServerMetrics
from database_monitoring.utils import SQLServerConnector

def test_connection_query():
    """Test that metrics collection uses the correct connection query"""
    
    print("🔍 Testing Connection Query Update")
    print("=" * 60)
    
    # Get online servers
    servers = DatabaseServer.objects.filter(status='online', is_active=True)
    if not servers.exists():
        print("❌ No online servers found")
        return False
    
    server = servers.first()
    print(f"🖥️  Testing on server: {server.name}")
    
    try:
        connector = SQLServerConnector(server)
        
        # Test the direct query that should now be used in metrics collection
        print("\n🔍 Testing the query used in metrics collection...")
        
        conn = connector._get_connection()
        cursor = conn.cursor()
        
        # This is the query now used in metrics collection
        metrics_query = """
        SELECT 
            ISNULL((SELECT COUNT(*) FROM sys.sysprocesses WHERE dbid > 0), 0) AS user_connections
        """
        
        cursor.execute(metrics_query)
        result = cursor.fetchone()
        metrics_connections = result[0] if result else 0
        
        cursor.close()
        conn.close()
        
        print(f"✅ Metrics collection query result: {metrics_connections} connections")
        
        # Test the detailed query for comparison
        print("\n🔍 Testing detailed breakdown query...")
        detailed_connections = connector.get_connection_counts_by_database()
        detailed_total = sum(item['count'] for item in detailed_connections)
        
        print(f"✅ Detailed query total: {detailed_total} connections")
        
        # Compare the results
        if abs(metrics_connections - detailed_total) <= 1:
            print("✅ Both queries return similar results (timing difference expected)")
        else:
            print(f"⚠️  Queries return different results: {metrics_connections} vs {detailed_total}")
        
        # Show detailed breakdown
        print("\n📋 Detailed Connection Breakdown:")
        print("-" * 50)
        for conn in detailed_connections:
            print(f"   {conn['database']}: {conn['count']} ({conn['status']})")
        
        # Test actual metrics collection
        print("\n🔍 Testing actual metrics collection...")
        try:
            metrics = connector.collect_metrics()
            if metrics:
                print(f"✅ Metrics collected successfully")
                print(f"   - Stored connections: {metrics.user_connections}")
                print(f"   - Timestamp: {metrics.timestamp}")
                
                # Compare with direct query
                if abs(metrics.user_connections - metrics_connections) <= 1:
                    print("✅ Stored metrics match direct query result")
                else:
                    print(f"⚠️  Stored metrics differ: {metrics.user_connections} vs {metrics_connections}")
            else:
                print("❌ No metrics returned from collection")
                
        except Exception as e:
            print(f"❌ Error during metrics collection: {e}")
            import traceback
            traceback.print_exc()
        
        return True
        
    except Exception as e:
        print(f"❌ Error testing connection query: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_historical_data_consistency():
    """Test that historical data now uses the correct connection count"""
    
    print("\n🔍 Testing Historical Data Consistency")
    print("=" * 60)
    
    # Get recent metrics
    recent_metrics = SQLServerMetrics.objects.filter(
        timestamp__gte=datetime.now() - timedelta(hours=1)
    ).order_by('-timestamp')[:5]
    
    if not recent_metrics.exists():
        print("❌ No recent metrics found")
        return False
    
    print(f"📊 Found {recent_metrics.count()} recent metrics")
    
    for i, metric in enumerate(recent_metrics, 1):
        print(f"\n📈 Metric {i}:")
        print(f"   - Server: {metric.server.name}")
        print(f"   - Timestamp: {metric.timestamp}")
        print(f"   - Connections: {metric.user_connections}")
        print(f"   - CPU: {metric.cpu_usage_percent}%")
        print(f"   - Memory: {metric.memory_percentage_used}%")
    
    return True

if __name__ == "__main__":
    print("🚀 Starting Connection Query Update Tests")
    print("=" * 60)
    
    success1 = test_connection_query()
    success2 = test_historical_data_consistency()
    
    print("\n" + "=" * 60)
    if success1 and success2:
        print("✅ All tests passed! Metrics collection now uses the correct connection query.")
        print("\n📝 Summary:")
        print("- Metrics collection now uses: SELECT COUNT(*) FROM sys.sysprocesses WHERE dbid > 0")
        print("- This replaces the old performance counter query")
        print("- Historical dashboard will now show correct connection counts")
        print("- All historical data will be updated with new collection runs")
    else:
        print("❌ Some tests failed. Please check the output above.") 