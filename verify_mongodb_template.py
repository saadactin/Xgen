#!/usr/bin/env python3
"""
Verify MongoDB template is working correctly
"""

import os
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from database_monitoring.models import DatabaseServer
from database_monitoring.views.multi_database_views import get_metrics_summary_for_db_type
from database_monitoring.utils import get_latest_metrics_for_server

def test_mongodb_metrics():
    """Test MongoDB metrics and template data"""
    print("🔍 Testing MongoDB Metrics for Template")
    print("=" * 50)
    
    # Find servervikas MongoDB
    mongo_server = DatabaseServer.objects.get(id='4c64bbd2-7930-4cd9-bf54-8ea6bc31b777')
    print(f"📍 Server: {mongo_server.name}")
    print(f"   - Database Type: {mongo_server.database_type.name}")
    print(f"   - Status: {mongo_server.status}")
    
    # Get latest metrics
    latest_metric = get_latest_metrics_for_server(mongo_server)
    print(f"\n📊 Latest Metrics: {latest_metric is not None}")
    
    if latest_metric:
        print(f"   - Timestamp: {latest_metric.timestamp}")
        print(f"   - Connections: {latest_metric.current_connections}")
        print(f"   - Memory: {latest_metric.resident_memory_mb}MB")
    
    # Generate metrics summary (what the template uses)
    metrics_summary = get_metrics_summary_for_db_type(mongo_server, latest_metric, 'mongodb')
    print(f"\n🎯 Metrics Summary for Template:")
    
    if metrics_summary:
        print("   ✅ Quick Access Metrics:")
        print(f"      - CPU Usage: {metrics_summary.get('cpu_usage', 'N/A')}%")
        print(f"      - Memory: {metrics_summary.get('memory_usage_mb', 'N/A')}MB")
        print(f"      - Connections: {metrics_summary.get('connections', 'N/A')}")
        print(f"      - Max Connections: {metrics_summary.get('max_connections', 'N/A')}")
        print(f"      - Data Size: {metrics_summary.get('data_size_mb', 'N/A')}MB")
        print(f"      - Index Hit Ratio: {metrics_summary.get('index_hit_ratio', 'N/A')}%")
        
        db_specific = metrics_summary.get('database_specific', {})
        print("\n   ✅ Database Specific Metrics:")
        print(f"      - Insert Operations: {db_specific.get('insert_operations', 'N/A')}")
        print(f"      - Query Operations: {db_specific.get('query_operations', 'N/A')}")
        print(f"      - Update Operations: {db_specific.get('update_operations', 'N/A')}")
        print(f"      - Delete Operations: {db_specific.get('delete_operations', 'N/A')}")
        print(f"      - Is Master: {db_specific.get('is_master', 'N/A')}")
        print(f"      - Is Secondary: {db_specific.get('is_secondary', 'N/A')}")
    else:
        print("   ❌ No metrics summary generated")
    
    print(f"\n🌐 CORRECT URL TO USE:")
    print(f"   http://localhost:8000/database/detailed-instance/{mongo_server.id}/")
    
if __name__ == '__main__':
    test_mongodb_metrics()