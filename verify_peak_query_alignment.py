import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from database_monitoring.models import DatabaseServer, SQLServerMetrics, DatabaseQuery
from django.utils import timezone
from datetime import timedelta
import numpy as np

def verify_peak_query_alignment():
    print("🔍 Verifying queries for each peak period (±4 hours)...")
    server = DatabaseServer.objects.first()
    print(f"Server: {server.name}")

    # Get recent metrics and find peak periods
    recent_metrics = SQLServerMetrics.objects.filter(
        server=server,
        timestamp__gte=timezone.now() - timedelta(hours=24)
    ).order_by('timestamp')
    metrics_list = list(recent_metrics)
    cpu_values = [m.cpu_usage_percent for m in metrics_list if m.cpu_usage_percent is not None]
    memory_values = [m.memory_percentage_used for m in metrics_list if m.memory_percentage_used is not None]
    cpu_threshold = max(np.percentile(cpu_values, 25) if cpu_values else 20, 20)
    memory_threshold = max(np.percentile(memory_values, 60) if memory_values else 80, 80)
    # Find peak periods
    peak_periods = []
    for metric in metrics_list:
        is_peak = False
        peak_types = []
        if metric.cpu_usage_percent and metric.cpu_usage_percent > cpu_threshold:
            is_peak = True
            peak_types.append('CPU')
        if metric.memory_percentage_used and metric.memory_percentage_used > memory_threshold:
            is_peak = True
            peak_types.append('Memory')
        if is_peak:
            peak_periods.append({
                'timestamp': metric.timestamp,
                'cpu_usage': metric.cpu_usage_percent,
                'memory_usage': metric.memory_percentage_used,
                'peak_types': peak_types
            })
    print(f"Found {len(peak_periods)} peak periods. Checking top 5...")
    for i, peak in enumerate(peak_periods[:5]):
        peak_time = peak['timestamp']
        print(f"\nPeak #{i+1} at {peak_time} (CPU: {peak['cpu_usage']}%, Mem: {peak['memory_usage']}%) Types: {peak['peak_types']}")
        window_start = peak_time - timedelta(hours=4)
        window_end = peak_time + timedelta(hours=4)
        queries = DatabaseQuery.objects.filter(
            server=server,
            last_execution__gte=window_start,
            last_execution__lte=window_end
        ).order_by('last_execution')
        print(f"  Queries in ±4h window: {queries.count()}")
        for q in queries:
            print(f"    - {q.last_execution} | {q.avg_duration_ms}ms | {q.query_text[:80].replace('\n',' ')}...")
    print("\n✅ Done.")

if __name__ == "__main__":
    verify_peak_query_alignment() 