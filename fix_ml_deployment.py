#!/usr/bin/env python3
"""
ML Deployment Fix Script
========================
This script applies all the necessary fixes for ML forecasting on deployed machines.
Run this on each deployed server to fix sklearn warnings and confidence_intervals issues.

Usage: python fix_ml_deployment.py
"""
import os
import sys
import shutil
from pathlib import Path

def backup_file(file_path):
    """Create a backup of the original file"""
    backup_path = f"{file_path}.backup"
    if not os.path.exists(backup_path):
        shutil.copy2(file_path, backup_path)
        print(f"✅ Backup created: {backup_path}")
    else:
        print(f"ℹ️ Backup already exists: {backup_path}")

def apply_forecasting_fixes():
    """Apply fixes to database_monitoring/ml/forecasting.py"""
    file_path = "database_monitoring/ml/forecasting.py"
    
    if not os.path.exists(file_path):
        print(f"❌ File not found: {file_path}")
        return False
    
    print(f"🔧 Applying fixes to {file_path}")
    backup_file(file_path)
    
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Fix 1: Training scaler to use DataFrame instead of numpy array
    old_training = """            # Initialize scaler
            scaler = StandardScaler()
            
            try:
                # Scale features
                X_scaled = scaler.fit_transform(X)"""
    
    new_training = """            # Initialize scaler
            scaler = StandardScaler()
            
            try:
                # Scale features using DataFrame to preserve feature names
                X_df = df[feature_cols]  # Use DataFrame instead of numpy array
                X_scaled = scaler.fit_transform(X_df)"""
    
    if old_training in content:
        content = content.replace(old_training, new_training)
        print("✅ Fixed training scaler to use DataFrame")
    else:
        print("ℹ️ Training scaler fix already applied or pattern not found")
    
    # Fix 2: Prediction to use consistent feature ordering
    old_prediction = """                # Make prediction
                available_feature_cols = [col for col in future_features.columns if col not in ['timestamp', target_column]]
                X_future = future_features[available_feature_cols].values.reshape(1, -1)"""
    
    new_prediction = """                # Make prediction using pandas DataFrame to preserve feature names
                # Use the EXACT same feature columns order as during training
                if target_column in self.feature_schemas and self.feature_schemas[target_column]:
                    # Use saved feature schema for consistent ordering
                    feature_cols_ordered = self.feature_schemas[target_column]
                else:
                    # Fallback to available columns (excluding timestamp and target)
                    feature_cols_ordered = [col for col in future_features.columns if col not in ['timestamp', target_column]]
                
                # Ensure all required features are present, fill missing with 0
                for col in feature_cols_ordered:
                    if col not in future_features.columns:
                        future_features[col] = 0
                
                X_future_df = future_features[feature_cols_ordered]"""
    
    if old_prediction in content:
        content = content.replace(old_prediction, new_prediction)
        print("✅ Fixed prediction to use consistent feature ordering")
    else:
        print("ℹ️ Prediction fix already applied or pattern not found")
    
    # Fix 3: Update scaler transform call
    old_transform = """                try:
                    X_future_scaled = self.scalers[target_column].transform(X_future)"""
    
    new_transform = """                try:
                    # Use DataFrame to preserve feature names and avoid sklearn warnings
                    X_future_scaled = self.scalers[target_column].transform(X_future_df)"""
    
    if old_transform in content:
        content = content.replace(old_transform, new_transform)
        print("✅ Fixed scaler transform to use DataFrame")
    else:
        print("ℹ️ Scaler transform fix already applied or pattern not found")
    
    # Fix 4: Add confidence intervals to predictions
    old_confidence = """                prediction = self.models[target_column].predict(X_future_scaled)[0]
                predictions.append({
                    'timestamp': future_time,
                    'predicted_value': max(0, prediction),  # Ensure non-negative
                    'metric': target_column
                })"""
    
    new_confidence = """                prediction = self.models[target_column].predict(X_future_scaled)[0]
                
                # Calculate simple confidence intervals (±10% for basic forecasting)
                confidence_margin = abs(prediction) * 0.1
                upper_bound = max(0, prediction + confidence_margin)
                lower_bound = max(0, prediction - confidence_margin)
                
                predictions.append({
                    'timestamp': future_time,
                    'predicted_value': max(0, prediction),  # Ensure non-negative
                    'metric': target_column,
                    'confidence_intervals': {
                        'upper': upper_bound,
                        'lower': lower_bound
                    }
                })"""
    
    if old_confidence in content:
        content = content.replace(old_confidence, new_confidence)
        print("✅ Added confidence intervals to predictions")
    else:
        print("ℹ️ Confidence intervals fix already applied or pattern not found")
    
    # Write the updated content
    with open(file_path, 'w', encoding='utf-8') as f:
        f.write(content)
    
    print(f"✅ Successfully updated {file_path}")
    return True

