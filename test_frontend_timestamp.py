#!/usr/bin/env python3
"""
Test script to verify frontend timestamp parsing
"""

import os
import sys
import django
from datetime import datetime, timedelta

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from database_monitoring.models import SQLServerMetrics, DatabaseServer
from django.utils import timezone
from django.test import RequestFactory
from database_monitoring.views.monitoring_charts_views import buffer_cache_metrics_api
from django.contrib.auth import get_user_model
import pytz

User = get_user_model()

def test_frontend_timestamp_parsing():
    """Test that frontend can parse IST timestamps correctly"""
    
    print("🧪 Testing Frontend Timestamp Parsing")
    print("=" * 50)
    
    # Get ACTIN_TEST server
    server = DatabaseServer.objects.filter(name='ACTIN_TEST').first()
    if not server:
        print("❌ ACTIN_TEST server not found")
        return
    
    print(f"📊 Testing server: {server.name}")
    
    # Create a test user with admin access
    user, created = User.objects.get_or_create(
        username='test_admin',
        defaults={
            'email': 'test@example.com',
            'role': 'admin',
            'is_staff': True,
            'is_superuser': True
        }
    )
    
    # Create request factory
    factory = RequestFactory()
    
    # Test the buffer cache API
    print(f"\n📅 Testing Buffer Cache API with IST timestamps:")
    print("-" * 50)
    
    # Create request for 24h range
    request = factory.get(f'/database/sqlserver/{server.id}/buffer-cache-metrics/?hours=24')
    request.user = user
    
    try:
        # Call the API
        response = buffer_cache_metrics_api(request, str(server.id))
        
        print(f"   Status Code: {response.status_code}")
        
        if response.status_code == 200:
            # Parse JSON response
            import json
            data = json.loads(response.content.decode('utf-8'))
            
            print(f"   Success: {data.get('success', False)}")
            print(f"   Has Data: {data.get('has_data', False)}")
            print(f"   Message: {data.get('message', 'No message')}")
            
            if data.get('has_data', False):
                timestamps = data.get('timestamps', [])
                buffer_cache_hit_ratio = data.get('buffer_cache_hit_ratio', [])
                
                print(f"   Data Points: {len(timestamps)}")
                if timestamps and buffer_cache_hit_ratio:
                    print(f"   First timestamp: {timestamps[0]}")
                    print(f"   Last timestamp: {timestamps[-1]}")
                    print(f"   First value: {buffer_cache_hit_ratio[0]}%")
                    print(f"   Last value: {buffer_cache_hit_ratio[-1]}%")
                    
                    # Test JavaScript timestamp parsing simulation
                    print(f"\n🔧 Testing JavaScript Timestamp Parsing:")
                    print("-" * 40)
                    
                    for i, ts in enumerate(timestamps[:3]):  # Test first 3 timestamps
                        print(f"   Timestamp {i+1}: {ts}")
                        
                        # Simulate JavaScript Date parsing
                        try:
                            # This simulates what the frontend JavaScript does
                            date = datetime.fromisoformat(ts.replace('Z', '+00:00') if 'Z' in ts else ts)
                            print(f"     ✅ Parsed successfully: {date}")
                            
                            # Simulate toLocaleString formatting
                            formatted = date.strftime('%b %d, %Y, %H:%M IST')
                            print(f"     📅 Formatted: {formatted}")
                            
                        except Exception as e:
                            print(f"     ❌ Parse error: {e}")
                    
                    # Check if timestamps are recent
                    ist_tz = pytz.timezone('Asia/Kolkata')
                    current_ist = timezone.now().astimezone(ist_tz)
                    
                    print(f"\n🕐 Current IST time: {current_ist.strftime('%Y-%m-%dT%H:%M:%S+05:30')}")
                    
                    # Parse the last timestamp to check if it's recent
                    try:
                        last_timestamp = timestamps[-1]
                        parsed_time = datetime.fromisoformat(last_timestamp.replace('Z', '+00:00') if 'Z' in last_timestamp else last_timestamp)
                        
                        # Check if it's within the last hour
                        time_diff = current_ist.replace(tzinfo=None) - parsed_time.replace(tzinfo=None)
                        if time_diff.total_seconds() < 3600:  # 1 hour
                            print(f"   ✅ Last timestamp is recent (within 1 hour)")
                        else:
                            print(f"   ⚠️  Last timestamp is old: {time_diff}")
                            
                    except Exception as e:
                        print(f"   ❌ Error checking timestamp recency: {e}")
                        
                else:
                    print(f"   ❌ No data points returned")
            else:
                print(f"   ❌ No data returned")
        else:
            print(f"   ❌ API returned error status")
            
    except Exception as e:
        print(f"   ❌ Error calling API: {e}")

if __name__ == "__main__":
    test_frontend_timestamp_parsing() 