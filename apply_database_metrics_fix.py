
#!/usr/bin/env python3
"""
Apply Database Metrics Collection Fix
"""

import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from database_monitoring.models import DatabaseServer, DatabaseInstance
from database_monitoring.utils import SQLServerConnector

def apply_database_metrics_fix():
    """Apply the database metrics collection fix"""
    
    print("Applying Database Metrics Collection Fix...")
    
    # Get all active servers
    servers = DatabaseServer.objects.filter(is_active=True)
    
    for server in servers:
        print(f"\nProcessing {server.name}...")
        
        # Get database instances for this server
        databases = DatabaseInstance.objects.filter(server=server)
        
        if not databases.exists():
            print(f"  No database instances found for {server.name}")
            continue
        
        print(f"  Found {databases.count()} database instances")
        
        # Collect database-specific metrics for each database
        connector = SQLServerConnector(server)
        collected_count = 0
        
        for database in databases:
            try:
                print(f"    Collecting metrics for database: {database.name}")
                db_metrics = connector.collect_database_specific_metrics(database)
                
                if db_metrics:
                    collected_count += 1
                    print(f"      ✅ Successfully collected metrics for {database.name}")
                else:
                    print(f"      ❌ Failed to collect metrics for {database.name}")
            except Exception as e:
                print(f"      ❌ Error collecting metrics for {database.name}: {str(e)}")
        
        print(f"  Collected metrics for {collected_count}/{databases.count()} databases")

if __name__ == "__main__":
    apply_database_metrics_fix()
