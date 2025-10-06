import os
import django
import json
from datetime import datetime, timedelta

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from database_monitoring.models import SQLServerMetrics, DatabaseServer
from django.utils import timezone

def test_disk_metrics():
    # Get the test server
    server_id = '681e81fe-6353-49cc-ae36-b7e5e4aabb5f'  # ACTIN_TEST server
    try:
        server = DatabaseServer.objects.get(id=server_id)
        print(f"\nTesting disk metrics for server: {server.name}")
        
        # Get the most recent metrics
        metrics = SQLServerMetrics.objects.filter(
            server=server
        ).order_by('-timestamp').first()
        
        if not metrics:
            print("No metrics found for this server")
            return
            
        print(f"\nMetrics collected at: {metrics.timestamp}")
        print("\nDrive Metrics:")
        if not metrics.drive_metrics:
            print("No drive metrics found!")
        else:
            print(json.dumps(metrics.drive_metrics, indent=2))
            
        # Get historical metrics
        time_threshold = timezone.now() - timedelta(hours=1)
        historical_metrics = SQLServerMetrics.objects.filter(
            server=server,
            timestamp__gte=time_threshold
        ).order_by('-timestamp')
        
        print(f"\nFound {historical_metrics.count()} metrics records in the last hour")
        
        # Check a few recent records for drive metrics
        print("\nSampling last 5 records:")
        for metric in historical_metrics[:5]:
            print(f"\nTimestamp: {metric.timestamp}")
            print(f"Drive metrics: {bool(metric.drive_metrics)}")
            if metric.drive_metrics:
                print(f"Number of drives: {len(metric.drive_metrics)}")
                print(f"Drive letters: {list(metric.drive_metrics.keys())}")

if __name__ == '__main__':
    test_disk_metrics() 