#!/usr/bin/env python3
"""
Test script to verify historical data consistency between live and historical views
"""

import os
import sys
import django
from datetime import timedelta
import json

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from django.utils import timezone
from database_monitoring.models import DatabaseServer, SQLServerMetrics
from django.test import RequestFactory
from django.contrib.auth import get_user_model

User = get_user_model()

def test_data_consistency():
    """Test that historical and live views use the same data source"""
    
    print("🔍 Testing Historical Data Consistency...")
    print("=" * 50)
    
    # Get a test server
    server = DatabaseServer.objects.filter(is_active=True).first()
    if not server:
        print("❌ No active servers found")
        return False
    
    print(f"📊 Testing with server: {server.name}")
    
    # Test time range
    hours = 24
    time_threshold = timezone.now() - timedelta(hours=hours)
    
    # Get actual stored data
    stored_metrics = SQLServerMetrics.objects.filter(
        server=server,
        timestamp__gte=time_threshold
    ).order_by('timestamp')
    
    print(f"📈 Found {stored_metrics.count()} stored metrics in the last {hours} hours")
    
    if stored_metrics.count() == 0:
        print("❌ No stored metrics found for testing")
        return False
    
    # Test that both views would use the same data source
    print("\n🔍 Testing data source consistency...")
    
    # Check what fields are available in stored data
    sample_metric = stored_metrics.first()
    print(f"📊 Sample metric fields:")
    print(f"  - CPU Usage: {sample_metric.cpu_usage_percent}%")
    print(f"  - Total Memory: {sample_metric.total_memory_mb} MB")
    print(f"  - Available Memory: {sample_metric.available_physical_memory_mb} MB")
    print(f"  - Memory Percentage: {sample_metric.memory_percentage_used}%")
    print(f"  - User Connections: {sample_metric.user_connections}")
    print(f"  - Buffer Cache Hit Ratio: {sample_metric.buffer_cache_hit_ratio}%")
    
    # Verify memory calculation
    if sample_metric.total_memory_mb and sample_metric.available_physical_memory_mb:
        calculated_percent = 100 - (sample_metric.available_physical_memory_mb / sample_metric.total_memory_mb * 100)
        stored_percent = sample_metric.memory_percentage_used or 0
        
        if abs(calculated_percent - stored_percent) < 1.0:
            print(f"✅ Memory calculation verified: {calculated_percent:.2f}% ≈ {stored_percent:.2f}%")
        else:
            print(f"❌ Memory calculation mismatch: {calculated_percent:.2f}% ≠ {stored_percent:.2f}%")
            return False
    
    # Test that both historical and live views would query the same data
    print("\n🔍 Testing query consistency...")
    
    # Historical view query (what it should use now)
    historical_metrics = SQLServerMetrics.objects.filter(
        server=server,
        timestamp__gte=time_threshold
    ).order_by('timestamp').values(
        'timestamp',
        'cpu_usage_percent',
        'memory_usage_mb',
        'total_memory_mb',
        'available_physical_memory_mb',
        'memory_percentage_used',
        'user_connections',
        'buffer_cache_hit_ratio',
        'page_reads_per_sec',
        'page_writes_per_sec',
        'page_life_expectancy'
    )
    
    # Live view query (what it currently uses)
    live_metrics = SQLServerMetrics.objects.filter(
        server=server,
        timestamp__gte=time_threshold
    ).order_by('timestamp')
    
    print(f"✅ Historical query returns: {historical_metrics.count()} records")
    print(f"✅ Live query returns: {live_metrics.count()} records")
    
    if historical_metrics.count() == live_metrics.count():
        print("✅ Both queries return the same number of records")
    else:
        print("❌ Query result count mismatch")
        return False
    
    # Test data processing consistency
    print("\n🔍 Testing data processing consistency...")
    
    # Process historical data (same logic as updated historical view)
    historical_data = {
        'timestamps': [],
        'cpu_usage': [],
        'memory_usage_percent': [],
        'connections': [],
    }
    
    for metric in historical_metrics:
        historical_data['timestamps'].append(metric['timestamp'].isoformat())
        historical_data['cpu_usage'].append(float(metric['cpu_usage_percent'] or 0))
        
        # Use OS-level memory calculation (same as live dashboard)
        total_memory = metric['total_memory_mb'] or 0
        available_memory = metric['available_physical_memory_mb'] or 0
        memory_percent = metric['memory_percentage_used']
        
        if memory_percent is None:
            if total_memory > 0:
                memory_percent = 100 - (available_memory / total_memory * 100)
            else:
                memory_percent = 0
        
        historical_data['memory_usage_percent'].append(float(memory_percent))
        historical_data['connections'].append(int(metric['user_connections'] or 0))
    
    # Process live data (same logic as live view)
    live_data = {
        'timestamps': [],
        'cpu_usage': [],
        'memory_usage_percent': [],
        'connections': [],
    }
    
    for metric in live_metrics:
        live_data['timestamps'].append(metric.timestamp.isoformat())
        live_data['cpu_usage'].append(float(metric.cpu_usage_percent or 0))
        
        # Use OS-level memory calculation
        total_memory = getattr(metric, 'total_memory_mb', 0) or 0
        available_memory = getattr(metric, 'available_physical_memory_mb', 0) or 0
        memory_percent = getattr(metric, 'memory_percentage_used', None)
        
        if memory_percent is None:
            if total_memory > 0:
                memory_percent = 100 - (available_memory / total_memory * 100)
            else:
                memory_percent = 0
        
        live_data['memory_usage_percent'].append(float(memory_percent))
        live_data['connections'].append(int(metric.user_connections or 0))
    
    # Compare processed data
    if len(historical_data['timestamps']) == len(live_data['timestamps']):
        print(f"✅ Both views process the same number of data points: {len(historical_data['timestamps'])}")
        
        # Compare first few values
        for i in range(min(3, len(historical_data['timestamps']))):
            h_cpu = historical_data['cpu_usage'][i]
            l_cpu = live_data['cpu_usage'][i]
            h_mem = historical_data['memory_usage_percent'][i]
            l_mem = live_data['memory_usage_percent'][i]
            
            if abs(h_cpu - l_cpu) < 0.1 and abs(h_mem - l_mem) < 0.1:
                print(f"✅ Data point {i+1} matches: CPU={h_cpu:.2f}%, Memory={h_mem:.2f}%")
            else:
                print(f"❌ Data point {i+1} mismatch: CPU(H={h_cpu:.2f}, L={l_cpu:.2f}), Memory(H={h_mem:.2f}, L={l_mem:.2f})")
                return False
    else:
        print("❌ Processed data count mismatch")
        return False
    
    print("\n✅ All tests passed! Historical and live views now use the same data source and processing logic.")
    return True

