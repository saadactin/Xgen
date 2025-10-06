#!/usr/bin/env python3
"""
Debug script to test model validation logic
"""

import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from database_monitoring.models import DatabaseServer, SQLServerMetrics
from database_monitoring.ml.ml_service import MLService
from django.utils import timezone
from datetime import timedelta

def test_validation_debug():
    """Test the validation logic to see why it's returning 0 comparisons"""
    
    print("🔍 Debugging Model Validation Logic")
    print("=" * 50)
    
    # Get the first server
    server = DatabaseServer.objects.first()
    if not server:
        print("❌ No servers found")
        return
    
    print(f"📊 Testing validation for server: {server.name}")
    print()
    
    service = MLService()
    
    # Get recent metrics
    recent_metrics = SQLServerMetrics.objects.filter(
        server=server,
        timestamp__gte=timezone.now() - timedelta(days=7)
    ).order_by('-timestamp')[:20]
    
    print(f"📈 Found {len(recent_metrics)} recent metrics")
    print()
    
    # Test each metric
    metrics_to_test = ['cpu_usage_percent', 'memory_usage_percent', 'user_connections']
    
    for metric_name in metrics_to_test:
        print(f"🎯 Testing {metric_name}...")
        
        valid_comparisons = 0
        total_error = 0
        
        for i, metric in enumerate(recent_metrics[:10]):
            print(f"  📊 Metric {i+1}:")
            
            # Get actual value
            actual_value = getattr(metric, metric_name, 0) or 0
            
            if metric_name == 'memory_usage_percent':
                if hasattr(metric, 'memory_percentage_used') and metric.memory_percentage_used is not None:
                    actual_value = metric.memory_percentage_used
                elif metric.total_memory_mb and metric.total_memory_mb > 0 and metric.available_physical_memory_mb is not None:
                    used_memory = metric.total_memory_mb - metric.available_physical_memory_mb
                    actual_value = (used_memory / metric.total_memory_mb) * 100
                else:
                    actual_value = 0
            
            print(f"    Actual value: {actual_value}")
            
            # Get prediction
            predicted_value = service.get_simple_prediction(server, metric_name, metric.timestamp)
            print(f"    Predicted value: {predicted_value}")
            
            # Check conditions
            if predicted_value is not None:
                print(f"    ✅ Prediction available")
                if actual_value > 0:
                    print(f"    ✅ Actual value > 0")
                    error = abs(actual_value - predicted_value) / actual_value
                    total_error += error
                    valid_comparisons += 1
                    print(f"    ✅ Valid comparison! Error: {error:.3f}")
                else:
                    print(f"    ❌ Actual value <= 0 (skipping)")
            else:
                print(f"    ❌ No prediction available")
            
            print()
        
        print(f"📊 {metric_name} Summary:")
        print(f"  Valid comparisons: {valid_comparisons}")
        print(f"  Total error: {total_error:.3f}")
        
        if valid_comparisons > 0:
            average_error = total_error / valid_comparisons
            accuracy = max(0, 1 - average_error)
            print(f"  Average error: {average_error:.3f}")
            print(f"  Accuracy: {accuracy:.3f} ({accuracy*100:.1f}%)")
        else:
            print(f"  ❌ No valid comparisons!")
        
        print()

if __name__ == "__main__":
    test_validation_debug() 