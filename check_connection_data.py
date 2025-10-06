#!/usr/bin/env python3
"""
Check current connection data
"""

import os
import sys
import django
import pytz

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from database_monitoring.models import SConnectedDevices, SConnectedUsers, SSystemSession, DatabaseServer

def check_current_data():
    """Check current connection data"""
    print("📊 Current Connection Data")
    print("=" * 50)
    
    ist_tz = pytz.timezone('Asia/Kolkata')
    
    # Get latest data for each server
    servers = DatabaseServer.objects.filter(status='online')
    
    for server in servers:
        print(f"\n🖥️  Server: {server.name}")
        print("-" * 30)
        
        latest_devices = SConnectedDevices.objects.filter(server=server).order_by('-timestamp').first()
        latest_users = SConnectedUsers.objects.filter(server=server).order_by('-timestamp').first()
        latest_sessions = SSystemSession.objects.filter(server=server).order_by('-timestamp').first()
        
        if latest_devices:
            timestamp = latest_devices.timestamp.astimezone(ist_tz).strftime('%Y-%m-%d %H:%M:%S IST')
            print(f"📱 Connected Devices: {latest_devices.connected_devices}")
            print(f"👥 Connected Users: {latest_users.connected_users if latest_users else 'N/A'}")
            print(f"🔗 Total Sessions: {latest_sessions.system_sessions if latest_sessions else 'N/A'}")
            print(f"⏰ Last Updated: {timestamp}")
        else:
            print("❌ No data available")
    
    # Show total records
    print(f"\n📈 Total Records:")
    print(f"  - Connected Devices: {SConnectedDevices.objects.count()}")
    print(f"  - Connected Users: {SConnectedUsers.objects.count()}")
    print(f"  - Total Sessions: {SSystemSession.objects.count()}")

if __name__ == "__main__":
    check_current_data() 