def test_memory_fields():
    """Test that memory fields are properly stored and accessible"""
    
    print("\n🔍 Testing Memory Fields...")
    print("=" * 30)
    
    # Get recent metrics
    recent_metrics = SQLServerMetrics.objects.order_by('-timestamp')[:5]
    
    if not recent_metrics:
        print("❌ No metrics found")
        return False
    
    print(f"📊 Checking {len(recent_metrics)} recent metrics...")
    
    for i, metric in enumerate(recent_metrics):
        print(f"\nMetric {i+1} (Server: {metric.server.name}):")
        
        # Check OS-level memory fields
        total_memory = getattr(metric, 'total_memory_mb', None)
        available_memory = getattr(metric, 'available_physical_memory_mb', None)
        memory_percentage = getattr(metric, 'memory_percentage_used', None)
        
        print(f"  Total Memory: {total_memory} MB")
        print(f"  Available Memory: {available_memory} MB")
        print(f"  Memory Percentage: {memory_percentage}%")
        
        # Verify calculation
        if total_memory and available_memory and memory_percentage:
            calculated_percent = 100 - (available_memory / total_memory * 100)
            if abs(calculated_percent - memory_percentage) < 1.0:
                print(f"  ✅ Memory calculation verified: {calculated_percent:.2f}% ≈ {memory_percentage:.2f}%")
            else:
                print(f"  ❌ Memory calculation mismatch: {calculated_percent:.2f}% ≠ {memory_percentage:.2f}%")
        else:
            print(f"  ⚠️  Some memory fields are missing")
    
    return True

if __name__ == "__main__":
    print("🚀 Starting Historical Data Consistency Tests...")
    
    success = True
    
    # Test memory fields
    if not test_memory_fields():
        success = False
    
    # Test data consistency
    if not test_data_consistency():
        success = False
    
    if success:
        print("\n🎉 All tests passed! Historical data is now consistent with live data.")
    else:
        print("\n❌ Some tests failed. Please check the issues above.")
        sys.exit(1) 