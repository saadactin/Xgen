import os
import django
import json
from datetime import datetime, timedelta

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from database_monitoring.models import DatabaseServer, SQLServerMetrics
from django.utils import timezone
from django.test import Client
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.contrib.contenttypes.models import ContentType

def test_chart_data():
    # Get the test server
    server_id = '681e81fe-6353-49cc-ae36-b7e5e4aabb5f'  # ACTIN_TEST server
    
    # Create test client and login with proper permissions
    client = Client()
    User = get_user_model()
    
    # Create or get admin user with proper permissions
    try:
        user = User.objects.get(username='testadmin')
    except User.DoesNotExist:
        user = User.objects.create_superuser('testadmin', 'admin@test.com', 'testpass')
    
    # Set user as database admin
    user.role = 'database_admin'
    user.save()
    
    # Get the server and assign the user as admin
    server = DatabaseServer.objects.get(id=server_id)
    server.assigned_admins.add(user)
    server.save()
    
    client.login(username='testadmin', password='testpass')
    
    # Get disk monitoring data from API
    print("\nFetching disk monitoring data...")
    response = client.get(f'/database/sqlserver/{server_id}/disk-monitoring/')
    
    if response.status_code == 200:
        data = response.json()
        print("\nAPI Response:")
        print(json.dumps(data, indent=2))
        
        if 'timestamps' in data:
            print(f"\nNumber of data points: {len(data['timestamps'])}")
            if data['timestamps']:
                print(f"Time range: {data['timestamps'][0]} to {data['timestamps'][-1]}")
                
        if 'drives' in data:
            print("\nDrive metrics:")
            for drive in data['drives']:
                metrics = data['metrics'][drive]
                print(f"\nDrive: {drive}")
                if metrics['read_latency_ms']:
                    print(f"Read Latency (ms): {metrics['read_latency_ms'][-1]}")
                if metrics['write_latency_ms']:
                    print(f"Write Latency (ms): {metrics['write_latency_ms'][-1]}")
    else:
        print(f"\nAPI Error: {response.status_code}")
        print(response.content.decode())
    
    # Get metrics from last hour
    print("\nChecking database metrics...")
    end_time = timezone.now()
    start_time = end_time - timedelta(hours=1)
    
    metrics = SQLServerMetrics.objects.filter(
        server_id=server_id,
        timestamp__gte=start_time,
        timestamp__lte=end_time
    ).order_by('timestamp')
    
    print(f"\nFound {metrics.count()} metrics in the last hour")
    for metric in metrics:
        print(f"\nTimestamp: {metric.timestamp}")
        if metric.drive_metrics:
            print(f"Drive Metrics: {json.dumps(metric.drive_metrics, indent=2)}")
        else:
            print("No drive metrics available")

if __name__ == '__main__':
    test_chart_data() 