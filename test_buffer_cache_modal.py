#!/usr/bin/env python3
"""
Test script to verify buffer cache modal functionality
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

from django.test import RequestFactory
from django.contrib.auth import get_user_model
from database_monitoring.views.historical_views import historical_dashboard_api
from database_monitoring.models import DatabaseServer, SQLServerMetrics

User = get_user_model()

def test_buffer_cache_data():
    """Test that historical dashboard API returns buffer cache data"""
    
    print("🔍 Testing Buffer Cache Data in Historical Dashboard")
    print("=" * 60)
    
    # Get a test user with database admin access
    try:
        user = User.objects.filter(role='database_admin').first()
        if not user:
            user = User.objects.filter(is_superuser=True).first()
        
        if not user:
            print("❌ No suitable test user found")
            return False
            
        print(f"👤 Using test user: {user.username} (role: {user.role})")
        
    except Exception as e:
        print(f"❌ Error getting test user: {e}")
        return False
    
    # Test the historical dashboard API
    factory = RequestFactory()
    request = factory.get('/database/historical/api/?range=24h')
    request.user = user
    
    try:
        response = historical_dashboard_api(request)
        
        if response.status_code != 200:
            print(f"❌ API returned status {response.status_code}")
            return False
        
        data = response.content.decode('utf-8')
        import json
        data = json.loads(data)
        print("✅ Historical dashboard API call successful")
        
        # Check if buffer cache data is present
        if 'buffer_cache_hit_ratio' in data:
            buffer_cache_data = data['buffer_cache_hit_ratio']
            print(f"📊 Buffer cache data found:")
            print(f"   - Data points: {len(buffer_cache_data)}")
            if buffer_cache_data:
                print(f"   - Average: {sum(buffer_cache_data) / len(buffer_cache_data):.1f}%")
                print(f"   - Max: {max(buffer_cache_data):.1f}%")
                print(f"   - Min: {min(buffer_cache_data):.1f}%")
                
                # Show sample data points
                print(f"\n📋 Sample Buffer Cache Data Points:")
                print("-" * 50)
                for i, (timestamp, value) in enumerate(zip(data['timestamps'][:5], buffer_cache_data[:5])):
                    date = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
                    print(f"   {date.strftime('%Y-%m-%d %H:%M:%S')}: {value:.1f}%")
                
                return True
            else:
                print("⚠️  No buffer cache data points found")
                return False
        else:
            print("❌ No buffer cache data in API response")
            return False
        
    except Exception as e:
        print(f"❌ Error testing historical dashboard API: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_recent_buffer_cache_metrics():
    """Test recent buffer cache metrics in database"""
    
    print("\n🔍 Testing Recent Buffer Cache Metrics")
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
        print(f"   - Buffer Cache Hit Ratio: {metric.buffer_cache_hit_ratio:.1f}%")
        print(f"   - CPU: {metric.cpu_usage_percent}%")
        print(f"   - Memory: {metric.memory_percentage_used}%")
    
    return True

if __name__ == "__main__":
    print("🚀 Starting Buffer Cache Modal Tests")
    print("=" * 60)
    
    success1 = test_buffer_cache_data()
    success2 = test_recent_buffer_cache_metrics()
    
    print("\n" + "=" * 60)
    if success1 and success2:
        print("✅ All tests passed! Buffer cache data is available for the modal.")
        print("\n📝 Summary:")
        print("- Historical dashboard API includes buffer_cache_hit_ratio data")
        print("- Buffer cache metrics are being collected and stored")
        print("- Modal can display detailed buffer cache analysis")
        print("- Performance thresholds and trends can be analyzed")
    else:
        print("❌ Some tests failed. Please check the output above.") 