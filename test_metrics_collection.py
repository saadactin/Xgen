import os
import django
import json
from datetime import datetime

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from database_monitoring.models import DatabaseServer, SQLServerMetrics
from database_monitoring.utils import SQLServerConnector

def test_metrics_collection():
    # Get the test server
    server_id = '681e81fe-6353-49cc-ae36-b7e5e4aabb5f'  # ACTIN_TEST server
    try:
        server = DatabaseServer.objects.get(id=server_id)
        print(f"\nTesting metrics collection for server: {server.name}")
        
        # Create connector
        connector = SQLServerConnector(server)
        
        # Collect metrics
        print("\nCollecting metrics...")
        metrics = connector.collect_metrics()
        
        print("\nMetrics collected successfully!")
        print(f"Timestamp: {metrics.timestamp}")
        print("\nDrive Metrics:")
        print(json.dumps(metrics.drive_metrics, indent=2))
        
        # Get the last few metrics records
        print("\nLast 5 metrics records:")
        recent_metrics = SQLServerMetrics.objects.filter(
            server=server
        ).order_by('-timestamp')[:5]
        
        for metric in recent_metrics:
            print(f"\nTimestamp: {metric.timestamp}")
            print("Drive Metrics:")
            print(json.dumps(metric.drive_metrics, indent=2))
        
    except Exception as e:
        print(f"Error: {str(e)}")

if __name__ == '__main__':
    test_metrics_collection() 