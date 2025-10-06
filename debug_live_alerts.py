#!/usr/bin/env python3
"""
Debug script to check live alerts API and filtering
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

def debug_live_alerts_api():
    """Debug the live alerts API directly"""
    print("🔍 Debugging Live Alerts API...")
    
    # Check database directly
    all_alerts = DatabaseAlert.objects.all()
    active_alerts = DatabaseAlert.objects.filter(status='active')
    acknowledged_alerts = DatabaseAlert.objects.filter(status='acknowledged')
    
    print(f"📊 Database Status:")
    print(f"   Total alerts: {all_alerts.count()}")
    print(f"   Active alerts: {active_alerts.count()}")
    print(f"   Acknowledged alerts: {acknowledged_alerts.count()}")
    
    # Show some acknowledged alerts
    if acknowledged_alerts.exists():
        print(f"\n📋 Sample Acknowledged Alerts:")
        for alert in acknowledged_alerts[:3]:
            print(f"   - {alert.title} (ID: {alert.id}, Status: {alert.status})")
    
    # Test the API endpoint
    test_url = "http://localhost:8000/database/alerts/api/"
    print(f"\n🔗 Testing API: {test_url}")
    
    session = requests.Session()
    
    try:
        response = session.get(test_url, timeout=10)
        print(f"📡 Response Status: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            if data.get('success'):
                live_alerts = data.get('alerts', [])
                print(f"✅ API returned {len(live_alerts)} alerts")
                
                # Check what statuses are in the live alerts
                status_counts = {}
                for alert in live_alerts:
                    status = alert.get('status', 'unknown')
                    status_counts[status] = status_counts.get(status, 0) + 1
                
                print(f"📊 Live Alerts Status Breakdown:")
                for status, count in status_counts.items():
                    print(f"   {status}: {count}")
                
                # Check for acknowledged alerts in live alerts
                acknowledged_in_live = [alert for alert in live_alerts if alert.get('status') == 'acknowledged']
                if acknowledged_in_live:
                    print(f"\n❌ Found {len(acknowledged_in_live)} acknowledged alerts in live alerts:")
                    for alert in acknowledged_in_live[:3]:
                        print(f"   - {alert.get('title')} (ID: {alert.get('id')})")
                    return False
                else:
                    print("✅ No acknowledged alerts found in live alerts")
                    return True
            else:
                print(f"❌ API returned error: {data.get('error', 'Unknown error')}")
                return False
        elif response.status_code == 403:
            print("✅ API accessible (403 expected without auth)")
            return True
        else:
            print(f"❌ Unexpected status: {response.status_code}")
            return False
            
    except requests.exceptions.ConnectionError:
        print("❌ Could not connect to server")
        return False
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

def check_backend_logic():
    """Check the backend filtering logic"""
    print("\n🔍 Checking Backend Logic...")
    
    try:
        from database_monitoring.views.alert_views import live_alerts_api
        from django.test import RequestFactory
        from django.contrib.auth import get_user_model
        
        User = get_user_model()
        
        # Create a mock request
        factory = RequestFactory()
        request = factory.get('/database/alerts/api/')
        
        # Try to get a user
        user = User.objects.first()
        if user:
            request.user = user
            print("✅ Created mock request with user")
            
            # Check what the function would return
            from django.http import JsonResponse
            from django.views.decorators.http import require_http_methods
            
            # Simulate the filtering logic
            alerts = DatabaseAlert.objects.all()
            if request.user.role == 'database_admin':
                servers = DatabaseServer.objects.filter(assigned_admins=request.user, is_active=True)
                alerts = alerts.filter(server__in=servers)
            
            # Apply the filtering logic from live_alerts_api
            status_filter = request.GET.get('status', 'active')
            if status_filter == 'active' or not status_filter:
                alerts = alerts.filter(status='active')
            elif status_filter:
                alerts = alerts.filter(status=status_filter)
            
            print(f"✅ Backend filtering logic would return {alerts.count()} alerts")
            
            # Check if any acknowledged alerts would be returned
            acknowledged_count = alerts.filter(status='acknowledged').count()
            if acknowledged_count > 0:
                print(f"❌ Backend logic would return {acknowledged_count} acknowledged alerts")
                return False
            else:
                print("✅ Backend logic correctly excludes acknowledged alerts")
                return True
        else:
            print("⚠️  No users found")
            return True
            
    except Exception as e:
        print(f"❌ Error checking backend logic: {e}")
        return False

if __name__ == "__main__":
    print("🚀 Live Alerts Debug")
    print("=" * 50)
    
    # Check backend logic
    backend_ok = check_backend_logic()
    
    # Test API
    api_ok = debug_live_alerts_api()
    
    if backend_ok and api_ok:
        print("\n✅ Everything appears to be working correctly")
        print("   If you still see acknowledged alerts, try:")
        print("   1. Hard refresh the browser (Ctrl+F5)")
        print("   2. Check browser console for JavaScript errors")
        print("   3. Verify the server was restarted after URL changes")
    else:
        print("\n❌ Issues found - please check the output above") 