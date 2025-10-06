#!/usr/bin/env python3
"""
Retrain ML models to use OS-level memory data instead of SQL Server internal memory
"""

import os
import sys
import django
import pandas as pd
import numpy as np
from datetime import timedelta

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from django.utils import timezone
from database_monitoring.models import DatabaseServer, SQLServerMetrics
from database_monitoring.ml.advanced_forecasting import AdvancedForecaster

def retrain_os_memory_models():
    """Retrain ML models to use OS-level memory data"""
    
    print("🔄 Retraining ML models to use OS-level memory data...")
    print("=" * 60)
    
    # Get all active servers
    servers = DatabaseServer.objects.filter(is_active=True)
    
    if not servers.exists():
        print("❌ No active servers found")
        return False
    
    success_count = 0
    total_servers = servers.count()
    
    for server in servers:
        print(f"\n📊 Processing server: {server.name}")
        
        try:
            # Get historical data for the last 30 days
            cutoff_date = timezone.now() - timedelta(days=30)
            historical_data = SQLServerMetrics.objects.filter(
                server=server,
                timestamp__gte=cutoff_date
            ).order_by('timestamp')
            
            if historical_data.count() < 100:
                print(f"  ⚠️  Insufficient data: {historical_data.count()} records (need at least 100)")
                continue
            
            # Convert to DataFrame
            data = list(historical_data.values(
                'timestamp', 'cpu_usage_percent', 'memory_usage_mb', 'total_memory_mb',
                'available_physical_memory_mb', 'memory_percentage_used', 'user_connections',
                'buffer_cache_hit_ratio', 'page_reads_per_sec', 'page_writes_per_sec'
            ))
            
            df = pd.DataFrame(data)
            
            # Calculate OS-level memory usage (Total - Available)
            df['os_memory_usage_mb'] = df['total_memory_mb'] - df['available_physical_memory_mb']
            
            # Use stored memory_percentage_used if available, otherwise calculate
            df['os_memory_usage_percent'] = df['memory_percentage_used']
            missing_mask = df['os_memory_usage_percent'].isna() & (df['total_memory_mb'] > 0)
            if missing_mask.any():
                df.loc[missing_mask, 'os_memory_usage_percent'] = (
                    df.loc[missing_mask, 'os_memory_usage_mb'] / df.loc[missing_mask, 'total_memory_mb'] * 100
                )
            
            # Ensure values are within reasonable bounds
            df['os_memory_usage_mb'] = df['os_memory_usage_mb'].clip(0, df['total_memory_mb'])
            df['os_memory_usage_percent'] = df['os_memory_usage_percent'].clip(0, 100)
            
            # Show comparison
            print(f"  📈 Data points: {len(df)}")
            print(f"  💾 SQL Server Memory (old): {df['memory_usage_mb'].mean():.0f} MB avg")
            print(f"  💾 OS-Level Memory (new): {df['os_memory_usage_mb'].mean():.0f} MB avg")
            print(f"  📊 OS-Level Memory %: {df['os_memory_usage_percent'].mean():.1f}% avg")
            
            # Initialize advanced forecaster
            forecaster = AdvancedForecaster()
            
            # Retrain models for OS-level memory
            print(f"  🤖 Retraining models...")
            
            # Train for OS-level memory usage in MB
            success_mb = False
            try:
                # Train Neural Network
                nn_result = forecaster.train_neural_network_model(server.id, df, 'os_memory_usage_mb')
                if nn_result:
                    print(f"    ✅ Neural Network trained for OS memory MB")
                    success_mb = True
                
                # Train Statistical model
                stat_result = forecaster.train_statistical_model(server.id, df, 'os_memory_usage_mb')
                if stat_result:
                    print(f"    ✅ Statistical model trained for OS memory MB")
                    success_mb = True
                
                # Train XGBoost
                xgb_result = forecaster.train_xgboost_model(server.id, df, 'os_memory_usage_mb')
                if xgb_result:
                    print(f"    ✅ XGBoost trained for OS memory MB")
                    success_mb = True
            except Exception as e:
                print(f"    ❌ Error training MB models: {str(e)}")
            
            # Train for OS-level memory usage percentage
            success_percent = False
            try:
                # Train Neural Network
                nn_result = forecaster.train_neural_network_model(server.id, df, 'os_memory_usage_percent')
                if nn_result:
                    print(f"    ✅ Neural Network trained for OS memory %")
                    success_percent = True
                
                # Train Statistical model
                stat_result = forecaster.train_statistical_model(server.id, df, 'os_memory_usage_percent')
                if stat_result:
                    print(f"    ✅ Statistical model trained for OS memory %")
                    success_percent = True
                
                # Train XGBoost
                xgb_result = forecaster.train_xgboost_model(server.id, df, 'os_memory_usage_percent')
                if xgb_result:
                    print(f"    ✅ XGBoost trained for OS memory %")
                    success_percent = True
            except Exception as e:
                print(f"    ❌ Error training % models: {str(e)}")
            
            if success_mb and success_percent:
                print(f"  ✅ Successfully retrained OS-level memory models")
                success_count += 1
            else:
                print(f"  ❌ Failed to retrain models")
                
        except Exception as e:
            print(f"  ❌ Error processing server {server.name}: {str(e)}")
            continue
    
    print(f"\n📊 Retraining Summary:")
    print(f"  ✅ Successfully retrained: {success_count}/{total_servers} servers")
    
    if success_count > 0:
        print(f"\n🎉 OS-level memory models have been retrained!")
        print(f"   The ML dashboard should now show correct memory predictions.")
        print(f"   Memory values will be in GB (OS-level) instead of MB (SQL Server internal).")
        return True
    else:
        print(f"\n❌ No models were successfully retrained.")
        return False

if __name__ == "__main__":
    retrain_os_memory_models() 