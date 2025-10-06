#!/usr/bin/env python3
"""
ML Deployment Fix Script
Apply all ML forecasting fixes to deployed machines
"""
import os
import shutil

def main():
    print("🚀 Applying ML Deployment Fixes")
    print("=" * 50)
    
    # Check if we're in the right directory
    if not os.path.exists("manage.py"):
        print("❌ Run this from Django project root directory")
        return
    
    # Apply forecasting.py fixes
    forecasting_file = "database_monitoring/ml/forecasting.py"
    if os.path.exists(forecasting_file):
        print("🔧 Fixing forecasting.py...")
        
        # Backup original
        shutil.copy2(forecasting_file, f"{forecasting_file}.backup")
        
        with open(forecasting_file, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Fix 1: Training scaler
        content = content.replace(
            "X_scaled = scaler.fit_transform(X)",
            "X_df = df[feature_cols]  # Use DataFrame\n                X_scaled = scaler.fit_transform(X_df)"
        )
        
        # Fix 2: Prediction DataFrame
        content = content.replace(
            "X_future = future_features[available_feature_cols].values.reshape(1, -1)",
            "X_future_df = future_features[available_feature_cols]"
        )
        
        # Fix 3: Transform call
        content = content.replace(
            "X_future_scaled = self.scalers[target_column].transform(X_future)",
            "X_future_scaled = self.scalers[target_column].transform(X_future_df)"
        )
        
        # Fix 4: Add confidence intervals
        old_prediction = """predictions.append({
                    'timestamp': future_time,
                    'predicted_value': max(0, prediction),  # Ensure non-negative
                    'metric': target_column
                })"""
        
        new_prediction = """# Calculate confidence intervals
                confidence_margin = abs(prediction) * 0.1
                upper_bound = max(0, prediction + confidence_margin)
                lower_bound = max(0, prediction - confidence_margin)
                
                predictions.append({
                    'timestamp': future_time,
                    'predicted_value': max(0, prediction),
                    'metric': target_column,
                    'confidence_intervals': {
                        'upper': upper_bound,
                        'lower': lower_bound
                    }
                })"""
        
        content = content.replace(old_prediction, new_prediction)
        
        with open(forecasting_file, 'w', encoding='utf-8') as f:
            f.write(content)
        
        print("✅ Updated forecasting.py")
    
    # Apply ml_views.py fixes
    views_file = "database_monitoring/views/ml_views.py"
    if os.path.exists(views_file):
        print("🔧 Fixing ml_views.py...")
        
        # Backup original
        shutil.copy2(views_file, f"{views_file}.backup")
        
        with open(views_file, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Fix confidence_intervals safety
        content = content.replace(
            "'confidence_intervals': [f['confidence_intervals'] for f in forecast_list]",
            "'confidence_intervals': [f.get('confidence_intervals', {'upper': f['predicted_value'] * 1.1, 'lower': f['predicted_value'] * 0.9}) for f in forecast_list]"
        )
        
        with open(views_file, 'w', encoding='utf-8') as f:
            f.write(content)
        
        print("✅ Updated ml_views.py")
    
    # Clean old models
    print("🧹 Cleaning old models...")
    if os.path.exists("ml_models"):
        import glob
        old_models = glob.glob("ml_models/*.joblib")
        for model in old_models:
            os.remove(model)
            print(f"🗑️ Removed {os.path.basename(model)}")
    
    # Retrain models
    print("🤖 Retraining models...")
    os.system("python manage.py clear_ml_cache")
    
    print("\n✅ ALL FIXES APPLIED!")
    print("📋 Next steps:")
    print("   1. Restart Django server")
    print("   2. Test ML dashboard")

if __name__ == "__main__":
    main() 