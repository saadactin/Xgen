#!/usr/bin/env python
"""
Verify that memory values are being stored and retrieved correctly
"""
import os
import sys
import django

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from database_monitoring.models import DatabaseServer, SQLServerMetrics

def verify_memory_values():
    """Verify memory values in the database"""
    try:
        # Get the latest metrics for the first SQL Server
        server = DatabaseServer.objects.filter(
            database_type__name='sqlserver'
        ).first()
        
        if not server:
            print("❌ No SQL Server found")
            return False
        
        print(f"🔍 Checking server: {server.name}")
        
        metrics_count = SQLServerMetrics.objects.filter(server=server).count()
        print(f"   Total metrics records: {metrics_count}")
        
        if metrics_count == 0:
            print("❌ No metrics found - need to collect metrics first")
            return False
        
        latest_metrics = SQLServerMetrics.objects.filter(
            server=server
        ).order_by('-timestamp').first()
        
        print(f"   Latest metrics timestamp: {latest_metrics.timestamp}")
        
        print(f"\n📊 Memory values:")
        print(f"   Total Memory: {latest_metrics.total_memory_mb:.0f} MB")
        print(f"   Available Memory: {latest_metrics.available_physical_memory_mb:.0f} MB")
        print(f"   Used Memory: {latest_metrics.total_memory_mb - latest_metrics.available_physical_memory_mb:.0f} MB")
        print(f"   Memory % Used: {latest_metrics.memory_percentage_used:.1f}%")
        print(f"   SQL Server Memory: {latest_metrics.memory_usage_mb:.0f} MB")
        
        # Verify the calculation
        calculated_used = latest_metrics.total_memory_mb - latest_metrics.available_physical_memory_mb
        calculated_percent = (calculated_used / latest_metrics.total_memory_mb) * 100
        
        print(f"\n📊 Verification:")
        print(f"   Calculated Used: {calculated_used:.0f} MB")
        print(f"   Calculated %: {calculated_percent:.1f}%")
        print(f"   Stored %: {latest_metrics.memory_percentage_used:.1f}%")
        
        if abs(calculated_percent - latest_metrics.memory_percentage_used) < 1:
            print("✅ Memory values are correct!")
            return True
        else:
            print("❌ Memory percentage mismatch")
            return False
            
    except Exception as e:
        print(f"❌ Error: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    print("🧪 Verifying Memory Values")
    print("=" * 50)
    
    success = verify_memory_values()
    
    if success:
        print("\n✅ Memory values verification PASSED")
        print("   The OS memory values are now correctly stored and retrieved")
    else:
        print("\n❌ Memory values verification FAILED")
    
    print("=" * 50) 