#!/usr/bin/env python3
"""
Fix Monitoring Status Script
Checks and fixes server monitoring status issues
"""
import os
import django
import time

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from database_monitoring.models import DatabaseServer
from database_monitoring.utils import SQLServerConnector
from database_monitoring.monitoring_service import monitoring_service
from django.utils import timezone

def check_and_fix_monitoring_status():
    """Check and fix monitoring status for all servers"""
    
    print("🔍 Checking Monitoring Status")
    print("=" * 50)
    
    servers = DatabaseServer.objects.filter(is_active=True)
    
    if not servers.exists():
        print("❌ No active servers found")
        return
    
    print(f"📊 Found {servers.count()} active servers")
    print()
    
    for server in servers:
        print(f"🔍 Checking {server.name}...")
        print(f"   Current Status: {server.status}")
        print(f"   Last Monitored: {server.last_monitored}")
        
        # Test connection
        try:
            connector = SQLServerConnector(server)
            success, message = connector.test_connection()
            
            if success:
                print(f"   ✅ Connection Test: SUCCESS")
                print(f"   📝 Message: {message[:100]}...")
                
                # Update status if needed
                if server.status != 'online':
                    server.status = 'online'
                    server.last_monitored = timezone.now()
                    server.save(update_fields=['status', 'last_monitored'])
                    print(f"   🔄 Status Updated: {server.status}")
                else:
                    print(f"   ✅ Status Already Correct: {server.status}")
                    
            else:
                print(f"   ❌ Connection Test: FAILED")
                print(f"   📝 Error: {message}")
                
                # Update status if needed
                if server.status != 'offline':
                    server.status = 'offline'
                    server.last_monitored = timezone.now()
                    server.save(update_fields=['status', 'last_monitored'])
                    print(f"   🔄 Status Updated: {server.status}")
                    
        except Exception as e:
            print(f"   💥 Connection Test: ERROR")
            print(f"   📝 Exception: {str(e)}")
            
            # Update status if needed
            if server.status != 'error':
                server.status = 'error'
                server.last_monitored = timezone.now()
                server.save(update_fields=['status', 'last_monitored'])
                print(f"   🔄 Status Updated: {server.status}")
        
        print()
    
    # Start monitoring service if not running
    print("🚀 Checking Monitoring Service...")
    if not monitoring_service.is_running:
        print("   📡 Starting monitoring service...")
        monitoring_service.start()
        print("   ✅ Monitoring service started")
    else:
        print("   ✅ Monitoring service already running")
    
    print()
    print("📊 Final Status Summary:")
    print("-" * 30)
    
    for server in servers:
        status_icon = "🟢" if server.status == 'online' else "🔴" if server.status == 'offline' else "🟡"
        print(f"{status_icon} {server.name}: {server.status}")
    
    print()
    print("✅ Monitoring status check completed!")

if __name__ == "__main__":
    check_and_fix_monitoring_status() 