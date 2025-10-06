#!/usr/bin/env python3
"""
Memory Collection Fix Script
Run this to fix memory collection issues
"""

import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from database_monitoring.management.commands.collect_sqlserver_metrics import Command
from database_monitoring.models import DatabaseServer

def fix_memory_collection():
    """Fix memory collection for all servers"""
    
    print("Running Memory Collection Fix...")
    
    # Get all active servers
    servers = DatabaseServer.objects.filter(is_active=True)
    
    for server in servers:
        print(f"\nFixing {server.name}...")
        
        try:
            # Run collection command for this server
            cmd = Command()
            cmd.handle(server_id=str(server.id))
            print(f"  Collection completed for {server.name}")
            
        except Exception as e:
            print(f"  Error collecting for {server.name}: {str(e)}")

if __name__ == "__main__":
    fix_memory_collection()
