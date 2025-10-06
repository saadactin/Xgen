#!/usr/bin/env python3
"""
Quick fix to set server status to online for all connectable servers
"""
import os
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from database_monitoring.models import DatabaseServer
from database_monitoring.utils import SQLServerConnector
from django.utils import timezone

def fix_server_status():
    """Fix server status by testing connections and updating status"""
    print("🔧 Quick Server Status Fix")
    print("=" * 40)
    
    servers = DatabaseServer.objects.filter(is_active=True)
    print(f"🔍 Checking {servers.count()} servers...")
    
    online_count = 0
    for server in servers:
        try:
            print(f"\n📡 Testing {server.name}...")
            connector = SQLServerConnector(server)
            success, message = connector.test_connection()
            
            if success:
                server.status = 'online'
                server.last_monitored = timezone.now()
                server.save(update_fields=['status', 'last_monitored'])
                online_count += 1
                print(f"   ✅ ONLINE - Status updated")
            else:
                server.status = 'offline'
                server.last_monitored = timezone.now()
                server.save(update_fields=['status', 'last_monitored'])
                print(f"   ❌ OFFLINE - {message[:50]}...")
                
        except Exception as e:
            server.status = 'error'
            server.last_monitored = timezone.now()
            server.save(update_fields=['status', 'last_monitored'])
            print(f"   💥 ERROR - {str(e)[:50]}...")
    
    print(f"\n📊 Final Status: {online_count}/{servers.count()} servers online")
    print("✅ Server status fix completed!")
    print("\n💡 Now the collect_metrics job will maintain correct status")
    print("   (Servers will stay online even if metric queries fail)")

if __name__ == "__main__":
    fix_server_status() 