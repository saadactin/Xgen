#!/usr/bin/env python3
"""
Debug script to check MongoDB metrics and template routing
"""

import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from database_monitoring.models import DatabaseServer, MongoDBMetrics, MySQLMetrics
from database_monitoring.utils import get_latest_metrics_for_server
from database_monitoring.views.multi_database_views import get_metrics_summary_for_db_type

def debug_mongodb_server():
    """Debug MongoDB server metrics"""
    print("🔍 Debugging MongoDB Server Metrics")
    print("=" * 50)
    
    # Find MongoDB server
    mongo_server = DatabaseServer.objects.filter(database_type__name='mongodb').first()
    if not mongo_server:
        print("❌ No MongoDB server found")
        return
    
    print(f"📍 Found MongoDB server: {mongo_server.name}")
    print(f"   - Hostname: {mongo_server.hostname}:{mongo_server.port}")
    print(f"   - Status: {mongo_server.status}")
    print(f"   - Database Type: {mongo_server.database_type.name}")
    
    # Get latest metrics
    print("\n📊 Latest Metrics:")
    latest_metric = get_latest_metrics_for_server(mongo_server)
    
    if latest_metric:
        print(f"✅ Found latest metric (ID: {latest_metric.id})")
        print(f"   - Timestamp: {latest_metric.timestamp}")
        print(f"   - Current Connections: {latest_metric.current_connections}")
        print(f"   - Available Connections: {latest_metric.available_connections}")
        print(f"   - Resident Memory: {latest_metric.resident_memory_mb}MB")
        print(f"   - Data Size: {latest_metric.data_size_mb}MB")
        print(f"   - Insert Operations: {latest_metric.insert_operations}")
        print(f"   - Query Operations: {latest_metric.query_operations}")
        print(f"   - Is Master: {latest_metric.is_master}")
        print(f"   - Is Secondary: {latest_metric.is_secondary}")
    else:
        print("❌ No metrics found")
        return
    
    # Test metrics summary generation
    print("\n🔧 Testing Metrics Summary Generation:")
    metrics_summary = get_metrics_summary_for_db_type(mongo_server, latest_metric, 'mongodb')
    
    if metrics_summary:
        print("✅ Metrics summary generated successfully")
        print(f"   - CPU Usage: {metrics_summary.get('cpu_usage', 'N/A')}")
        print(f"   - Memory Usage MB: {metrics_summary.get('memory_usage_mb', 'N/A')}")
        print(f"   - Connections: {metrics_summary.get('connections', 'N/A')}")
        print(f"   - Max Connections: {metrics_summary.get('max_connections', 'N/A')}")
        print(f"   - Data Size MB: {metrics_summary.get('data_size_mb', 'N/A')}")
        
        print("\n   Database Specific:")
        db_specific = metrics_summary.get('database_specific', {})
        for key, value in db_specific.items():
            print(f"     - {key}: {value}")
    else:
        print("❌ Failed to generate metrics summary")

def debug_mysql_server():
    """Debug MySQL server metrics"""
    print("\n🔍 Debugging MySQL Server Metrics")
    print("=" * 50)
    
    # Find MySQL server
    mysql_server = DatabaseServer.objects.filter(database_type__name='mysql').first()
    if not mysql_server:
        print("❌ No MySQL server found")
        return
    
    print(f"📍 Found MySQL server: {mysql_server.name}")
    print(f"   - Hostname: {mysql_server.hostname}:{mysql_server.port}")
    print(f"   - Status: {mysql_server.status}")
    print(f"   - Database Type: {mysql_server.database_type.name}")
    
    # Get latest metrics
    print("\n📊 Latest Metrics:")
    latest_metric = get_latest_metrics_for_server(mysql_server)
    
    if latest_metric:
        print(f"✅ Found latest metric (ID: {latest_metric.id})")
        print(f"   - Timestamp: {latest_metric.timestamp}")
        print(f"   - Threads Connected: {latest_metric.threads_connected}")
        print(f"   - Max Connections: {latest_metric.max_connections}")
        print(f"   - Slow Queries: {latest_metric.slow_queries}")
        print(f"   - Buffer Pool Read Requests: {latest_metric.innodb_buffer_pool_read_requests}")
        print(f"   - Buffer Pool Reads: {latest_metric.innodb_buffer_pool_reads}")
        
        # Calculate hit ratio
        if latest_metric.innodb_buffer_pool_read_requests > 0:
            hit_ratio = ((latest_metric.innodb_buffer_pool_read_requests - latest_metric.innodb_buffer_pool_reads) / latest_metric.innodb_buffer_pool_read_requests) * 100
            print(f"   - Buffer Hit Ratio: {hit_ratio:.2f}%")
    else:
        print("❌ No metrics found")
        return
    
    # Test metrics summary generation
    print("\n🔧 Testing Metrics Summary Generation:")
    metrics_summary = get_metrics_summary_for_db_type(mysql_server, latest_metric, 'mysql')
    
    if metrics_summary:
        print("✅ Metrics summary generated successfully")
        print(f"   - CPU Usage: {metrics_summary.get('cpu_usage', 'N/A')}")
        print(f"   - Memory Usage MB: {metrics_summary.get('memory_usage_mb', 'N/A')}")
        print(f"   - Connections: {metrics_summary.get('connections', 'N/A')}")
        print(f"   - Max Connections: {metrics_summary.get('max_connections', 'N/A')}")
        print(f"   - Buffer Cache Hit Ratio: {metrics_summary.get('buffer_cache_hit_ratio', 'N/A')}")
        print(f"   - Slow Queries: {metrics_summary.get('slow_queries', 'N/A')}")
        
        print("\n   Database Specific:")
        db_specific = metrics_summary.get('database_specific', {})
        for key, value in db_specific.items():
            print(f"     - {key}: {value}")
    else:
        print("❌ Failed to generate metrics summary")

def check_template_files():
    """Check if template files exist"""
    print("\n📁 Checking Template Files:")
    print("=" * 50)
    
    import os
    template_dir = "C:\\Users\\SaadSayyed\\Desktop\\XgenDB-ActBranch\\templates\\database_monitoring"
    
    templates = {
        'mysql_detailed_instance.html': 'MySQL Template',
        'mongodb_detailed_instance.html': 'MongoDB Template',
        'generic_detailed_instance.html': 'Generic Template',
        'detailed_instance.html': 'SQL Server Template'
    }
    
    for template_file, description in templates.items():
        file_path = os.path.join(template_dir, template_file)
        exists = os.path.exists(file_path)
        status = "✅ Exists" if exists else "❌ Missing"
        print(f"   {description}: {status}")

if __name__ == '__main__':
    debug_mongodb_server()
    debug_mysql_server()
    check_template_files()