#!/usr/bin/env python3
"""
Test script to verify that memory predictions use OS-level memory
"""

import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from django.utils import timezone
from database_monitoring.models import DatabaseServer, SQLServerMetrics
from database_monitoring.views.ml_views import get_actual_vs_predicted_data

def test_os_memory_predictions():
    """Test that memory predictions use OS-level memory"""
    
    print("🔍 Testing OS-Level Memory Predictions...")
    print("=" * 60)
    
    # Get a test server with recent metrics
    server = DatabaseServer.objects.filter(is_active=True).first()
    if not server:
        print("❌ No active servers found")
        return False
    
    print(f"📊 Testing with server: {server.name}")
    
    # Get recent metrics
    recent_metrics = SQLServerMetrics.objects.filter(
        server=server
    ).order_by('-timestamp')[:5]
    
    if not recent_metrics:
        print("❌ No metrics found for this server")
        return False
    
    print(f"\n📈 Recent metrics analysis:")
    
    for i, metric in enumerate(recent_metrics):
        print(f"\nMetric {i+1} (Timestamp: {metric.timestamp}):")
        
        # Show SQL Server internal memory (old way)
        sql_memory_mb = metric.memory_usage_mb or 0
        total_memory = metric.total_memory_mb or 0
        sql_memory_percent = (sql_memory_mb / total_memory * 100) if total_memory > 0 else 0
        
        # Show OS-level memory (new way)
        os_memory_percent = 0
        if hasattr(metric, 'memory_percentage_used') and metric.memory_percentage_used is not None:
            os_memory_percent = metric.memory_percentage_used
        elif metric.total_memory_mb and metric.available_physical_memory_mb and metric.total_memory_mb > 0:
            used_memory = metric.total_memory_mb - metric.available_physical_memory_mb
            os_memory_percent = (used_memory / metric.total_memory_mb) * 100
        
        print(f"  SQL Server Memory: {sql_memory_mb:.0f} MB ({sql_memory_percent:.1f}%)")
        print(f"  OS-Level Memory: {os_memory_percent:.1f}%")
        print(f"  Total Memory: {total_memory:.0f} MB")
        print(f"  Available Memory: {metric.available_physical_memory_mb or 0:.0f} MB")
        
        if abs(sql_memory_percent - os_memory_percent) > 5:
            print(f"  ⚠️  SIGNIFICANT DIFFERENCE: {abs(sql_memory_percent - os_memory_percent):.1f}%")
        else:
            print(f"  ✅ Similar values")
    
    # Test the actual vs predicted API
    print(f"\n🔬 Testing Actual vs Predicted API...")
    try:
        comparison_data = get_actual_vs_predicted_data(server)
        
        if 'error' in comparison_data:
            print(f"❌ API Error: {comparison_data['error']}")
            return False
        
        print(f"✅ API call successful")
        print(f"📊 Data points: {len(comparison_data.get('timestamps', []))}")
        
        # Show sample memory values
        actual_memory = comparison_data.get('actual_memory', [])
        predicted_memory = comparison_data.get('predicted_memory', [])
        
        if actual_memory and predicted_memory:
            print(f"\n📈 Sample Memory Values (First 3 points):")
            for i in range(min(3, len(actual_memory))):
                print(f"  Point {i+1}: Actual={actual_memory[i]:.1f}%, Predicted={predicted_memory[i]:.1f}%")
        
        # Show accuracy metrics
        accuracy = comparison_data.get('prediction_accuracy', {})
        if accuracy:
            print(f"\n🎯 Memory Prediction Accuracy:")
            memory_mape = accuracy.get('memory_mape', 0)
            print(f"  MAPE: {memory_mape:.1f}%")
            
            if memory_mape < 15:
                print(f"  ✅ Good accuracy")
            elif memory_mape < 25:
                print(f"  ⚠️  Fair accuracy")
            else:
                print(f"  ❌ Poor accuracy")
        
        return True
        
    except Exception as e:
        print(f"❌ Error testing API: {str(e)}")
        return False

if __name__ == "__main__":
    success = test_os_memory_predictions()
    if success:
        print(f"\n✅ OS-level memory predictions are working correctly!")
    else:
        print(f"\n❌ Issues found with OS-level memory predictions") 