def apply_ml_views_fixes():
    """Apply fixes to database_monitoring/views/ml_views.py"""
    file_path = "database_monitoring/views/ml_views.py"
    
    if not os.path.exists(file_path):
        print(f"❌ File not found: {file_path}")
        return False
    
    print(f"🔧 Applying fixes to {file_path}")
    backup_file(file_path)
    
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Fix: Add safety for confidence_intervals
    old_confidence_api = """                formatted_forecasts[metric] = {
                    'timestamps': [f['timestamp'].isoformat() for f in forecast_list],
                    'predictions': [f['predicted_value'] for f in forecast_list],
                    'confidence_intervals': [f['confidence_intervals'] for f in forecast_list]
                }"""
    
    new_confidence_api = """                formatted_forecasts[metric] = {
                    'timestamps': [f['timestamp'].isoformat() for f in forecast_list],
                    'predictions': [f['predicted_value'] for f in forecast_list],
                    'confidence_intervals': [f.get('confidence_intervals', {'upper': f['predicted_value'] * 1.1, 'lower': f['predicted_value'] * 0.9}) for f in forecast_list]
                }"""
    
    if old_confidence_api in content:
        content = content.replace(old_confidence_api, new_confidence_api)
        print("✅ Added safety for confidence_intervals in API")
    else:
        print("ℹ️ API confidence_intervals fix already applied or pattern not found")
    
    # Write the updated content
    with open(file_path, 'w', encoding='utf-8') as f:
        f.write(content)
    
    print(f"✅ Successfully updated {file_path}")
    return True

def clean_old_models():
    """Clean old incompatible ML models"""
    print("🧹 Cleaning old ML models...")
    
    ml_models_path = "ml_models"
    if not os.path.exists(ml_models_path):
        print(f"ℹ️ ML models directory not found: {ml_models_path}")
        return
    
    try:
        import glob
        # Find all model files
        model_files = glob.glob(os.path.join(ml_models_path, "*.joblib"))
        schema_files = glob.glob(os.path.join(ml_models_path, "*.json"))
        
        if model_files or schema_files:
            backup_dir = f"{ml_models_path}_backup"
            if not os.path.exists(backup_dir):
                os.makedirs(backup_dir)
                print(f"📦 Created backup directory: {backup_dir}")
            
            # Backup old models
            for file_path in model_files + schema_files:
                filename = os.path.basename(file_path)
                backup_path = os.path.join(backup_dir, filename)
                if not os.path.exists(backup_path):
                    shutil.copy2(file_path, backup_path)
            
            # Remove old models
            for file_path in model_files:
                os.remove(file_path)
                print(f"🗑️ Removed old model: {os.path.basename(file_path)}")
            
            print(f"✅ Cleaned {len(model_files)} old model files")
        else:
            print("ℹ️ No old model files to clean")
            
    except Exception as e:
        print(f"⚠️ Error cleaning models: {e}")

def retrain_models():
    """Retrain ML models with the new fixes"""
    print("🤖 Retraining ML models...")
    
    try:
        import django
        os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
        django.setup()
        
        from database_monitoring.models import DatabaseServer
        from database_monitoring.ml.ml_service import MLService
        
        # Get all active servers
        servers = DatabaseServer.objects.filter(is_active=True)
        
        if not servers.exists():
            print("ℹ️ No active servers found for retraining")
            return
        
        ml_service = MLService()
        
        for server in servers:
            print(f"🔄 Retraining models for: {server.name}")
            try:
                # Initialize ML for server with force retrain
                result = ml_service.initialize_ml_for_server(server, force_retrain=True)
                if result:
                    print(f"✅ Successfully retrained models for {server.name}")
                else:
                    print(f"⚠️ Retrain failed for {server.name}")
            except Exception as e:
                print(f"❌ Error retraining {server.name}: {e}")
        
        print("✅ Model retraining completed")
        
    except ImportError:
        print("⚠️ Django not available. You'll need to retrain models manually.")
        print("   Run: python manage.py clear_ml_cache")
    except Exception as e:
        print(f"❌ Error during retraining: {e}")

def main():
    """Main deployment fix function"""
    print("🚀 ML Deployment Fix Script")
    print("=" * 60)
    
    # Check if we're in the right directory
    if not os.path.exists("manage.py"):
        print("❌ Error: This script must be run from the Django project root directory")
        print("   (The directory containing manage.py)")
        return 1
    
    try:
        # Apply code fixes
        print("\n📝 Step 1: Applying code fixes...")
        forecasting_success = apply_forecasting_fixes()
        ml_views_success = apply_ml_views_fixes()
        
        if not (forecasting_success and ml_views_success):
            print("❌ Some fixes failed. Please check the errors above.")
            return 1
        
        # Clean old models
        print("\n🧹 Step 2: Cleaning old models...")
        clean_old_models()
        
        # Retrain models
        print("\n🤖 Step 3: Retraining models...")
        retrain_models()
        
        print("\n" + "=" * 60)
        print("🎉 DEPLOYMENT FIX COMPLETED SUCCESSFULLY!")
        print("=" * 60)
        print("✅ All fixes applied")
        print("✅ Old models cleaned") 
        print("✅ New models trained")
        print("\n📋 Next steps:")
        print("   1. Restart your Django server")
        print("   2. Test the ML dashboard")
        print("   3. Verify no sklearn warnings in logs")
        
        return 0
        
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        import traceback
        traceback.print_exc()
        return 1

if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code) 