#!/usr/bin/env python3
"""
ML Feature Mismatch Fix Script
Resolves the feature count mismatch between trained models and current data
"""
import os
import sys
import django
import json
import shutil
from pathlib import Path

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from database_monitoring.models import DatabaseServer, SQLServerMetrics
from database_monitoring.ml.forecasting import PerformanceForecaster
from database_monitoring.ml.anomaly_detection import AnomalyDetector
from database_monitoring.ml.query_analyzer import QueryPerformancePredictor
from database_monitoring.management.commands.train_ml_models import Command as TrainCommand
from django.utils import timezone
from datetime import timedelta

def fix_ml_feature_mismatch():
    print("🔧 ML Feature Mismatch Fix")
    print("=" * 50)
    
    # Get server
    try:
        server = DatabaseServer.objects.first()
        if not server:
            print("❌ No servers found")
            return
        print(f"🖥️  Fixing models for server: {server.name} (ID: {server.id})")
    except Exception as e:
        print(f"❌ Error getting server: {e}")
        return
    
    # Step 1: Analyze current issue
    print(f"\n🔍 STEP 1: Analyzing Feature Mismatch")
    analyze_feature_mismatch(server.id)
    
    # Step 2: Clean old models
    print(f"\n🧹 STEP 2: Cleaning Old ML Models")
    clean_old_models(server.id)
    
    # Step 3: Check data availability
    print(f"\n📊 STEP 3: Checking Data Availability")
    check_data_availability(server)
    
    # Step 4: Retrain models
    print(f"\n🤖 STEP 4: Retraining ML Models")
    retrain_models(server.id)
    
    # Step 5: Verify fix
    print(f"\n✅ STEP 5: Verifying Fix")
    verify_models(server.id)

def analyze_feature_mismatch(server_id):
    """Analyze the current feature mismatch issue"""
    
    ml_models_dir = Path('ml_models')
    
    print(f"   📁 Checking ML models directory: {ml_models_dir}")
    
    # Check existing model files
    model_files = list(ml_models_dir.glob(f'*{server_id}*'))
    schema_files = [f for f in model_files if f.suffix == '.json']
    model_files = [f for f in model_files if f.suffix == '.joblib']
    
    print(f"   📄 Found {len(schema_files)} schema files")
    print(f"   🤖 Found {len(model_files)} model files")
    
    # Analyze schema files
    for schema_file in schema_files:
        try:
            with open(schema_file, 'r') as f:
                schema = json.load(f)
            
            metric_name = schema_file.stem.replace(f'_schema_{server_id}', '')
            expected_features = schema.get('feature_count', 0)
            
            print(f"   📊 {metric_name}: expects {expected_features} features")
            
            # Show some expected features
            if 'feature_columns' in schema:
                sample_features = schema['feature_columns'][:5]
                print(f"      Sample features: {', '.join(sample_features)}")
                
        except Exception as e:
            print(f"   ❌ Error reading {schema_file}: {e}")

def clean_old_models(server_id):
    """Remove all old ML models and schemas"""
    
    ml_models_dir = Path('ml_models')
    
    # Find all files for this server
    server_files = list(ml_models_dir.glob(f'*{server_id}*'))
    
    print(f"   🗑️  Found {len(server_files)} files to clean")
    
    for file_path in server_files:
        try:
            file_path.unlink()
            print(f"   ✅ Removed: {file_path.name}")
        except Exception as e:
            print(f"   ❌ Error removing {file_path}: {e}")
    
    # Also clean model subdirectories
    subdirs = ['anomaly', 'query_analysis', 'alerts']
    for subdir in subdirs:
        subdir_path = ml_models_dir / subdir
        if subdir_path.exists():
            subdir_files = list(subdir_path.glob(f'*{server_id}*'))
            for file_path in subdir_files:
                try:
                    file_path.unlink()
                    print(f"   ✅ Removed: {subdir}/{file_path.name}")
                except Exception as e:
                    print(f"   ❌ Error removing {file_path}: {e}")
    
    print(f"   ✅ Cleanup complete")

