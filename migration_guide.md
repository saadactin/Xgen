# ActMon Migration Guide
## Moving to Different Server/Database

### 🔄 **Pre-Migration Checklist**

#### 1. **Backup Current System**
```bash
# Backup Django database
python manage.py dumpdata > actmon_backup.json

# Backup ML models
tar -czf ml_models_backup.tar.gz ml_models/

# Backup configuration files
cp -r agents/ agents_backup/
```

#### 2. **Export Configuration Data**
```bash
# Export server configurations (without sensitive data)
python manage.py dumpdata database_monitoring.DatabaseServer --indent 2 > servers_config.json

# Export monitoring targets
python manage.py dumpdata monitoring.URLMonitoringTarget --indent 2 > targets_config.json
```

### 🛠 **Migration Steps**

#### 1. **Clean ML Models Directory**
- Remove all server-specific model files
- Keep only the Python ML code files
- Let system retrain models for new servers

#### 2. **Update Database Connections**
- Modify `settings.py` for new database
- Update agent configuration files
- Change server URLs in agent configs

#### 3. **Agent Configuration Updates**
```ini
[server]
# Update to new ActMon server
url = http://NEW_SERVER_IP:8000
api_key = NEW_API_KEY

[location]
# Configure new location if different
id = new-location-uuid
name = New Server Location
```

#### 4. **Database Schema Migration**
```bash
# Run migrations on new database
python manage.py migrate

# Create superuser for new system
python manage.py createsuperuser
```

### 🤖 **ML Model Strategy**

#### **Option A: Clean Start (Recommended)**
1. Delete all existing model files
2. Let system collect data for 24-48 hours
3. Retrain all models with new server data
4. Better accuracy for new environment

#### **Option B: Transfer Base Models**
1. Keep basic forecasting algorithms
2. Retrain with new server's baseline data
3. Faster initial setup but may have accuracy issues

### 🔧 **Post-Migration Tasks**

#### 1. **Verify Data Collection**
```bash
# Check if agents are connecting
python -c "
from monitoring.models import MonitoringLocation
locations = MonitoringLocation.objects.all()
for loc in locations:
    print(f'{loc.name}: Last seen {loc.last_heartbeat}')
"
```

#### 2. **Retrain ML Models**
```bash
# Force retrain all models for new servers
python manage.py retrain_all_models --force
```

#### 3. **Update Baseline Thresholds**
- CPU usage patterns will be different
- Memory usage baselines need adjustment
- Connection limits vary by server

### ⚠ **Critical Considerations**

#### **Server Hardware Differences**
- Different CPU cores affect usage percentages
- RAM capacity changes memory thresholds
- Storage performance impacts disk metrics

#### **Database Workload Patterns**
- Different applications = different query patterns
- Varying user connection patterns
- Different peak usage times

#### **Network Environment**
- Different latency characteristics
- Bandwidth limitations
- Security configurations

### 🎯 **Best Practices for New Environment**

#### 1. **Gradual Deployment**
```bash
# Start with monitoring only (no alerts)
# Collect 48-72 hours of baseline data
# Gradually enable alerting as patterns emerge
```

#### 2. **Custom Thresholds**
- Don't copy thresholds from old server
- Let system auto-calculate baselines
- Manually adjust after observing patterns

#### 3. **Model Training Schedule**
```python
# Set up automatic retraining for new environment
# Models should retrain after sufficient data collection
# Monitor model accuracy and adjust as needed
```

### 📋 **Migration Checklist**

- [ ] Backup current system completely
- [ ] Export configurations (servers, targets, locations)
- [ ] Set up new database and run migrations
- [ ] Update all agent configurations
- [ ] Delete old ML model files
- [ ] Deploy agents to new environment
- [ ] Verify data collection (24-48 hours)
- [ ] Retrain all ML models
- [ ] Set up appropriate alerting thresholds
- [ ] Test end-to-end monitoring functionality
- [ ] Monitor system for first week closely

### 🚀 **Quick Migration Script**

```python
#!/usr/bin/env python
"""
Quick migration helper script
"""
import os
import shutil
from pathlib import Path

def clean_ml_models():
    """Remove server-specific model files"""
    ml_models_dir = Path('ml_models')
    if ml_models_dir.exists():
        # Keep directory structure, remove model files
        for model_file in ml_models_dir.rglob('*.joblib'):
            model_file.unlink()
        print("✅ Cleaned ML model files")

def backup_configs():
    """Backup configuration files"""
    shutil.copytree('agents', 'agents_backup', dirs_exist_ok=True)
    print("✅ Backed up agent configurations")

if __name__ == "__main__":
    print("🔄 Starting ActMon Migration Cleanup")
    backup_configs()
    clean_ml_models()
    print("🎉 Migration cleanup complete!")
    print("💡 Next: Update database settings and agent configs")
```

### 📞 **Troubleshooting Common Issues**

#### **Agents Not Connecting**
- Check network connectivity to new server
- Verify API keys are correct
- Ensure firewall allows agent connections

#### **ML Models Not Training**
- Insufficient data collected (need 100+ points)
- Database schema differences
- Missing required metrics

#### **Poor Prediction Accuracy**
- Models trained on different hardware patterns
- Need more time to collect representative data
- Consider different model parameters for new environment

### 🎯 **Success Metrics**

After migration, verify:
- [ ] All agents reporting data regularly
- [ ] ML models showing reasonable accuracy (>70%)
- [ ] Alerts triggering appropriately
- [ ] Dashboard showing real-time data
- [ ] No connection timeout errors 