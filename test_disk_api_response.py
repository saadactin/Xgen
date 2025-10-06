#!/usr/bin/env python3
"""
Test script to check what the disk monitoring API is actually returning
"""

import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from database_monitoring.models import DatabaseServer, SQLServerMetricHistory, SQLDriveIOStats
from datetime import datetime, timedelta
import pytz
from django.utils import timezone

def test_disk_api_response():
    """Test what the disk monitoring API is actually returning"""
    ist_tz = pytz.timezone('Asia/Kolkata')
    current_time = datetime.now(ist_tz).strftime('%Y-%m-%d %H:%M:%S IST')
    
    print(f"🧪 Testing Disk Monitoring API Response")
    print("=" * 50)
    print(f"🕐 Current Time: {current_time}")
    print()
    
    try:
        # Get the latest data for each server
        servers = DatabaseServer.objects.filter(status='online')
        
        for server in servers:
            print(f"\n🖥️  {server.name}:")
            
            # Simulate the exact API logic
            time_threshold = timezone.now() - timezone.timedelta(hours=1)
            
            # Get historical data from SQLServerMetricHistory for page reads/writes
            history_records = SQLServerMetricHistory.objects.filter(
                server=server,
                timestamp__gte=time_threshold
            ).order_by('timestamp')
            
            # Get drive I/O data from SQLDriveIOStats for latency and I/O stats
            drive_io_records = SQLDriveIOStats.objects.filter(
                server=server,
                collected_at__gte=time_threshold
            ).order_by('collected_at')
            
            history_count = history_records.count()
            drive_io_count = drive_io_records.count()
            print(f"  📊 Found {history_count} history records and {drive_io_count} drive I/O records")
            
            # Create a mapping of history data by timestamp for interpolation
            history_data_map = {}
            for record in history_records:
                timestamp_key = timezone.localtime(record.timestamp).isoformat()
                metrics = record.metrics
                history_data_map[timestamp_key] = {
                    'page_reads': metrics.get('page_reads_per_sec', 0),
                    'page_writes': metrics.get('page_writes_per_sec', 0),
                    'avg_io_wait_sec_per_file': metrics.get('avg_io_wait_sec_per_file', 0),
                    'avg_read_io_wait_sec': metrics.get('avg_read_io_wait_sec', 0),
                    'avg_write_io_wait_sec': metrics.get('avg_write_io_wait_sec', 0)
                }
            
            # Get the most recent history record for I/O wait fallback
            latest_history_record = history_records.order_by('-timestamp').first()
            latest_io_wait_data = None
            if latest_history_record:
                latest_io_wait_data = latest_history_record.metrics
            
            # Use individual drive I/O records instead of grouping by timestamp
            sorted_drive_records = sorted(drive_io_records, key=lambda x: x.collected_at)
            
            print(f"  📊 Latest History Record: {latest_history_record.timestamp.astimezone(ist_tz).strftime('%H:%M:%S IST') if latest_history_record else 'None'}")
            print(f"  📊 Latest Drive I/O Record: {sorted_drive_records[-1].collected_at.astimezone(ist_tz).strftime('%H:%M:%S IST') if sorted_drive_records else 'None'}")
            
            # Test the last few records
            print(f"  🔄 Testing Last 3 Records:")
            for i, record in enumerate(sorted_drive_records[-3:]):
                timestamp_key = record.collected_at.isoformat()
                ist_tz = pytz.timezone('Asia/Kolkata')
                display_time = record.collected_at.astimezone(ist_tz).strftime('%H:%M:%S IST')
                
                # Check what I/O wait value would be returned
                if timestamp_key in history_data_map:
                    history_data = history_data_map[timestamp_key]
                    io_wait_value = history_data.get('avg_io_wait_sec_per_file', 0)
                    source = "exact match"
                elif latest_io_wait_data:
                    io_wait_value = latest_io_wait_data.get('avg_io_wait_sec_per_file', 0)
                    source = "latest history"
                else:
                    io_wait_value = record.total_io_stall_ms / 1000
                    source = "drive I/O fallback"
                
                print(f"     {i+1}. {display_time}: {io_wait_value:.1f}s ({source})")
            
            # Check the actual latest I/O wait value that should be displayed
            if latest_io_wait_data:
                latest_io_wait = latest_io_wait_data.get('avg_io_wait_sec_per_file', 0)
                print(f"  🎯 Latest I/O Wait Value: {latest_io_wait:.1f}s")
                print(f"  🎯 Should be displayed at: {latest_history_record.timestamp.astimezone(ist_tz).strftime('%H:%M:%S IST')}")
        
        print(f"\n✅ Disk API response test completed successfully!")
        
    except Exception as e:
        print(f"❌ Error during testing: {e}")

if __name__ == "__main__":
    test_disk_api_response() 