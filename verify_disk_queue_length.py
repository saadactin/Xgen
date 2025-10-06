#!/usr/bin/env python
"""
Script to verify O/S Disk Queue Length chart values against actual database values
"""

import os
import sys
import django
from datetime import datetime, timedelta

# Add the project directory to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from database_monitoring.models import SQLServerMetricHistory, DatabaseServer
from django.utils import timezone

def verify_disk_queue_length():
    """Verify disk queue length values"""
    
    print("=" * 70)
    print("O/S Disk Queue Length Verification")
    print("=" * 70)
    
    # Get the latest server
    servers = DatabaseServer.objects.filter(status='online')
    if not servers.exists():
        print("❌ No online servers found")
        return
    
    server = servers.first()
    print(f"📊 Checking server: {server.name}")
    print()
    
    # Get last 5 records
    time_threshold = timezone.now() - timedelta(hours=24)
    records = SQLServerMetricHistory.objects.filter(
        server=server,
        timestamp__gte=time_threshold
    ).order_by('-timestamp')[:5]
    
    if not records.exists():
        print("❌ No recent records found")
        return
    
    print("Recent O/S Disk Queue Length Values:")
    print("-" * 50)
    print(f"{'Timestamp':<25} {'DB Value':<15} {'Chart Value':<15} {'Status'}")
    print("-" * 50)
    
    for record in records:
        metrics = record.metrics
        
        # Get disk queue length from database
        db_disk_queue_length = float(metrics.get('disk_queue_length', 0.0))
        
        # Calculate chart value (same logic as in disk_monitoring_api)
        total_queue_length = 0
        drive_data = metrics.get('drive_metrics', {})
        
        for drive, drive_metrics_data in drive_data.items():
            queue_len = float(drive_metrics_data.get('queue_length', 0.0))
            total_queue_length += queue_len
        
        chart_disk_queue_length = total_queue_length
        
        # Check if values match
        status = "✅ Match" if abs(db_disk_queue_length - chart_disk_queue_length) < 0.01 else "❌ Mismatch"
        
        timestamp_str = record.timestamp.strftime('%Y-%m-%d %H:%M:%S')
        print(f"{timestamp_str:<25} {db_disk_queue_length:<15.3f} {chart_disk_queue_length:<15.3f} {status}")
    
    print()
    print("Raw Metrics Analysis:")
    print("-" * 30)
    
    latest_record = records.first()
    latest_metrics = latest_record.metrics
    
    print(f"Latest record timestamp: {latest_record.timestamp}")
    print(f"Raw disk_queue_length: {latest_metrics.get('disk_queue_length', 0.0)}")
    print()
    
    # Show drive-specific queue lengths
    drive_data = latest_metrics.get('drive_metrics', {})
    if drive_data:
        print("Per-drive queue lengths:")
        total_calculated = 0
        for drive, drive_metrics_data in drive_data.items():
            queue_len = float(drive_metrics_data.get('queue_length', 0.0))
            total_calculated += queue_len
            print(f"  Drive {drive}: {queue_len:.3f}")
        print(f"  Total calculated: {total_calculated:.3f}")
    else:
        print("❌ No drive metrics found")
    
    print()
    print("SQL Query to verify disk queue length:")
    print("-" * 40)
    print("""
    SELECT 
        instance_name AS drive,
        CAST(cntr_value AS DECIMAL(18,2)) AS queue_length
    FROM sys.dm_os_performance_counters
    WHERE counter_name = 'Avg. Disk Queue Length'
    AND object_name LIKE '%LogicalDisk%'
    """)
    
    print()
    print("Alternative query for total disk queue length:")
    print("-" * 45)
    print("""
    SELECT ISNULL(AVG(io_stall / NULLIF(num_of_reads + num_of_writes, 0)), 0) as disk_queue_length
    FROM sys.dm_io_virtual_file_stats(NULL, NULL)
    """)

if __name__ == "__main__":
    verify_disk_queue_length() 