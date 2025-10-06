#!/usr/bin/env python3
"""
Test script to check buffer cache data availability in different time ranges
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

from database_monitoring.models import SQLServerMetrics

def test_buffer_cache_data_availability():
    """Test buffer cache data availability in different time ranges"""
    
    print("🔍 Testing Buffer Cache Data Availability")
    print("=" * 60)
    
    # Test different time ranges
    time_ranges = [
        ('1h', 1),
        ('6h', 6), 
        ('24h', 24),
        ('7d', 168),
        ('30d', 720),
        ('90d', 2160)
    ]
    
    for range_name, hours in time_ranges:
        time_threshold = datetime.now() - timedelta(hours=hours)
        
        # Count metrics with buffer cache data
        metrics_count = SQLServerMetrics.objects.filter(
            timestamp__gte=time_threshold,
            buffer_cache_hit_ratio__isnull=False
        ).count()
        
        # Get sample data
        sample_metrics = SQLServerMetrics.objects.filter(
            timestamp__gte=time_threshold,
            buffer_cache_hit_ratio__isnull=False
        ).order_by('-timestamp')[:3]
        
        print(f"\n📊 Time Range: {range_name} ({hours} hours)")
        print(f"   - Metrics with buffer cache data: {metrics_count}")
        
        if sample_metrics:
            print(f"   - Sample data points:")
            for metric in sample_metrics:
                print(f"     {metric.timestamp}: {metric.buffer_cache_hit_ratio:.1f}% (Server: {metric.server.name})")
        else:
            print(f"   - No buffer cache data found")
    
    # Check overall data availability
    print(f"\n📈 Overall Buffer Cache Data Summary:")
    print("-" * 50)
    
    total_metrics = SQLServerMetrics.objects.count()
    metrics_with_buffer_cache = SQLServerMetrics.objects.filter(
        buffer_cache_hit_ratio__isnull=False
    ).count()
    
    print(f"   - Total metrics in database: {total_metrics}")
    print(f"   - Metrics with buffer cache data: {metrics_with_buffer_cache}")
    print(f"   - Percentage with buffer cache: {(metrics_with_buffer_cache/total_metrics*100):.1f}%" if total_metrics > 0 else "   - Percentage with buffer cache: N/A")
    
    # Check recent data specifically
    recent_24h = SQLServerMetrics.objects.filter(
        timestamp__gte=datetime.now() - timedelta(hours=24),
        buffer_cache_hit_ratio__isnull=False
    ).count()
    
    print(f"   - Recent 24h with buffer cache: {recent_24h}")
    
    return metrics_with_buffer_cache > 0

if __name__ == "__main__":
    print("🚀 Starting Buffer Cache Data Availability Test")
    print("=" * 60)
    
    success = test_buffer_cache_data_availability()
    
    print("\n" + "=" * 60)
    if success:
        print("✅ Buffer cache data is available in the database.")
        print("\n📝 Summary:")
        print("- Buffer cache metrics are being collected")
        print("- Historical dashboard API should include this data")
        print("- Modal functionality should work correctly")
    else:
        print("❌ No buffer cache data found in the database.")
        print("\n📝 Next Steps:")
        print("- Check if metrics collection is running")
        print("- Verify buffer cache data is being collected")
        print("- Ensure servers are online and accessible") 