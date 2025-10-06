#!/usr/bin/env python
import os
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from database_monitoring.models import DatabaseServer, SQLServerMetrics
from database_monitoring.utils import SQLServerConnector
from datetime import datetime, timedelta

def clear_old_lock_data():
    """Clear old incorrect lock contention data and collect fresh metrics"""
    print("🧹 Clearing Old Lock Contention Data")
    print("="*50)
    
    try:
        # Get all metrics with high lock_waits_per_sec (over 50 is suspicious)
        bad_metrics = SQLServerMetrics.objects.filter(lock_waits_per_sec__gt=50)
        bad_count = bad_metrics.count()
        
        print(f"📊 Found {bad_count} metrics with suspicious lock values (>50)")
        
        if bad_count > 0:
            # Show sample of bad values
            sample_metrics = bad_metrics[:5]
            print("\n🔍 Sample of suspicious lock values:")
            for metric in sample_metrics:
                print(f"   Server: {metric.server.name}, Lock waits: {metric.lock_waits_per_sec}, Time: {metric.timestamp}")
        
            # Ask for confirmation
            response = input(f"\n❓ Delete {bad_count} metrics with suspicious lock values? (y/N): ")
            
            if response.lower() == 'y':
                deleted_count = bad_metrics.delete()[0]
                print(f"✅ Deleted {deleted_count} suspicious metrics")
            else:
                print("❌ Operation cancelled")
        else:
            print("✅ No suspicious lock data found")
        
        # Collect fresh metrics for all SQL Server instances
        print("\n🔄 Collecting fresh metrics with corrected lock contention calculation...")
        
        sql_servers = DatabaseServer.objects.filter(database_type__name='sqlserver')
        for server in sql_servers:
            try:
                print(f"📊 Collecting metrics for: {server.name}")
                connector = SQLServerConnector(server)
                metrics = connector.collect_metrics()
                
                if metrics:
                    print(f"   ✅ Lock waits: {metrics.get('lock_waits_per_sec', 'N/A')} (now showing blocked sessions)")
                else:
                    print(f"   ❌ Failed to collect metrics")
                    
            except Exception as e:
                print(f"   ❌ Error collecting metrics for {server.name}: {e}")
        
        print("\n🎉 Lock contention data cleanup completed!")
        print("💡 The dashboard should now show accurate lock contention values")
        
    except Exception as e:
        print(f"❌ Error during cleanup: {e}")

if __name__ == '__main__':
    clear_old_lock_data() 