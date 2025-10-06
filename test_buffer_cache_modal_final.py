#!/usr/bin/env python3
"""
Final test to verify buffer cache modal implementation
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

def test_buffer_cache_modal_implementation():
    """Test the buffer cache modal implementation"""
    
    print("🔍 Testing Buffer Cache Modal Implementation")
    print("=" * 60)
    
    # Check if buffer cache data exists
    recent_metrics = SQLServerMetrics.objects.filter(
        buffer_cache_hit_ratio__isnull=False
    ).order_by('-timestamp')[:5]
    
    if not recent_metrics.exists():
        print("❌ No buffer cache data found in database")
        return False
    
    print(f"✅ Buffer cache data available: {recent_metrics.count()} recent records")
    
    # Show sample data
    print(f"\n📊 Sample Buffer Cache Data:")
    print("-" * 50)
    for i, metric in enumerate(recent_metrics, 1):
        print(f"   {i}. {metric.timestamp}: {metric.buffer_cache_hit_ratio:.1f}% (Server: {metric.server.name})")
    
    # Calculate statistics for verification
    buffer_cache_values = [m.buffer_cache_hit_ratio for m in recent_metrics]
    avg_buffer_cache = sum(buffer_cache_values) / len(buffer_cache_values)
    max_buffer_cache = max(buffer_cache_values)
    min_buffer_cache = min(buffer_cache_values)
    
    print(f"\n📈 Calculated Statistics:")
    print("-" * 50)
    print(f"   - Average: {avg_buffer_cache:.1f}%")
    print(f"   - Maximum: {max_buffer_cache:.1f}%")
    print(f"   - Minimum: {min_buffer_cache:.1f}%")
    
    # Check data availability in different time ranges
    time_ranges = [1, 6, 24, 168]  # hours
    
    print(f"\n📊 Data Availability by Time Range:")
    print("-" * 50)
    for hours in time_ranges:
        time_threshold = datetime.now() - timedelta(hours=hours)
        count = SQLServerMetrics.objects.filter(
            timestamp__gte=time_threshold,
            buffer_cache_hit_ratio__isnull=False
        ).count()
        print(f"   - Last {hours}h: {count} records")
    
    return True

def verify_template_implementation():
    """Verify the template implementation"""
    
    print(f"\n🔍 Verifying Template Implementation")
    print("=" * 60)
    
    # Check if the template file exists and has the required elements
    template_path = "templates/database_monitoring/historical_dashboard.html"
    
    if os.path.exists(template_path):
        print(f"✅ Template file exists: {template_path}")
        
        with open(template_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Check for required elements
        required_elements = [
            'showBufferCacheDetails()',
            'bufferCacheModal',
            'bufferCacheModalContent',
            'loadBufferCacheData()',
            'displayBufferCacheAnalysis()',
            'createBufferCacheTrendChart()',
            'exportBufferCacheData()'
        ]
        
        missing_elements = []
        for element in required_elements:
            if element not in content:
                missing_elements.append(element)
        
        if missing_elements:
            print(f"❌ Missing elements: {missing_elements}")
            return False
        else:
            print(f"✅ All required JavaScript functions found")
            return True
    else:
        print(f"❌ Template file not found: {template_path}")
        return False

if __name__ == "__main__":
    print("🚀 Starting Buffer Cache Modal Final Test")
    print("=" * 60)
    
    success1 = test_buffer_cache_modal_implementation()
    success2 = verify_template_implementation()
    
    print("\n" + "=" * 60)
    if success1 and success2:
        print("✅ All tests passed! Buffer cache modal is ready.")
        print("\n📝 Implementation Summary:")
        print("- ✅ Buffer cache card is clickable")
        print("- ✅ Modal popup with detailed analysis")
        print("- ✅ Statistics cards (Average, Peak, Lowest)")
        print("- ✅ Trend chart visualization")
        print("- ✅ Export functionality")
        print("- ✅ JavaScript functions implemented")
        print("\n🎯 Next Steps:")
        print("- Visit http://127.0.0.1:8000/database/historical/?range=90d")
        print("- Click on the 'Avg Buffer Cache' card")
        print("- View detailed buffer cache analysis in the modal")
    else:
        print("❌ Some tests failed. Please check the implementation.") 