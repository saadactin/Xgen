#!/usr/bin/env python
import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from database_monitoring.models import DatabaseServer, SQLServerMetrics, DatabaseQuery
from django.utils import timezone
from datetime import timedelta
import numpy as np

def verify_query_data():
    """Verify if DatabaseQuery data exists and matches peak periods"""
    print("🔍 Verifying DatabaseQuery data...")
    
    # Get the first available server
    servers = DatabaseServer.objects.filter(is_active=True)
    if not servers:
        print("❌ No active servers found")
        return
    
    server = servers.first()
    print(f"📊 Testing with server: {server.name} (ID: {server.id})")
    
    # Check total query data
    total_queries = DatabaseQuery.objects.filter(server=server).count()
    print(f"\n📈 Total DatabaseQuery records: {total_queries}")
    
    if total_queries == 0:
        print("❌ No DatabaseQuery records found!")
        return
    
    # Check recent queries (last 24 hours)
    recent_queries = DatabaseQuery.objects.filter(
        server=server,
        last_execution__gte=timezone.now() - timedelta(hours=24)
    ).order_by('last_execution')
    
    print(f"📈 Recent queries (last 24h): {recent_queries.count()}")
    
    if recent_queries.count() > 0:
        print(f"📅 Query time range:")
        print(f"   Earliest: {recent_queries.first().last_execution}")
        print(f"   Latest: {recent_queries.last().last_execution}")
    
    # Get recent metrics and find peak periods
    recent_metrics = SQLServerMetrics.objects.filter(
        server=server,
        timestamp__gte=timezone.now() - timedelta(hours=24)
    ).order_by('timestamp')
    
    print(f"\n📊 Recent metrics (last 24h): {recent_metrics.count()}")
    
    if recent_metrics.count() == 0:
        print("❌ No recent metrics found!")
        return
    
    # Calculate thresholds
    metrics_list = list(recent_metrics)
    cpu_values = [m.cpu_usage_percent for m in metrics_list if m.cpu_usage_percent is not None]
    memory_values = [m.memory_percentage_used for m in metrics_list if m.memory_percentage_used is not None]
    
    cpu_threshold = max(np.percentile(cpu_values, 25) if cpu_values else 20, 20)
    memory_threshold = max(np.percentile(memory_values, 60) if memory_values else 80, 80)
    
    print(f"🎯 Thresholds: CPU > {cpu_threshold:.1f}%, Memory > {memory_threshold:.1f}%")
    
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
    
    print(f"\n📊 Peak periods found: {len(peak_periods)}")
    
    # Check queries for each peak period
    print(f"\n🔍 Checking queries for peak periods...")
    peaks_with_queries = 0
    
    for i, peak in enumerate(peak_periods[:5]):  # Check first 5 peaks
        peak_time = peak['timestamp']
        
        # Check 30-minute window
        window_start = peak_time - timedelta(minutes=15)
        window_end = peak_time + timedelta(minutes=15)
        
        queries_in_window = DatabaseQuery.objects.filter(
            server=server,
            last_execution__gte=window_start,
            last_execution__lte=window_end
        ).count()
        
        # Check 2-hour window
        broader_start = peak_time - timedelta(hours=1)
        broader_end = peak_time + timedelta(hours=1)
        
        queries_in_broader = DatabaseQuery.objects.filter(
            server=server,
            last_execution__gte=broader_start,
            last_execution__lte=broader_end
        ).count()
        
        print(f"   Peak {i+1} ({peak_time.strftime('%Y-%m-%d %H:%M:%S')}):")
        print(f"     CPU: {peak['cpu_usage']}%, Memory: {peak['memory_usage']}%, Types: {peak['peak_types']}")
        print(f"     30-min window: {queries_in_window} queries")
        print(f"     2-hour window: {queries_in_broader} queries")
        
        if queries_in_window > 0 or queries_in_broader > 0:
            peaks_with_queries += 1
    
    print(f"\n📊 Summary:")
    print(f"   Peak periods with queries: {peaks_with_queries}/5 checked")
    print(f"   Total peak periods: {len(peak_periods)}")
    
    # Show some sample queries
    if recent_queries.count() > 0:
        print(f"\n📋 Sample recent queries:")
        for i, query in enumerate(recent_queries[:3]):
            print(f"   Query {i+1}: {query.last_execution} - Duration: {query.avg_duration_ms}ms")
            print(f"     Text: {query.query_text[:100]}...")
    
    print(f"\n✅ Verification completed!")

if __name__ == "__main__":
    verify_query_data() 