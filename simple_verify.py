import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from database_monitoring.models import DatabaseQuery, DatabaseServer, SQLServerMetrics
from django.utils import timezone
from datetime import timedelta

# Check total queries
total_queries = DatabaseQuery.objects.count()
print(f"Total DatabaseQuery records: {total_queries}")

if total_queries > 0:
    # Get server
    server = DatabaseServer.objects.first()
    if server:
        print(f"Server: {server.name}")
        
        # Check recent queries
        recent_queries = DatabaseQuery.objects.filter(
            server=server,
            last_execution__gte=timezone.now() - timedelta(hours=24)
        ).count()
        print(f"Recent queries (24h): {recent_queries}")
        
        # Check recent metrics
        recent_metrics = SQLServerMetrics.objects.filter(
            server=server,
            timestamp__gte=timezone.now() - timedelta(hours=24)
        ).count()
        print(f"Recent metrics (24h): {recent_metrics}")
        
        if recent_queries > 0 and recent_metrics > 0:
            # Check if any queries match peak times
            latest_query = DatabaseQuery.objects.filter(server=server).order_by('-last_execution').first()
            latest_metric = SQLServerMetrics.objects.filter(server=server).order_by('-timestamp').first()
            
            print(f"Latest query: {latest_query.last_execution}")
            print(f"Latest metric: {latest_metric.timestamp}")
            
            # Check time difference
            time_diff = abs((latest_query.last_execution - latest_metric.timestamp).total_seconds() / 60)
            print(f"Time difference: {time_diff:.1f} minutes")
else:
    print("No DatabaseQuery records found!") 