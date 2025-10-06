import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from database_monitoring.models import DatabaseQuery, DatabaseServer, SQLServerMetrics
from django.utils import timezone
from datetime import timedelta
import numpy as np

def debug_peak_analysis():
    print("🔍 Debugging Peak Analysis...")
    
    # Get server
    server = DatabaseServer.objects.first()
    print(f"Server: {server.name}")
    
    # Get recent metrics and find peak periods
    recent_metrics = SQLServerMetrics.objects.filter(
        server=server,
        timestamp__gte=timezone.now() - timedelta(hours=24)
    ).order_by('timestamp')
    
    metrics_list = list(recent_metrics)
    print(f"Recent metrics: {len(metrics_list)}")
    
    # Calculate thresholds
    cpu_values = [m.cpu_usage_percent for m in metrics_list if m.cpu_usage_percent is not None]
    memory_values = [m.memory_percentage_used for m in metrics_list if m.memory_percentage_used is not None]
    
    cpu_threshold = max(np.percentile(cpu_values, 25) if cpu_values else 20, 20)
    memory_threshold = max(np.percentile(memory_values, 60) if memory_values else 80, 80)
    
    print(f"Thresholds: CPU > {cpu_threshold:.1f}%, Memory > {memory_threshold:.1f}%")
    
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
    
    print(f"Peak periods found: {len(peak_periods)}")
    
    # Test the first 3 peak periods
    for i, peak in enumerate(peak_periods[:3]):
        peak_time = peak['timestamp']
        print(f"\n🔍 Testing Peak {i+1}: {peak_time}")
        print(f"   CPU: {peak['cpu_usage']}%, Memory: {peak['memory_usage']}%, Types: {peak['peak_types']}")
        
        # Test 30-minute window
        window_start = peak_time - timedelta(minutes=15)
        window_end = peak_time + timedelta(minutes=15)
        
        queries_30min = DatabaseQuery.objects.filter(
            server=server,
            last_execution__gte=window_start,
            last_execution__lte=window_end
        )
        
        print(f"   30-min window queries: {queries_30min.count()}")
        
        if queries_30min.count() > 0:
            # Show sample queries
            for j, query in enumerate(queries_30min[:2]):
                print(f"     Query {j+1}: {query.last_execution} - Duration: {query.avg_duration_ms}ms")
                print(f"       Text: {query.query_text[:80]}...")
        
        # Test 2-hour window
        broader_start = peak_time - timedelta(hours=2)
        broader_end = peak_time + timedelta(hours=2)
        
        queries_2hour = DatabaseQuery.objects.filter(
            server=server,
            last_execution__gte=broader_start,
            last_execution__lte=broader_end
        )
        
        print(f"   2-hour window queries: {queries_2hour.count()}")
        
        if queries_2hour.count() > 0:
            # Show sample queries
            for j, query in enumerate(queries_2hour[:2]):
                print(f"     Query {j+1}: {query.last_execution} - Duration: {query.avg_duration_ms}ms")
                print(f"       Text: {query.query_text[:80]}...")
    
    print(f"\n✅ Debug completed!")

if __name__ == "__main__":
    debug_peak_analysis() 