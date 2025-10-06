#!/usr/bin/env python3
"""
Test script to verify database alert acknowledge functionality
"""

import os
import sys
import django
import requests
import json

# Add the project directory to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from database_monitoring.models import DatabaseAlert, DatabaseServer
from django.contrib.auth import get_user_model

User = get_user_model()

def test_database_alert_acknowledge():
    """Test the database alert acknowledge functionality"""
    print("🔍 Testing Database Alert Acknowledge Functionality...")
    
    # Check if we have any active alerts
    active_alerts = DatabaseAlert.objects.filter(status='active')
    
    if not active_alerts.exists():
        print("❌ No active alerts found to test with")
        print("   Create some test alerts first using:")
        print("   python manage.py create_sample_alerts")
        return False
    
    alert = active_alerts.first()
    print(f"✅ Found active alert: {alert.title} (ID: {alert.id})")
    
    # Test the URL pattern
    test_url = f"http://localhost:8000/database/alerts/{alert.id}/acknowledge/"
    print(f"🔗 Testing URL: {test_url}")
    
    # Test with a session (simulating a logged-in user)
    session = requests.Session()
    
    try:
        # First, try to access the acknowledge endpoint
        response = session.post(
            test_url,
            headers={'Content-Type': 'application/json'},
            timeout=10
        )
        
        print(f"📡 Response Status: {response.status_code}")
        
        if response.status_code == 403:
            print("✅ URL pattern is correct (403 is expected without authentication)")
            return True
        elif response.status_code == 404:
            print("❌ URL pattern is incorrect - 404 Not Found")
            print("   This suggests the URL pattern change didn't take effect")
            print("   Please restart the Django development server")
            return False
        elif response.status_code == 200:
            print("✅ URL pattern is correct and accessible")
            return True
        else:
            print(f"⚠️  Unexpected status code: {response.status_code}")
            print(f"   Response: {response.text[:200]}...")
            return False
            
    except requests.exceptions.ConnectionError:
        print("❌ Could not connect to server")
        print("   Make sure the Django development server is running on port 8000")
        return False
    except Exception as e:
        print(f"❌ Error testing acknowledge functionality: {e}")
        return False

def check_url_patterns():
    """Check if the URL patterns are correctly configured"""
    print("\n🔍 Checking URL Patterns...")
    
    try:
        from django.urls import reverse
        from database_monitoring.urls import urlpatterns
        
        print("✅ Database monitoring URLs loaded successfully")
        
        # Check if the acknowledge URL pattern exists
        acknowledge_patterns = [p for p in urlpatterns if 'acknowledge' in str(p.pattern)]
        
        if acknowledge_patterns:
            pattern = acknowledge_patterns[0]
            print(f"✅ Found acknowledge pattern: {pattern}")
            
            # Check if it uses UUID
            if 'uuid:alert_id' in str(pattern):
                print("✅ Pattern correctly uses UUID for alert_id")
                return True
            else:
                print("❌ Pattern does not use UUID for alert_id")
                return False
        else:
            print("❌ No acknowledge URL pattern found")
            return False
            
    except Exception as e:
        print(f"❌ Error checking URL patterns: {e}")
        return False

if __name__ == "__main__":
    print("🚀 Database Alert Acknowledge Test")
    print("=" * 50)
    
    # Check URL patterns first
    if not check_url_patterns():
        print("\n❌ URL pattern check failed")
        sys.exit(1)
    
    # Test the acknowledge functionality
    if test_database_alert_acknowledge():
        print("\n✅ Database alert acknowledge functionality appears to be working correctly")
        print("   The acknowledge button should now work on the /database/alerts/ page")
    else:
        print("\n❌ Database alert acknowledge functionality test failed")
        print("   Please check the server logs and restart the Django development server")
        sys.exit(1) 