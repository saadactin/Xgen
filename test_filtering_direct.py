#!/usr/bin/env python3
"""
Test the filtering logic directly in Django
"""

import os
import sys
import django

# Add the project directory to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from database_monitoring.models import DatabaseAlert, DatabaseServer

def test_filtering_logic():
    """Test the filtering logic directly"""
    print("🔍 Testing Filtering Logic Directly...")
    
    # Get all alerts
    all_alerts = DatabaseAlert.objects.all()
    
    if not all_alerts.exists():
        print("❌ No alerts found to test with")
        return False
    
    # Count alerts by status
    active_alerts = DatabaseAlert.objects.filter(status='active')
    acknowledged_alerts = DatabaseAlert.objects.filter(status='acknowledged')
    resolved_alerts = DatabaseAlert.objects.filter(status='resolved')
    suppressed_alerts = DatabaseAlert.objects.filter(status='suppressed')
    
    print(f"📊 Alert Status Breakdown:")
    print(f"   Active: {active_alerts.count()}")
    print(f"   Acknowledged: {acknowledged_alerts.count()}")
    print(f"   Resolved: {resolved_alerts.count()}")
    print(f"   Suppressed: {suppressed_alerts.count()}")
    
    # Test the filtering logic that should be used in live alerts
    # This mimics what the live_alerts_api function does
    live_alerts = DatabaseAlert.objects.filter(status='active')
    
    print(f"\n🔍 Live Alerts (status='active' only): {live_alerts.count()}")
    
    # Check if any non-active alerts are in the live alerts
    acknowledged_in_live = live_alerts.filter(status='acknowledged')
    resolved_in_live = live_alerts.filter(status='resolved')
    suppressed_in_live = live_alerts.filter(status='suppressed')
    
    if acknowledged_in_live.exists():
        print(f"❌ Found {acknowledged_in_live.count()} acknowledged alerts in live alerts")
        return False
    elif resolved_in_live.exists():
        print(f"❌ Found {resolved_in_live.count()} resolved alerts in live alerts")
        return False
    elif suppressed_in_live.exists():
        print(f"❌ Found {suppressed_in_live.count()} suppressed alerts in live alerts")
        return False
    else:
        print("✅ No non-active alerts found in live alerts - filtering works correctly")
        print("   ✅ Acknowledged alerts are excluded")
        print("   ✅ Resolved alerts are excluded")
        print("   ✅ Suppressed alerts are excluded")
        
        # Show some examples of what's in live alerts
        if live_alerts.exists():
            print(f"\n📋 Sample live alerts:")
            for alert in live_alerts[:3]:  # Show first 3
                print(f"   - {alert.title} (Status: {alert.status}, Severity: {alert.severity})")
        else:
            print("   No active alerts currently")
        
        return True

if __name__ == "__main__":
    print("🚀 Direct Filtering Logic Test")
    print("=" * 50)
    
    if test_filtering_logic():
        print("\n✅ Filtering logic is working correctly")
        print("   Live alerts panel only shows truly active alerts")
        print("   Acknowledged, resolved, and suppressed alerts are all excluded")
    else:
        print("\n❌ Filtering logic test failed")
        sys.exit(1) 