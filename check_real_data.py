#!/usr/bin/env python3
"""
Check real data available for ML recommendations
"""

import os
import sys
import django
from datetime import datetime, timedelta

# Add the project directory to the Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from database_monitoring.models import (
    DatabaseServer, DatabaseQuery, SQLHashDetailedData, 
    SQLHashData, SQLServerMetrics
)
from django.utils import timezone

def check_real_data():
    """Check what real data is available for ML recommendations"""
    
    print("🔍 Checking Real Data for ML Recommendations")
    print("=" * 60)
    
    # Check DatabaseQuery (long-running queries)
    print("\n📊 DatabaseQuery (Long-running queries):")
    total_queries = DatabaseQuery.objects.count()
    recent_queries = DatabaseQuery.objects.filter(
        last_execution__gte=timezone.now() - timedelta(hours=24)
    ).count()
    expensive_queries = DatabaseQuery.objects.filter(
        avg_duration_ms__gt=1000
    ).count()
    
    print(f"   Total queries: {total_queries}")
    print(f"   Recent queries (24h): {recent_queries}")
    print(f"   Expensive queries (>1s): {expensive_queries}")
    
    if total_queries > 0:
        latest_query = DatabaseQuery.objects.latest('last_execution')
        print(f"   Latest query: {latest_query.last_execution}")
        print(f"   Sample query: {latest_query.query_text[:100]}...")
    
    # Check SQLHashDetailedData
    print("\n📊 SQLHashDetailedData (Detailed hash info):")
    total_hash_detailed = SQLHashDetailedData.objects.count()
    recent_hash_detailed = SQLHashDetailedData.objects.filter(
        collected_at__gte=timezone.now() - timedelta(hours=24)
    ).count()
    
    print(f"   Total records: {total_hash_detailed}")
    print(f"   Recent records (24h): {recent_hash_detailed}")
    
    if total_hash_detailed > 0:
        latest_hash = SQLHashDetailedData.objects.latest('collected_at')
        print(f"   Latest record: {latest_hash.collected_at}")
        print(f"   Sample query: {latest_hash.sample_query_text[:100]}...")
    
    # Check SQLHashData
    print("\n📊 SQLHashData (Basic hash info):")
    total_hash = SQLHashData.objects.count()
    recent_hash = SQLHashData.objects.filter(
        collected_at__gte=timezone.now() - timedelta(hours=24)
    ).count()
    
    print(f"   Total records: {total_hash}")
    print(f"   Recent records (24h): {recent_hash}")
    
    if total_hash > 0:
        latest_sql = SQLHashData.objects.latest('collected_at')
        print(f"   Latest record: {latest_sql.collected_at}")
        print(f"   Sample query: {latest_sql.sql_text[:100]}...")
    
    # Check SQLServerMetrics
    print("\n📊 SQLServerMetrics (Performance metrics):")
    total_metrics = SQLServerMetrics.objects.count()
    recent_metrics = SQLServerMetrics.objects.filter(
        timestamp__gte=timezone.now() - timedelta(hours=24)
    ).count()
    
    print(f"   Total records: {total_metrics}")
    print(f"   Recent records (24h): {recent_metrics}")
    
    if total_metrics > 0:
        latest_metric = SQLServerMetrics.objects.latest('timestamp')
        print(f"   Latest record: {latest_metric.timestamp}")
        print(f"   CPU Usage: {latest_metric.cpu_usage_percent}%")
        print(f"   Memory Usage: {latest_metric.memory_usage_mb} MB")
    
    # Check servers
    print("\n📊 Database Servers:")
    servers = DatabaseServer.objects.all()
    print(f"   Total servers: {servers.count()}")
    for server in servers:
        print(f"   - {server.name} (ID: {server.id})")
    
    # Summary
    print("\n🎯 Summary for ML Recommendations:")
    if recent_queries > 0 or recent_hash_detailed > 0 or recent_hash > 0:
        print("   ✅ REAL DATA AVAILABLE - ML recommendations will use live data")
        print(f"   📈 Recent data points: {recent_queries + recent_hash_detailed + recent_hash}")
    else:
        print("   ⚠️ NO RECENT DATA - ML recommendations may show empty results")
        print("   💡 Check your data collection agents/scripts")
    
    print("\n" + "=" * 60)

if __name__ == "__main__":
    check_real_data() 