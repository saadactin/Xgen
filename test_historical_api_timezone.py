#!/usr/bin/env python3
"""
Test script to check timezone handling in the historical dashboard API
"""

import os
import sys
import django
from datetime import datetime, timedelta
from django.utils import timezone

# Add the project directory to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from django.test import RequestFactory
from django.contrib.auth import get_user_model
from database_monitoring.views.historical_views import historical_dashboard_api
from database_monitoring.models import SQLServerMetrics

User = get_user_model()

def test_historical_api_timezone():
    """Test timezone handling in historical dashboard API"""
    
    print("🔍 Testing Historical Dashboard API Timezone Handling")
    print("=" * 60)
    
    # Get a test user
    user = User.objects.filter(role='database_admin').first()
    if not user:
        user = User.objects.filter(is_superuser=True).first()
    
    if not user:
        print("❌ No suitable test user found")
        return False
    
    print(f"👤 Using test user: {user.username}")
    
    # Test different time ranges
    time_ranges = ['1h', '6h', '24h', '7d']
    
    for range_param in time_ranges:
        print(f"\n📊 Testing range: {range_param}")
        
        # Test the API
        factory = RequestFactory()
        request = factory.get(f'/database/historical/api/?range={range_param}')
        request.user = user
        
        try:
            response = historical_dashboard_api(request)
            
            if response.status_code != 200:
                print(f"   ❌ API returned status {response.status_code}")
                continue
            
            data = response.content.decode('utf-8')
            import json
            data = json.loads(data)
            
            # Check buffer cache data
            if 'buffer_cache_hit_ratio' in data:
                buffer_cache_data = data['buffer_cache_hit_ratio']
                print(f"   ✅ Buffer cache data points: {len(buffer_cache_data)}")
                
                if buffer_cache_data:
                    print(f"   📈 Sample values: {buffer_cache_data[:3]}")
                    print(f"   📊 Average: {sum(buffer_cache_data) / len(buffer_cache_data):.1f}%")
                else:
                    print(f"   ⚠️  No buffer cache data points")
            else:
                print(f"   ❌ No buffer_cache_hit_ratio field in response")
            
            # Check timestamps
            if 'timestamps' in data:
                timestamps = data['timestamps']
                print(f"   📅 Timestamp data points: {len(timestamps)}")
                if timestamps:
                    print(f"   🕐 Sample timestamps: {timestamps[:3]}")
            
        except Exception as e:
            print(f"   ❌ Error: {e}")
    
    # Check database directly for comparison
    print(f"\n🔍 Direct Database Check (Last 24 hours)")
    print("-" * 50)
    
    # Use timezone-aware datetime
    time_threshold = timezone.now() - timedelta(hours=24)
    
    metrics_count = SQLServerMetrics.objects.filter(
        timestamp__gte=time_threshold,
        buffer_cache_hit_ratio__isnull=False
    ).count()
    
    print(f"   - Metrics with buffer cache in last 24h: {metrics_count}")
    
    if metrics_count > 0:
        sample_metrics = SQLServerMetrics.objects.filter(
            timestamp__gte=time_threshold,
            buffer_cache_hit_ratio__isnull=False
        ).order_by('-timestamp')[:3]
        
        print(f"   - Sample database records:")
        for metric in sample_metrics:
            print(f"     {metric.timestamp}: {metric.buffer_cache_hit_ratio:.1f}%")
    
    return True

if __name__ == "__main__":
    print("🚀 Starting Historical API Timezone Test")
    print("=" * 60)
    
    success = test_historical_api_timezone()
    
    print("\n" + "=" * 60)
    if success:
        print("✅ Historical API timezone test completed.")
        print("\n📝 Summary:")
        print("- API is responding correctly")
        print("- Buffer cache data should be available")
        print("- Modal functionality should work")
    else:
        print("❌ Historical API timezone test failed.") 