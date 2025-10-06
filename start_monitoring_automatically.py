#!/usr/bin/env python3
"""
Automatically start monitoring services when Django runs
"""
import os
import django
import threading
import time

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from database_monitoring.models import DatabaseServer
from database_monitoring.utils import SQLServerConnector
from django.utils import timezone

def start_automatic_monitoring():
    """Start automatic monitoring in background thread"""
    print("🚀 Starting automatic monitoring service...")
    
    def monitoring_loop():
        while True:
            try:
                # Get all active servers
                servers = DatabaseServer.objects.filter(is_active=True)
                
                if servers.exists():
                    print(f"🔍 Checking {servers.count()} servers...")
                    
                    online_count = 0
                    for server in servers:
                        try:
                            # Test connection
                            connector = SQLServerConnector(server)
                            success, message = connector.test_connection()
                            
                            if success:
                                if server.status != 'online':
                                    server.status = 'online'
                                    server.last_monitored = timezone.now()
                                    server.save(update_fields=['status', 'last_monitored'])
                                    print(f"✅ {server.name}: ONLINE")
                                online_count += 1
                            else:
                                if server.status != 'offline':
                                    server.status = 'offline'
                                    server.last_monitored = timezone.now()
                                    server.save(update_fields=['status', 'last_monitored'])
                                    print(f"❌ {server.name}: OFFLINE")
                                    
                        except Exception as e:
                            if server.status != 'error':
                                server.status = 'error'
                                server.last_monitored = timezone.now()
                                server.save(update_fields=['status', 'last_monitored'])
                                print(f"💥 {server.name}: ERROR - {e}")
                    
                    print(f"📊 Status check complete: {online_count}/{servers.count()} online")
                
                # Wait 5 minutes before next check
                time.sleep(300)
                
            except Exception as e:
                print(f"❌ Monitoring loop error: {e}")
                time.sleep(60)  # Wait 1 minute before retrying
    
    # Start monitoring in background thread
    monitoring_thread = threading.Thread(target=monitoring_loop, daemon=True)
    monitoring_thread.start()
    print("✅ Automatic monitoring started in background")

if __name__ == "__main__":
    start_automatic_monitoring() 