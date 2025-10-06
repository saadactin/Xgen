#!/usr/bin/env python3
"""
Check data synchronization across connection tables
"""

import os
import sys
import django
import pytz

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from database_monitoring.models import SConnectedDevices, SConnectedUsers, SSystemSession, SUserSession, DatabaseServer

def check_data_synchronization():
    """Check if data is synchronized across connection tables"""
    print("🔍 Checking Data Synchronization Across Connection Tables")
    print("=" * 70)
    
    ist_tz = pytz.timezone('Asia/Kolkata')
    server_id = '1864b221-1ade-400f-90c6-68c5b7527528'
    
    # Get recent records from each table
    devices = list(SConnectedDevices.objects.filter(server_id=server_id).order_by('-timestamp')[:10])
    users = list(SConnectedUsers.objects.filter(server_id=server_id).order_by('-timestamp')[:10])
    sessions = list(SSystemSession.objects.filter(server_id=server_id).order_by('-timestamp')[:10])
    user_sessions = list(SUserSession.objects.filter(server_id=server_id).order_by('-timestamp')[:10])
    
    print(f"📊 Recent Records Count:")
    print(f"  - Devices: {len(devices)}")
    print(f"  - Users: {len(users)}")
    print(f"  - System Sessions: {len(sessions)}")
    print(f"  - User Sessions: {len(user_sessions)}")
    print()
    
    # Check for zero values
    zero_devices = sum(1 for d in devices if d.connected_devices == 0)
    zero_users = sum(1 for u in users if u.connected_users == 0)
    zero_sessions = sum(1 for s in sessions if s.system_sessions == 0)
    
    print(f"⚠️  Zero Values Found:")
    print(f"  - Devices with 0: {zero_devices}")
    print(f"  - Users with 0: {zero_users}")
    print(f"  - Sessions with 0: {zero_sessions}")
    print()
    
    # Show recent data points
    print("📈 Recent Data Points:")
    print("-" * 50)
    
    # Get all unique timestamps
    all_timestamps = set()
    for device in devices:
        all_timestamps.add(device.timestamp)
    for user in users:
        all_timestamps.add(user.timestamp)
    for session in sessions:
        all_timestamps.add(session.timestamp)
    
    # Sort timestamps
    sorted_timestamps = sorted(all_timestamps, reverse=True)[:10]
    
    for timestamp in sorted_timestamps:
        ist_time = timestamp.astimezone(ist_tz).strftime('%H:%M:%S')
        
        device_record = next((d for d in devices if d.timestamp == timestamp), None)
        user_record = next((u for u in users if u.timestamp == timestamp), None)
        session_record = next((s for s in sessions if s.timestamp == timestamp), None)
        user_session_record = next((us for us in user_sessions if us.timestamp == timestamp), None)
        
        device_val = device_record.connected_devices if device_record else 'N/A'
        user_val = user_record.connected_users if user_record else 'N/A'
        session_val = session_record.system_sessions if session_record else 'N/A'
        user_session_val = user_session_record.user_sessions if user_session_record else 'N/A'
        
        print(f"  {ist_time} - Devices: {device_val}, Users: {user_val}, Sessions: {session_val}, UserSessions: {user_session_val}")
    
    print()
    
    # Check for missing data points
    print("🔍 Missing Data Points Analysis:")
    print("-" * 50)
    
    device_timestamps = set(d.timestamp for d in devices)
    user_timestamps = set(u.timestamp for u in users)
    session_timestamps = set(s.timestamp for s in sessions)
    
    print(f"  - Device timestamps: {len(device_timestamps)}")
    print(f"  - User timestamps: {len(user_timestamps)}")
    print(f"  - Session timestamps: {len(session_timestamps)}")
    
    # Find timestamps that exist in one table but not others
    only_devices = device_timestamps - user_timestamps - session_timestamps
    only_users = user_timestamps - device_timestamps - session_timestamps
    only_sessions = session_timestamps - device_timestamps - user_timestamps
    
    print(f"  - Only in devices: {len(only_devices)}")
    print(f"  - Only in users: {len(only_users)}")
    print(f"  - Only in sessions: {len(only_sessions)}")
    
    if only_devices or only_users or only_sessions:
        print("\n⚠️  Data synchronization issues detected!")
        print("   This explains why some chart points show zero values.")
    else:
        print("\n✅ Data appears to be synchronized across tables.")

if __name__ == "__main__":
    check_data_synchronization() 