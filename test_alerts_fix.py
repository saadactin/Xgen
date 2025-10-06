#!/usr/bin/env python3
"""
Test script to verify the alerts API authentication fix
"""
import os
import sys
import django

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from django.test import Client
from django.urls import reverse
from django.contrib.auth import get_user_model

User = get_user_model()

def test_alerts_api_authentication():
    """Test the alerts API with and without authentication"""
    print("Testing Alerts API Authentication")
    print("=" * 50)
    
    client = Client()
    
    # Test 1: Unauthenticated request
    print("1. Testing unauthenticated request...")
    response = client.get('/database/alerts/api/')
    print(f"   Status Code: {response.status_code}")
    
    if response.status_code == 302:
        print("   ✅ Correctly redirected to login (expected)")
    elif response.status_code == 401 or response.status_code == 403:
        print("   ✅ Correctly denied access (expected)")
    else:
        print(f"   ❌ Unexpected status code: {response.status_code}")
    
    # Test 2: Authenticated request with regular user
    print("\n2. Testing authenticated request with regular user...")
    
    # Create or get a test user
    user, created = User.objects.get_or_create(
        username='testuser',
        defaults={
            'email': 'test@example.com',
            'first_name': 'Test',
            'last_name': 'User',
            'role': 'user'
        }
    )
    
    client.force_login(user)
    response = client.get('/database/alerts/api/')
    print(f"   Status Code: {response.status_code}")
    
    if response.status_code == 403:
        print("   ✅ Correctly denied access (user lacks database admin access)")
    elif response.status_code == 200:
        print("   ✅ Access granted (user has database admin access)")
        try:
            data = response.json()
            print(f"   Response: {data.get('success', False)}")
            print(f"   Alerts count: {len(data.get('alerts', []))}")
        except:
            print("   ❌ Invalid JSON response")
    else:
        print(f"   ❌ Unexpected status code: {response.status_code}")
    
    # Test 3: Authenticated request with database admin
    print("\n3. Testing authenticated request with database admin...")
    
    # Create or get a database admin user
    admin_user, created = User.objects.get_or_create(
        username='dbadmin',
        defaults={
            'email': 'admin@example.com',
            'first_name': 'Database',
            'last_name': 'Admin',
            'role': 'database_admin'
        }
    )
    
    client.force_login(admin_user)
    response = client.get('/database/alerts/api/')
    print(f"   Status Code: {response.status_code}")
    
    if response.status_code == 200:
        print("   ✅ Access granted (database admin)")
        try:
            data = response.json()
            print(f"   Response: {data.get('success', False)}")
            print(f"   Alerts count: {len(data.get('alerts', []))}")
            print(f"   Counts: {data.get('counts', {})}")
        except:
            print("   ❌ Invalid JSON response")
    else:
        print(f"   ❌ Unexpected status code: {response.status_code}")
    
    # Test 4: Test the URL resolution
    print("\n4. Testing URL resolution...")
    try:
        url = reverse('database_monitoring:live_alerts_api')
        print(f"   URL: {url}")
        print("   ✅ URL resolution successful")
    except Exception as e:
        print(f"   ❌ URL resolution failed: {e}")
    
    print("\n" + "=" * 50)
    print("Test completed!")

if __name__ == "__main__":
    test_alerts_api_authentication() 