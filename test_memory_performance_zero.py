#!/usr/bin/env python3
"""
Test script to diagnose why Memory Performance Analysis is showing zero values
"""

import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from database_monitoring.models import DatabaseServer, SQLServerMetrics
from django.utils import timezone
from datetime import timedelta
import pandas as pd

def test_memory_performance_zero():
    """Test why Memory Performance Analysis shows zero on other servers"""
    
    print("🔍 Testing Memory Performance Analysis Zero Values...")
    print("=" * 60)
    
    # Get all active servers
    servers = DatabaseServer.objects.filter(is_active=True)
    
    for server in servers:
        print(f"\n🖥️  Testing Server: {server.name} ({server.hostname})")
        print("-" * 50)
        
        # Check if server has recent data
        recent_data = SQLServerMetrics.objects.filter(
            server=server,
            timestamp__gte=timezone.now() - timedelta(hours=72)
        ).order_by('timestamp')
        
        if not recent_data:
            print("❌ No recent data found (last 72 hours)")
            continue
        
        print(f"✅ Found {recent_data.count()} data points in last 72 hours")
        
        # Convert to DataFrame
        df = pd.DataFrame(recent_data.values())
        
        # Check memory metrics availability
        memory_metrics = {
            'buffer_cache_hit_ratio': 'Buffer Cache Hit Ratio',
            'page_life_expectancy': 'Page Life Expectancy',
            'memory_percentage_used': 'OS Memory Usage %',
            'buffer_cache_size_mb': 'Buffer Cache Size MB',
            'plan_cache_size_mb': 'Plan Cache Size MB',
            'available_physical_memory_mb': 'Available Physical Memory MB'
        }
        
        print(f"\n📊 Memory Metrics Availability:")
        for metric_key, metric_name in memory_metrics.items():
            if metric_key in df.columns:
                non_null_count = df[metric_key].notna().sum()
                total_count = len(df)
                avg_value = df[metric_key].mean() if non_null_count > 0 else 0
                
                status = "✅" if non_null_count > 0 else "❌"
                print(f"  {status} {metric_name}: {non_null_count}/{total_count} non-null values, avg: {avg_value:.2f}")
                
                # Check for all zeros
                if non_null_count > 0:
                    zero_count = (df[metric_key] == 0).sum()
                    if zero_count == non_null_count:
                        print(f"    ⚠️  WARNING: All values are zero!")
                    elif zero_count > 0:
                        print(f"    ⚠️  {zero_count} zero values out of {non_null_count} total")
            else:
                print(f"  ❌ {metric_name}: Column not found in data")
        
        # Check for specific memory calculation issues
        print(f"\n🔧 Memory Calculation Analysis:")
        
        # Check OS-level memory fields
        total_memory_col = 'total_memory_mb' in df.columns
        available_memory_col = 'available_physical_memory_mb' in df.columns
        memory_percent_col = 'memory_percentage_used' in df.columns
        
        print(f"  Total Memory Column: {'✅' if total_memory_col else '❌'}")
        print(f"  Available Memory Column: {'✅' if available_memory_col else '❌'}")
        print(f"  Memory Percentage Column: {'✅' if memory_percent_col else '❌'}")
        
        if total_memory_col and available_memory_col:
            # Test memory calculation
            sample_row = df.iloc[-1] if len(df) > 0 else None
            if sample_row is not None:
                total_memory = sample_row.get('total_memory_mb', 0)
                available_memory = sample_row.get('available_physical_memory_mb', 0)
                stored_percent = sample_row.get('memory_percentage_used', None)
                
                print(f"  Sample Memory Values:")
                print(f"    Total Memory: {total_memory} MB")
                print(f"    Available Memory: {available_memory} MB")
                print(f"    Stored Percentage: {stored_percent}%")
                
                if total_memory > 0:
                    calculated_percent = 100 - (available_memory / total_memory * 100)
                    print(f"    Calculated Percentage: {calculated_percent:.1f}%")
                    
                    if stored_percent is None or stored_percent == 0:
                        print(f"    ⚠️  WARNING: Stored percentage is missing or zero!")
        
        # Check if ML models exist for this server
        print(f"\n🤖 ML Model Status:")
        from database_monitoring.ml.advanced_forecasting import AdvancedForecaster
        import os
        
        forecaster = AdvancedForecaster()
        model_path = forecaster.model_path
        
        memory_model_files = [
            f'neural_memory_percentage_used_{server.id}.joblib',
            f'neural_buffer_cache_hit_ratio_{server.id}.joblib',
            f'neural_page_life_expectancy_{server.id}.joblib'
        ]
        
        for model_file in memory_model_files:
            model_path_full = os.path.join(model_path, model_file)
            exists = os.path.exists(model_path_full)
            print(f"  {'✅' if exists else '❌'} {model_file}")
        
        # Test the actual API call
        print(f"\n🌐 Testing Memory Performance API...")
        try:
            from django.test import Client
            from django.contrib.auth import get_user_model
            
            User = get_user_model()
            admin_user = User.objects.filter(is_superuser=True).first()
            
            if admin_user:
                client = Client()
                client.force_login(admin_user)
                
                response = client.get(f'/database/ml/{server.id}/memory-performance-predictions/?hours=24')
                
                if response.status_code == 200:
                    data = response.json()
                    predictions_count = len(data.get('predictions', {}))
                    summary = data.get('summary', {})
                    
                    print(f"  ✅ API call successful")
                    print(f"  📊 Predictions generated: {predictions_count}")
                    print(f"  🏥 Overall Health: {summary.get('overall_memory_health', 'unknown')}")
                    print(f"  🎯 Buffer Efficiency: {summary.get('buffer_efficiency_score', 0)}%")
                    print(f"  💾 Memory Pressure: {summary.get('memory_pressure_score', 0)}%")
                    
                    if predictions_count == 0:
                        print(f"  ⚠️  WARNING: No predictions generated!")
                        if 'error' in data:
                            print(f"  ❌ Error: {data['error']}")
                else:
                    print(f"  ❌ API call failed: {response.status_code}")
                    if response.status_code == 404:
                        print(f"    ⚠️  API endpoint not found - check URL configuration")
                    elif response.status_code == 403:
                        print(f"    ⚠️  Permission denied - check user permissions")
            else:
                print(f"  ⚠️  No admin user found for testing")
                
        except Exception as e:
            print(f"  ❌ Error testing API: {str(e)}")
        
        print(f"\n" + "="*60)

if __name__ == "__main__":
    test_memory_performance_zero() 