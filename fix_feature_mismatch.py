#!/usr/bin/env python3
"""
Fix ML model feature mismatch by cleaning incompatible models
"""
import os
import glob
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

def clean_ml_models():
    """Remove all ML model files to force retraining with correct features"""
    print("🧹 Fixing ML model feature mismatch...")
    
    # Find all .joblib files
    model_files = []
    for root, dirs, files in os.walk('ml_models'):
        for file in files:
            if file.endswith('.joblib'):
                model_files.append(os.path.join(root, file))
    
    if not model_files:
        print("✅ No model files found")
        return
    
    print(f"📂 Found {len(model_files)} model files to clean:")
    deleted_count = 0
    
    for file in model_files:
        try:
            os.remove(file)
            deleted_count += 1
            print(f"🗑️ Deleted: {file}")
        except Exception as e:
            print(f"❌ Failed to delete {file}: {e}")
    
    print(f"\n✅ Cleaned {deleted_count} model files")
    print("💡 Feature mismatch resolved! Models will be retrained automatically.")
    print("\nNext steps:")
    print("1. Visit the ML dashboard in your browser")
    print("2. Click 'Train Models' button")
    print("3. Models will be trained with correct feature counts")

if __name__ == '__main__':
    clean_ml_models() 