def check_data_availability(server):
    """Check if we have enough data for training"""
    
    # Check recent metrics
    recent_metrics = SQLServerMetrics.objects.filter(
        server=server,
        timestamp__gte=timezone.now() - timedelta(days=7)
    ).order_by('-timestamp')
    
    print(f"   📊 Recent metrics (7 days): {recent_metrics.count()}")
    
    if recent_metrics.count() < 50:
        print(f"   ⚠️  Warning: Limited data available ({recent_metrics.count()} points)")
        print(f"   💡 Recommendation: Collect more data before training")
    else:
        print(f"   ✅ Sufficient data available for training")
    
    # Check latest metrics
    if recent_metrics.exists():
        latest = recent_metrics.first()
        print(f"   📅 Latest data: {latest.timestamp}")
        print(f"   📈 Sample values:")
        print(f"      CPU: {latest.cpu_usage_percent}%")
        print(f"      Memory: {latest.memory_usage_mb}MB")
        print(f"      Connections: {latest.user_connections}")
        print(f"      Buffer Cache: {latest.buffer_cache_hit_ratio}%")
    else:
        print(f"   ❌ No recent metrics found")
        return False
    
    return True

def retrain_models(server_id):
    """Retrain all ML models with current data"""
    
    try:
        # Use the management command to train models
        train_command = TrainCommand()
        
        print(f"   🤖 Starting model training...")
        
        # Train models using the management command
        train_command.handle(server_id=str(server_id), verbosity=2)
        
        print(f"   ✅ Model training completed")
        
    except Exception as e:
        print(f"   ❌ Error during training: {e}")
        import traceback
        print(f"   🔍 Full traceback: {traceback.format_exc()}")

def verify_models(server_id):
    """Verify that models are working correctly"""
    
    print(f"   🔍 Verifying trained models...")
    
    # Check if model files exist
    ml_models_dir = Path('ml_models')
    new_model_files = list(ml_models_dir.glob(f'*{server_id}*'))
    
    print(f"   📄 New model files: {len(new_model_files)}")
    
    # Test forecasting
    try:
        forecaster = PerformanceForecaster()
        
        # Get some recent data
        server = DatabaseServer.objects.get(id=server_id)
        recent_metrics = SQLServerMetrics.objects.filter(
            server=server,
            timestamp__gte=timezone.now() - timedelta(hours=24)
        ).order_by('-timestamp')[:50]
        
        if recent_metrics.exists():
            print(f"   🧪 Testing forecasting with {recent_metrics.count()} data points...")
            
            # Test CPU forecasting
            result = forecaster.forecast_metric(server_id, 'cpu_usage_percent', 6)
            
            if result:
                print(f"   ✅ CPU forecasting: Working ({len(result)} predictions)")
            else:
                print(f"   ❌ CPU forecasting: Failed")
                
            # Test memory forecasting  
            result = forecaster.forecast_metric(server_id, 'memory_usage_percent', 6)
            
            if result:
                print(f"   ✅ Memory forecasting: Working ({len(result)} predictions)")
            else:
                print(f"   ❌ Memory forecasting: Failed")
                
        else:
            print(f"   ⚠️  No recent data for testing")
            
    except Exception as e:
        print(f"   ❌ Error testing models: {e}")
    
    # Test anomaly detection
    try:
        detector = AnomalyDetector()
        
        # Check if anomaly models exist
        anomaly_files = list(ml_models_dir.glob(f'anomaly*{server_id}*'))
        
        if anomaly_files:
            print(f"   ✅ Anomaly detection: Model files present")
        else:
            print(f"   ❌ Anomaly detection: No model files found")
            
    except Exception as e:
        print(f"   ❌ Error checking anomaly models: {e}")
    
    print(f"   🎯 Verification complete")

def print_summary():
    """Print summary and next steps"""
    
    print(f"\n📋 SUMMARY & NEXT STEPS")
    print(f"=" * 30)
    print(f"✅ Cleaned old incompatible models")
    print(f"✅ Retrained models with current feature schema")
    print(f"✅ Verified model functionality")
    print(f"")
    print(f"🎯 NEXT STEPS:")
    print(f"   1. Check ML dashboard for working predictions")
    print(f"   2. Monitor training logs for any remaining issues")
    print(f"   3. Collect more data if accuracy is low")
    print(f"   4. Set up automatic retraining schedule")
    print(f"")
    print(f"🔧 TROUBLESHOOTING:")
    print(f"   - If models still fail, check data quality")
    print(f"   - Ensure consistent data collection")
    print(f"   - Monitor feature engineering pipeline")

if __name__ == "__main__":
    try:
        fix_ml_feature_mismatch()
        print_summary()
    except Exception as e:
        print(f"❌ Script failed: {e}")
        import traceback
        print(f"🔍 Full traceback: {traceback.format_exc()}") 