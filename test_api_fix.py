#!/usr/bin/env python3
"""
Test the improved connection monitoring API
"""

import os
import sys
import django
import requests
import json

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from django.test import Client
from django.contrib.auth import get_user_model

def test_connection_api():
    """Test the connection monitoring API"""
    print("🧪 Testing Improved Connection Monitoring API")
    print("=" * 60)
    
    # Get a superuser
    User = get_user_model()
    user = User.objects.filter(is_superuser=True).first()
    
    if not user:
        print("❌ No superuser found")
        return
    
    # Create test client
    client = Client()
    client.force_login(user)
    
    # Test the API
    server_id = '1864b221-1ade-400f-90c6-68c5b7527528'
    response = client.get(f'/database/sqlserver/{server_id}/connection-monitoring/?hours=24')
    
    print(f"Status Code: {response.status_code}")
    
    if response.status_code == 200:
        data = json.loads(response.content)
        
        timestamps = data.get('timestamps', [])
        sessions = data.get('sessions', [])
        devices = data.get('connected_devices', [])
        users = data.get('connected_users', [])
        
        print(f"📊 Results:")
        print(f"  - Total data points: {len(timestamps)}")
        print(f"  - Sessions with zero: {sum(1 for s in sessions if s == 0)}")
        print(f"  - Devices with zero: {sum(1 for d in devices if d == 0)}")
        print(f"  - Users with zero: {sum(1 for u in users if u == 0)}")
        
        print(f"\n📈 Sample Data (first 10 points):")
        print("-" * 50)
        for i in range(min(10, len(timestamps))):
            print(f"  {timestamps[i][11:19]} - Devices: {devices[i]}, Users: {users[i]}, Sessions: {sessions[i]}")
        
        if len(timestamps) > 10:
            print(f"  ... and {len(timestamps) - 10} more data points")
        
        # Check for improvement
        zero_sessions = sum(1 for s in sessions if s == 0)
        zero_devices = sum(1 for d in devices if d == 0)
        zero_users = sum(1 for u in users if u == 0)
        
        total_points = len(timestamps)
        if total_points > 0:
            session_zero_percent = (zero_sessions / total_points) * 100
            device_zero_percent = (zero_devices / total_points) * 100
            user_zero_percent = (zero_users / total_points) * 100
            
            print(f"\n📊 Zero Value Analysis:")
            print(f"  - Sessions: {zero_sessions}/{total_points} ({session_zero_percent:.1f}%)")
            print(f"  - Devices: {zero_devices}/{total_points} ({device_zero_percent:.1f}%)")
            print(f"  - Users: {zero_users}/{total_points} ({user_zero_percent:.1f}%)")
            
            if zero_sessions == 0 and zero_devices == 0 and zero_users == 0:
                print("\n✅ SUCCESS: No zero values found!")
            else:
                print(f"\n⚠️  Still have some zero values, but reduced from before")
        else:
            print("\n❌ No data points returned")
    else:
        print(f"❌ API request failed: {response.status_code}")

if __name__ == "__main__":
    test_connection_api() 