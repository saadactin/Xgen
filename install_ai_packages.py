#!/usr/bin/env python
"""
Install Advanced AI/ML Packages for ActMon Enhanced Forecasting

This script installs optional packages for advanced ML features:
- TensorFlow (for LSTM models)
- Prophet (for seasonal decomposition)  
- XGBoost (for gradient boosting)
"""

import subprocess
import sys
import importlib

def install_package(package_name, import_name=None):
    """Install a package and check if it imports correctly"""
    try:
        # Try to import first
        if import_name:
            importlib.import_module(import_name)
            print(f"✅ {package_name} is already installed")
            return True
        else:
            importlib.import_module(package_name)
            print(f"✅ {package_name} is already installed")
            return True
    except ImportError:
        print(f"📦 Installing {package_name}...")
        try:
            subprocess.check_call([sys.executable, "-m", "pip", "install", package_name])
            print(f"✅ {package_name} installed successfully")
            return True
        except subprocess.CalledProcessError as e:
            print(f"❌ Failed to install {package_name}: {e}")
            return False

def main():
    print("🧠 Installing Advanced AI/ML Packages for ActMon...")
    print("=" * 60)
    
    packages = [
        ("tensorflow", "tensorflow.keras"),
        ("prophet", "prophet"),
        ("xgboost", "xgboost"),
        ("scikit-learn", "sklearn"),
        ("pandas", "pandas"),
        ("numpy", "numpy")
    ]
    
    success_count = 0
    
    for package, import_name in packages:
        if install_package(package, import_name):
            success_count += 1
    
    print("\n" + "=" * 60)
    print(f"📊 Installation Summary: {success_count}/{len(packages)} packages installed")
    
    if success_count == len(packages):
        print("🎉 All packages installed successfully!")
        print("\nAdvanced AI features are now available:")
        print("  • LSTM Deep Learning Models")
        print("  • Facebook Prophet Seasonal Forecasting")
        print("  • XGBoost Gradient Boosting")
        print("  • Ensemble Predictions")
        print("\nYou can now use the enhanced ML dashboard with:")
        print("  • Advanced AI Predictions")
        print("  • AI-Powered Insights & Recommendations")
        print("  • Multi-Model Ensemble Forecasting")
    else:
        print("\n⚠️  Some packages failed to install.")
        print("The system will fall back to basic ML models for missing packages.")
        print("\nTo manually install missing packages:")
        print("  pip install tensorflow prophet xgboost")
    
    print("\n🚀 Ready to enhance your database monitoring with AI!")

if __name__ == "__main__":
    main() 