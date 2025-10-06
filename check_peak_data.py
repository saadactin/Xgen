#!/usr/bin/env python
import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from database_monitoring.models import SQLServerMetrics
from django.utils import timezone
from datetime import timedelta
import numpy as np

def check_peak_data():
    """Check current metrics data and peak detection thresholds"""
    print("🔍 Checking peak detection data...")
    
    # Get recent metrics
    recent_metrics = SQLServerMetrics.objects.filter(
        timestamp__gte=timezone.now() - timedelta(hours=24)
    ).order_by('timestamp')
    
    print(f"📊 Total metrics in last 24 hours: {recent_metrics.count()}")
    
    if not recent_metrics:
        print("❌ No metrics found in the last 24 hours")
        return
    
    # Convert to list
    metrics_list = list(recent_metrics)
    
    # Extract CPU and memory values
    cpu_values = [m.cpu_usage_percent for m in metrics_list if m.cpu_usage_percent is not None]
    memory_values = [m.memory_percentage_used for m in metrics_list if m.memory_percentage_used is not None]
    
    print(f"📈 CPU metrics: {len(cpu_values)} valid values")
    print(f"📈 Memory metrics: {len(memory_values)} valid values")
    
    if cpu_values:
        print(f"🔢 CPU - Min: {min(cpu_values):.1f}%, Max: {max(cpu_values):.1f}%, 25th percentile: {np.percentile(cpu_values, 25):.1f}%")
        print(f"🔢 CPU - 50th percentile: {np.percentile(cpu_values, 50):.1f}%, 75th percentile: {np.percentile(cpu_values, 75):.1f}%")
    
    if memory_values:
        print(f"🔢 Memory - Min: {min(memory_values):.1f}%, Max: {max(memory_values):.1f}%, 60th percentile: {np.percentile(memory_values, 60):.1f}%")
        print(f"🔢 Memory - 50th percentile: {np.percentile(memory_values, 50):.1f}%, 75th percentile: {np.percentile(memory_values, 75):.1f}%")
    
    # NEW thresholds (different for CPU and Memory)
    cpu_threshold = max(np.percentile(cpu_values, 25) if cpu_values else 20, 20)  # 25th percentile, min 20%
    memory_threshold = max(np.percentile(memory_values, 60) if memory_values else 80, 80)  # 60th percentile, min 80%
    
    print(f"\n🎯 NEW thresholds (different for CPU and Memory):")
    print(f"   CPU: {cpu_threshold:.1f}% (25th percentile or min 20%)")
    print(f"   Memory: {memory_threshold:.1f}% (60th percentile or min 80%)")
    
    # Count peaks with new thresholds
    cpu_peaks = sum(1 for m in metrics_list if m.cpu_usage_percent and m.cpu_usage_percent > cpu_threshold)
    memory_peaks = sum(1 for m in metrics_list if m.memory_percentage_used and m.memory_percentage_used > memory_threshold)
    
    print(f"\n📊 Peaks found with NEW thresholds:")
    print(f"   CPU peaks: {cpu_peaks}")
    print(f"   Memory peaks: {memory_peaks}")
    print(f"   Total peak periods: {cpu_peaks + memory_peaks}")
    
    # Show some sample peak periods
    print(f"\n📋 Sample peak periods (with NEW thresholds):")
    peak_count = 0
    for i, metric in enumerate(metrics_list):
        is_peak = False
        peak_types = []
        
        if metric.cpu_usage_percent and metric.cpu_usage_percent > cpu_threshold:
            is_peak = True
            peak_types.append('CPU')
        
        if metric.memory_percentage_used and metric.memory_percentage_used > memory_threshold:
            is_peak = True
            peak_types.append('Memory')
        
        if is_peak and peak_count < 10:
            print(f"   {metric.timestamp.strftime('%Y-%m-%d %H:%M:%S')} - CPU: {metric.cpu_usage_percent:.1f}%, Memory: {metric.memory_percentage_used:.1f}% - Types: {', '.join(peak_types)}")
            peak_count += 1
    
    print(f"\n✅ Analysis complete! With the new thresholds, you should see {cpu_peaks + memory_peaks} peak periods detected.")

if __name__ == "__main__":
    check_peak_data() 