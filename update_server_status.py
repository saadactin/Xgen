#!/usr/bin/env python
"""
Quick script to update server status immediately
"""
import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from django.utils import timezone
from django.db import transaction
from database_monitoring.models import DatabaseServer
from database_monitoring.monitoring_service import DatabaseMonitoringService

def update_server_status():
    """Update status of all servers immediately"""
    print("🔄 Updating server status...")
    
    monitoring_service = DatabaseMonitoringService()
    servers = DatabaseServer.objects.filter(is_active=True)
    
    print(f"🔍 Checking {servers.count()} server(s)...")
    
    online_count = 0
    for server in servers:
        try:
            # Test connection
            is_online = monitoring_service.test_server_connection(server)
            
            # Update status
            with transaction.atomic():
                if is_online:
                    server.status = 'online'
                    server.last_online = timezone.now()
                    online_count += 1
                    print(f"   ✅ {server.name}: ONLINE")
                else:
                    server.status = 'offline'
                    print(f"   ❌ {server.name}: OFFLINE")
                server.save()
                
        except Exception as e:
            print(f"   ⚠️ {server.name}: ERROR - {str(e)}")
            with transaction.atomic():
                server.status = 'error'
                server.save()
    
    print(f"📈 Status Summary: {online_count}/{servers.count()} online")
    print("✅ Server status update completed!")

if __name__ == "__main__":
    update_server_status() 