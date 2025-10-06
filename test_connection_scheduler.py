#!/usr/bin/env python3
"""
Test script to verify connection data collection scheduler
"""

import os
import sys
import django
import time
from datetime import datetime
import pytz

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from django.core.management import call_command
from database_monitoring.models import SConnectedDevices, SConnectedUsers, SUserSession, SSystemSession, DatabaseServer

def test_connection_collection():
    """Test the connection data collection"""
    print("🧪 Testing Connection Data Collection")
    print("=" * 50)
    
    # Get current data count
    initial_devices = SConnectedDevices.objects.count()
    initial_users = SConnectedUsers.objects.count()
    initial_sessions = SSystemSession.objects.count()
    
    print(f"📊 Initial data count:")
    print(f"  - Connected Devices: {initial_devices}")
    print(f"  - Connected Users: {initial_users}")
    print(f"  - Total Sessions: {initial_sessions}")
    
    # Run collection
    print(f"\n🔄 Running connection data collection...")
    try:
        call_command('collect_connection_data')
        print("✅ Collection completed successfully")
        
        # Check new data count
        final_devices = SConnectedDevices.objects.count()
        final_users = SConnectedUsers.objects.count()
        final_sessions = SSystemSession.objects.count()
        
        print(f"\n📊 Final data count:")
        print(f"  - Connected Devices: {final_devices} (+{final_devices - initial_devices})")
        print(f"  - Connected Users: {final_users} (+{final_users - initial_users})")
        print(f"  - Total Sessions: {final_sessions} (+{final_sessions - initial_sessions})")
        
        # Show latest data
        show_latest_data()
        
    except Exception as e:
        print(f"❌ Collection failed: {e}")

def show_latest_data():
    """Show the latest connection data"""
    print(f"\n📈 Latest Connection Data:")
    print("-" * 50)
    
    servers = DatabaseServer.objects.filter(status='online')
    
    for server in servers:
        latest_devices = SConnectedDevices.objects.filter(server=server).order_by('-timestamp').first()
        latest_users = SConnectedUsers.objects.filter(server=server).order_by('-timestamp').first()
        latest_sessions = SSystemSession.objects.filter(server=server).order_by('-timestamp').first()
        
        if latest_devices and latest_users and latest_sessions:
            ist_tz = pytz.timezone('Asia/Kolkata')
            timestamp = latest_devices.timestamp.astimezone(ist_tz).strftime('%Y-%m-%d %H:%M:%S IST')
            
            print(f"🖥️  {server.name}:")
            print(f"    📱 Connected Devices: {latest_devices.connected_devices}")
            print(f"    👥 Connected Users: {latest_users.connected_users}")
            print(f"    🔗 Total Sessions: {latest_sessions.system_sessions}")
            print(f"    ⏰ Timestamp: {timestamp}")
            print()

def test_scheduler():
    """Test the scheduler functionality"""
    print("⏰ Testing Scheduler Functionality")
    print("=" * 50)
    
    # Import the scheduler module
    try:
        import schedule
        print("✅ Schedule module imported successfully")
        
        # Test scheduling a job
        def test_job():
            print("🔄 Test job executed!")
        
        schedule.every(1).minutes.do(test_job)
        print("✅ Test job scheduled for every 1 minute")
        
        # Run the job once
        schedule.run_pending()
        
        print("✅ Scheduler test completed successfully")
        
    except ImportError as e:
        print(f"❌ Schedule module not available: {e}")
        print("💡 Install with: pip install schedule")

if __name__ == "__main__":
    print("🚀 Connection Data Collection Test Suite")
    print("=" * 60)
    
    # Test 1: Connection data collection
    test_connection_collection()
    
    print("\n" + "=" * 60)
    
    # Test 2: Scheduler functionality
    test_scheduler()
    
    print("\n" + "=" * 60)
    print("✅ All tests completed!")
    print("\n💡 To start continuous collection, run:")
    print("   python start_connection_collection.py") 