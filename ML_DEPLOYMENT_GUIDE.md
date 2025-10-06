# 🚀 ML Deployment Fix Guide

This guide helps you apply the ML forecasting fixes to other deployed machines.

## 🎯 Issues Fixed

- ✅ **sklearn warnings**: "X has feature names, but StandardScaler was fitted without feature names"
- ✅ **Missing confidence_intervals**: API errors about missing confidence_intervals key
- ✅ **Feature order mismatch**: "Feature names must be in the same order as they were in fit"

## 🔧 Quick Fix Options

### Option 1: Automated Script (Recommended)

Copy `deploy_ml_fixes.py` to your deployed machine and run:

```bash
# Navigate to your Django project directory
cd /path/to/your/ActMon

# Copy the fix script
# (upload deploy_ml_fixes.py to this directory)

# Run the fix script
python deploy_ml_fixes.py

# Restart your Django server
# For systemd:
sudo systemctl restart your-django-service

# For manual restart:
pkill -f "python.*manage.py.*runserver"
python manage.py runserver 0.0.0.0:8000
```

### Option 2: Manual File Updates

If you prefer manual updates, apply these changes:

#### 1. Fix `database_monitoring/ml/forecasting.py`

**Change 1** (around line 275):
```python
# OLD:
X_scaled = scaler.fit_transform(X)

# NEW:
X_df = df[feature_cols]  # Use DataFrame instead of numpy array
X_scaled = scaler.fit_transform(X_df)
```

**Change 2** (around line 475):
```python
# OLD:
available_feature_cols = [col for col in future_features.columns if col not in ['timestamp', target_column]]
X_future = future_features[available_feature_cols].values.reshape(1, -1)

# NEW:
# Use the EXACT same feature columns order as during training
if target_column in self.feature_schemas and self.feature_schemas[target_column]:
    feature_cols_ordered = self.feature_schemas[target_column]
else:
    feature_cols_ordered = [col for col in future_features.columns if col not in ['timestamp', target_column]]

# Ensure all required features are present, fill missing with 0
for col in feature_cols_ordered:
    if col not in future_features.columns:
        future_features[col] = 0

X_future_df = future_features[feature_cols_ordered]
```

**Change 3** (around line 487):
```python
# OLD:
X_future_scaled = self.scalers[target_column].transform(X_future)

# NEW:
X_future_scaled = self.scalers[target_column].transform(X_future_df)
```

**Change 4** (around line 520):
```python
# OLD:
predictions.append({
    'timestamp': future_time,
    'predicted_value': max(0, prediction),
    'metric': target_column
})

# NEW:
# Calculate simple confidence intervals (±10% for basic forecasting)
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
})
```

#### 2. Fix `database_monitoring/views/ml_views.py`

**Change** (around line 642):
```python
# OLD:
'confidence_intervals': [f['confidence_intervals'] for f in forecast_list]

# NEW:
'confidence_intervals': [f.get('confidence_intervals', {'upper': f['predicted_value'] * 1.1, 'lower': f['predicted_value'] * 0.9}) for f in forecast_list]
```

### Option 3: Git Patch (Advanced)

If you're using Git, create a patch from this machine:

```bash
# On the fixed machine (current)
git add database_monitoring/ml/forecasting.py database_monitoring/views/ml_views.py
git commit -m "Fix ML forecasting sklearn warnings and confidence_intervals"
git format-patch -1 HEAD --stdout > ml_fixes.patch

# Transfer ml_fixes.patch to other machines

# On other machines:
git apply ml_fixes.patch
```

## 🧹 Clean Old Models

After applying code fixes, clean old incompatible models:

```bash
# Navigate to project directory
cd /path/to/your/ActMon

# Backup old models (optional)
cp -r ml_models ml_models_backup

# Remove old models
rm -f ml_models/*.joblib

# Or use Django management command
python manage.py clean_ml_models
```

## 🤖 Retrain Models

Retrain all ML models with the new fixes:

```bash
# Method 1: Django management command
python manage.py clear_ml_cache

# Method 2: Manual retraining
python -c "
import os, django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from database_monitoring.models import DatabaseServer
from database_monitoring.ml.ml_service import MLService

ml_service = MLService()
for server in DatabaseServer.objects.filter(is_active=True):
    print(f'Training {server.name}...')
    ml_service.initialize_ml_for_server(server, force_retrain=True)
    print(f'✅ {server.name} trained')
"
```

## ✅ Verification

Test that fixes work properly:

```bash
# Test ML forecasting
python -c "
import os, django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from database_monitoring.models import DatabaseServer
from database_monitoring.ml.forecasting import PerformanceForecaster
from database_monitoring.ml.ml_service import MLService

server = DatabaseServer.objects.first()
if server:
    ml_service = MLService()
    recent_data = ml_service._get_recent_metrics(server, hours=24)
    
    forecaster = PerformanceForecaster()
    forecast = forecaster.forecast(server.id, recent_data, 'cpu_usage_percent', forecast_hours=3)
    
    if forecast and 'confidence_intervals' in forecast[0]:
        print('✅ ML forecasting working with confidence intervals')
    else:
        print('❌ ML forecasting failed')
else:
    print('❌ No servers found')
"
```

## 🔍 Check Logs

Monitor your Django logs for:
- ✅ **No sklearn warnings** about feature names
- ✅ **No errors** about missing confidence_intervals
- ✅ **Successful forecast generation**

## 📋 Deployment Checklist

- [ ] Code fixes applied
- [ ] Old models cleaned
- [ ] New models trained
- [ ] Django server restarted
- [ ] ML dashboard tested
- [ ] No warnings in logs
- [ ] Forecast API working
- [ ] Confidence intervals present

## 🚨 Troubleshooting

### Common Issues:

**"Feature mismatch" errors:**
- Delete all `.joblib` files in `ml_models/`
- Run `python manage.py clear_ml_cache`

**"Module not found" errors:**
- Ensure you're in the correct Django project directory
- Check virtual environment is activated

**"No servers found":**
- Add database servers through Django admin
- Ensure servers have `is_active=True`

**Permission errors:**
- Check file permissions on `ml_models/` directory
- Ensure Django process can write to `ml_models/`

## 🆘 Support

If you encounter issues:

1. Check the Django logs for detailed error messages
2. Verify all code changes were applied correctly
3. Ensure old models were completely removed
4. Try retraining models manually

## 🎉 Success Indicators

You'll know the fix worked when:
- ML dashboard loads without errors
- Forecast charts display properly
- No sklearn warnings in console/logs
- API responses include `confidence_intervals`
- Performance predictions work smoothly 