#!/usr/bin/env python3
"""
Check ML Model Status
"""
import os
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from database_monitoring.models import DatabaseServer
from database_monitoring.ml.ml_service import MLService
from database_monitoring.ml.forecasting import PerformanceForecaster

def main():
    print("🔍 Checking ML Model Status")
    print("=" * 50)
    
    # Get server
    server = DatabaseServer.objects.get(id='1864b221-1ade-400f-90c6-68c5b7527528')
    print(f"Server: {server.name}")
    
    # Check ML service status
    ml_service = MLService()
    print("\n📊 ML Service Status:")
    
    try:
        ml_data = ml_service.get_ml_dashboard_data(server)
        if 'error' in ml_data:
            print(f"❌ Error: {ml_data['error']}")
        else:
            ml_health = ml_data.get('ml_health', {})
            print(f"ML Health: {ml_health}")
    except Exception as e:
        print(f"❌ Error getting ML data: {e}")
    
    # Check forecasting models directly
    print("\n🔮 Forecasting Models:")
    forecaster = PerformanceForecaster()
    
    for metric in ['cpu_usage_percent', 'memory_usage_percent', 'user_connections']:
        model_exists = forecaster.load_model(server.id, metric)
        print(f"  {metric}: {'✅ Loaded' if model_exists else '❌ Not Found'}")
    
    # Check model files on disk
    print("\n📁 Model Files on Disk:")
    import glob
    model_files = glob.glob(f'ml_models/*{server.id}*.joblib')
    schema_files = glob.glob(f'ml_models/*{server.id}*.json')
    
    print(f"  Model files: {len(model_files)}")
    print(f"  Schema files: {len(schema_files)}")
    
    for f in model_files:
        print(f"    - {os.path.basename(f)}")

if __name__ == "__main__":
    main() 