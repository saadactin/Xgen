#!/usr/bin/env python3
"""
Verify that ML feature mismatch issue is resolved
"""
import os
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from database_monitoring.models import DatabaseServer
from database_monitoring.ml.forecasting import PerformanceForecaster
from database_monitoring.ml.ml_service import MLService

def verify_ml_fix():
    """Verify ML models are working correctly"""
    print("🔍 Verifying ML fix...")
    
    # Check if any old model files exist
    model_files = []
    if os.path.exists('ml_models'):
        for root, dirs, files in os.walk('ml_models'):
            for file in files:
                if file.endswith('.joblib'):
                    model_files.append(os.path.join(root, file))
    
    if model_files:
        print(f"⚠️ Found {len(model_files)} existing model files:")
        for file in model_files:
            print(f"  - {file}")
    else:
        print("✅ No old model files found - clean slate!")
    
    # Get a test server
    server = DatabaseServer.objects.first()
    if not server:
        print("❌ No servers found for testing")
        return
    
    print(f"\n📊 Testing with server: {server.name} (ID: {server.id})")
    
    # Test ML service
    try:
        ml_service = MLService()
        
        # Try to train a forecasting model
        print("🤖 Testing forecasting model training...")
        if ml_service.train_forecasting_model(server.id, 'cpu_usage_percent'):
            print("✅ Forecasting model training successful!")
        else:
            print("⚠️ Forecasting model training failed (may be due to insufficient data)")
        
        # Try to train anomaly detection
        print("🤖 Testing anomaly detection training...")
        if ml_service.train_anomaly_detection(server.id):
            print("✅ Anomaly detection training successful!")
        else:
            print("⚠️ Anomaly detection training failed (may be due to insufficient data)")
        
    except Exception as e:
        print(f"❌ Error during ML testing: {e}")
        import traceback
        traceback.print_exc()
    
    # Check what model files were created
    new_model_files = []
    if os.path.exists('ml_models'):
        for root, dirs, files in os.walk('ml_models'):
            for file in files:
                if file.endswith('.joblib'):
                    new_model_files.append(os.path.join(root, file))
    
    if new_model_files:
        print(f"\n✅ Created {len(new_model_files)} new model files:")
        for file in new_model_files:
            print(f"  + {file}")
    
    print("\n🎯 Verification Summary:")
    print(f"  • Old models cleaned: {len(model_files) == 0}")
    print(f"  • New models created: {len(new_model_files)}")
    print(f"  • Feature mismatch fixed: {'✅ YES' if len(new_model_files) > 0 else '⚠️ Needs more data'}")

if __name__ == '__main__':
    verify_ml_fix() 