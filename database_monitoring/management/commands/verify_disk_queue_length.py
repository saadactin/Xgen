from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import timedelta
from database_monitoring.models import SQLServerMetricHistory, DatabaseServer

class Command(BaseCommand):
    help = 'Verify O/S Disk Queue Length chart values against actual database values'

    def handle(self, *args, **options):
        self.stdout.write("=" * 70)
        self.stdout.write("O/S Disk Queue Length Verification")
        self.stdout.write("=" * 70)
        
        # Get the latest server
        servers = DatabaseServer.objects.filter(status='online')
        if not servers.exists():
            self.stdout.write("❌ No online servers found")
            return
        
        server = servers.first()
        self.stdout.write(f"📊 Checking server: {server.name}")
        self.stdout.write("")
        
        # Get last 5 records
        time_threshold = timezone.now() - timedelta(hours=24)
        records = SQLServerMetricHistory.objects.filter(
            server=server,
            timestamp__gte=time_threshold
        ).order_by('-timestamp')[:5]
        
        if not records.exists():
            self.stdout.write("❌ No recent records found")
            return
        
        self.stdout.write("Recent O/S Disk Queue Length Values:")
        self.stdout.write("-" * 50)
        self.stdout.write(f"{'Timestamp':<25} {'DB Value':<15} {'Chart Value':<15} {'Status'}")
        self.stdout.write("-" * 50)
        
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
            self.stdout.write(f"{timestamp_str:<25} {db_disk_queue_length:<15.3f} {chart_disk_queue_length:<15.3f} {status}")
        
        self.stdout.write("")
        self.stdout.write("Raw Metrics Analysis:")
        self.stdout.write("-" * 30)
        
        latest_record = records.first()
        latest_metrics = latest_record.metrics
        
        self.stdout.write(f"Latest record timestamp: {latest_record.timestamp}")
        self.stdout.write(f"Raw disk_queue_length: {latest_metrics.get('disk_queue_length', 0.0)}")
        self.stdout.write("")
        
        # Show drive-specific queue lengths
        drive_data = latest_metrics.get('drive_metrics', {})
        if drive_data:
            self.stdout.write("Per-drive queue lengths:")
            total_calculated = 0
            for drive, drive_metrics_data in drive_data.items():
                queue_len = float(drive_metrics_data.get('queue_length', 0.0))
                total_calculated += queue_len
                self.stdout.write(f"  Drive {drive}: {queue_len:.3f}")
            self.stdout.write(f"  Total calculated: {total_calculated:.3f}")
        else:
            self.stdout.write("❌ No drive metrics found")
        
        self.stdout.write("")
        self.stdout.write("SQL Query to verify disk queue length:")
        self.stdout.write("-" * 40)
        self.stdout.write("""
        SELECT 
            instance_name AS drive,
            CAST(cntr_value AS DECIMAL(18,2)) AS queue_length
        FROM sys.dm_os_performance_counters
        WHERE counter_name = 'Avg. Disk Queue Length'
        AND object_name LIKE '%LogicalDisk%'
        """)
        
        self.stdout.write("")
        self.stdout.write("Alternative query for total disk queue length:")
        self.stdout.write("-" * 45)
        self.stdout.write("""
        SELECT ISNULL(AVG(io_stall / NULLIF(num_of_reads + num_of_writes, 0)), 0) as disk_queue_length
        FROM sys.dm_io_virtual_file_stats(NULL, NULL)
        """) 