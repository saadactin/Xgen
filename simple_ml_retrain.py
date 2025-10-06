#!/usr/bin/env python3
"""
Simple ML Model Retraining Script
Fixes feature mismatch by retraining with current data
"""
import os
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from database_monitoring.models import DatabaseServer, SQLServerMetrics
from database_monitoring.ml.forecasting import PerformanceForecaster
from django.utils import timezone
from datetime import timedelta
import pandas as pd

def retrain_forecasting_models():
    print("🤖 Simple ML Model Retraining")
    print("=" * 40)
    
    # Get server
    server = DatabaseServer.objects.first()
    if not server:
        print("❌ No servers found")
        return
    
    print(f"📊 Server: {server.name} (ID: {server.id})")
    
    # Get training data (last 7 days)
    training_data = SQLServerMetrics.objects.filter(
        server=server,
        timestamp__gte=timezone.now() - timedelta(days=7)
    ).order_by('timestamp')
    
    print(f"📈 Training data points: {training_data.count()}")
    
    if training_data.count() < 50:
        print("❌ Insufficient data for training")
        return
    
    # Convert to pandas DataFrame format that the ML expects
    metrics_data = []
    for metric in training_data:
        memory_usage_percent = (metric.memory_usage_mb / metric.total_memory_mb * 100) if metric.total_memory_mb > 0 else 0
        buffer_cache = min(100, max(0, metric.buffer_cache_hit_ratio))  # Fix invalid values
        
        metrics_data.append({
            'timestamp': metric.timestamp,
            'cpu_usage_percent': metric.cpu_usage_percent,
            'memory_usage_mb': metric.memory_usage_mb,
            'total_memory_mb': metric.total_memory_mb,
            'memory_usage_percent': memory_usage_percent,
            'user_connections': metric.user_connections,
            'buffer_cache_hit_ratio': buffer_cache,
            'page_reads_per_sec': metric.page_reads_per_sec,
            'page_writes_per_sec': metric.page_writes_per_sec,
            'batch_requests_per_sec': metric.batch_requests_per_sec,
            'lock_waits_per_sec': metric.lock_waits_per_sec,
        })
    
    # Convert to DataFrame
    df = pd.DataFrame(metrics_data)
    
    # Initialize forecaster
    forecaster = PerformanceForecaster()
    
    # Train models for key metrics
    metrics_to_train = [
        'cpu_usage_percent',
        'memory_usage_percent', 
        'user_connections'
    ]
    
    success_count = 0
    
    for metric in metrics_to_train:
        print(f"\n🎯 Training {metric} model...")
        try:
            # Train the model with DataFrame
            success = forecaster.train_model(server.id, df, metric, forecast_hours=24)
            
            if success:
                print(f"✅ {metric}: Successfully trained")
                success_count += 1
                
                # Test the model
                test_forecast = forecaster.forecast_metric(server.id, metric, 6)
                if test_forecast:
                    print(f"   🧪 Test forecast: {len(test_forecast)} predictions generated")
                else:
                    print(f"   ⚠️  Test forecast failed")
            else:
                print(f"❌ {metric}: Training failed")
                
        except Exception as e:
            print(f"❌ {metric}: Error - {str(e)}")
    
    print(f"\n📊 RESULTS:")
    print(f"   ✅ Successfully trained: {success_count}/{len(metrics_to_train)} models")
    print(f"   📂 Models saved to: ml_models/")
    
    if success_count > 0:
        print(f"\n🎯 SUCCESS! Models should now work without feature mismatch.")
        print(f"💡 Check the ML dashboard to see working predictions.")
    else:
        print(f"\n❌ No models were successfully trained.")
        print(f"💡 Check data quality and try collecting more metrics.")

if __name__ == "__main__":
    retrain_forecasting_models() 