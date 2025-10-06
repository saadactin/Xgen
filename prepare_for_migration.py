#!/usr/bin/env python3
"""
ActMon Migration Preparation Script

This script prepares your ActMon system for migration to a different server/database
by cleaning up server-specific data and creating necessary backups.
"""
import os
import sys
import django
import shutil
import json
from pathlib import Path
from datetime import datetime

# Setup Django
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

def backup_configurations():
    """Backup current configurations"""
    print("📁 Backing up configurations...")
    
    backup_dir = Path(f"migration_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}")
    backup_dir.mkdir(exist_ok=True)
    
    # Backup agent configurations
    if Path('agents').exists():
        shutil.copytree('agents', backup_dir / 'agents', dirs_exist_ok=True)
        print(f"✅ Backed up agent configs to {backup_dir}/agents")
    
    # Backup portable agent if exists
    if Path('portable_agent').exists():
        portable_backup = backup_dir / 'portable_agent'
        portable_backup.mkdir(exist_ok=True)
        
        config_files = ['erp_monitor_config.ini', 'erp_monitor_config_manual_example.ini']
        for config_file in config_files:
            src = Path('portable_agent') / config_file
            if src.exists():
                shutil.copy2(src, portable_backup / config_file)
        print(f"✅ Backed up portable agent configs to {portable_backup}")
    
    return backup_dir

def export_database_configurations():
    """Export database server configurations"""
    print("🗃️ Exporting database configurations...")
    
    try:
        from database_monitoring.models import DatabaseServer
        
        servers = DatabaseServer.objects.all()
        server_configs = []
        
        for server in servers:
            config = {
                'name': server.name,
                'hostname': server.hostname,
                'port': server.port,
                'environment': server.environment,
                'location': server.location,
                'description': server.description,
                # Note: Excluding sensitive data like passwords
            }
            server_configs.append(config)
        
        with open('server_configurations.json', 'w', encoding='utf-8') as f:
            json.dump(server_configs, f, indent=2)
        
        print(f"✅ Exported {len(server_configs)} server configurations")
        return server_configs
        
    except Exception as e:
        print(f"⚠️ Could not export database configurations: {e}")
        return []

def clean_ml_models():
    """Remove server-specific ML model files"""
    print("🧹 Cleaning ML model files...")
    
    ml_models_dir = Path('ml_models')
    if not ml_models_dir.exists():
        print("ℹ️ No ml_models directory found")
        return
    
    model_files_removed = 0
    
    # Remove all .joblib files (server-specific models)
    for model_file in ml_models_dir.rglob('*.joblib'):
        print(f"🗑️ Removing {model_file}")
        model_file.unlink()
        model_files_removed += 1
    
    print(f"✅ Removed {model_files_removed} ML model files")
    
    # Keep directory structure for new models
    for subdir in ['advanced', 'alerts', 'anomaly', 'query_analysis']:
        (ml_models_dir / subdir).mkdir(exist_ok=True)

def create_migration_instructions(backup_dir, server_configs):
    """Create migration instructions file"""
    print("📝 Creating migration instructions...")
    
    instructions = f"""# ActMon Migration Instructions

Generated on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
Backup Directory: {backup_dir}
Environment: Linux Server

## 1. Pre-Migration Backup Status
- ✅ Agent configurations backed up
- ✅ Database configurations exported  
- ✅ ML models cleaned for fresh start

## 2. Exported Server Configurations
Found {len(server_configs)} database servers to migrate:

"""
    
    for i, config in enumerate(server_configs, 1):
        instructions += f"""### Server {i}: {config['name']}
- Hostname: {config['hostname']}:{config['port']}
- Environment: {config['environment']}
- Location: {config['location']}

"""
    
    instructions += """## 3. Migration Steps for New Environment

### A. Database Setup
1. Set up new Django database in settings.py
2. Run: `python manage.py migrate`
3. Create superuser: `python manage.py createsuperuser`

### B. Agent Configuration (Linux)
1. Update agent config files with new server details:
   ```bash
   # Edit Linux agent config
   nano agents/linux/erp_monitor_config.ini
   
   [server]
   url = http://NEW_SERVER_IP:8000
   api_key = NEW_API_KEY
   
   [location]
   id = new-location-uuid
   name = New Server Location
   ```

### C. Model Retraining
1. Deploy agents to new environment
2. Wait 24-48 hours for data collection
3. Run: `python manage.py retrain_all_models --force`

### D. Verification
1. Check agent connectivity
2. Verify data collection
3. Test ML predictions
4. Set appropriate alert thresholds

## 4. Linux-Specific Migration Notes

### Environment Setup
```bash
# Activate virtual environment if using one
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Set permissions for agent scripts
chmod +x agents/linux/erp_monitor_linux.py
chmod +x agents/linux/install.sh
```

### Service Configuration
```bash
# If using systemd service
sudo systemctl stop actmon-agent
sudo systemctl disable actmon-agent

# Update service file with new server details
sudo nano /etc/systemd/system/actmon-agent.service

# Reload and restart
sudo systemctl daemon-reload
sudo systemctl enable actmon-agent
sudo systemctl start actmon-agent
```

## 5. Critical Reminders for Linux Migration

⚠️ **Different Server = Different Patterns**
- CPU usage patterns will be unique to new hardware
- Memory baselines depend on RAM capacity  
- Database workload patterns will vary
- Network latency characteristics differ

⚠️ **Don't Copy Thresholds**
- Let system auto-calculate new baselines
- Monitor for first week before enabling alerts
- Gradually tune thresholds based on new patterns

⚠️ **Model Training Time**
- Need minimum 100 data points per model
- 24-48 hours for basic patterns
- 1 week for stable predictions
- Better accuracy with more data

## 6. Linux Migration Commands

### Check agent connectivity
```bash
python3 -c "
import os, sys, django
sys.path.append('.')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()
from monitoring.models import MonitoringLocation
for l in MonitoringLocation.objects.all():
    print(f'{l.name}: {l.last_heartbeat}')
"
```

### Force retrain all models
```bash
python3 manage.py retrain_all_models --force
```

### Check data collection
```bash
python3 -c "
import os, sys, django
sys.path.append('.')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()
from database_monitoring.models import SQLServerMetrics
print(f'Total metrics: {SQLServerMetrics.objects.count()}')
"
```

### Monitor agent logs
```bash
# Check agent logs
tail -f agents/linux/erp_monitor.log

# Check system service logs (if using systemd)
sudo journalctl -u actmon-agent -f
```

## 7. Post-Migration Checklist

- [ ] Database migrated and running
- [ ] All agent configs updated
- [ ] Agents connecting successfully
- [ ] Data collection active (24-48 hours)
- [ ] ML models retrained
- [ ] Dashboard showing new data
- [ ] Alerts configured appropriately
- [ ] System monitoring stable

Good luck with your Linux migration! 🚀
"""
    
    with open('MIGRATION_INSTRUCTIONS.md', 'w', encoding='utf-8') as f:
        f.write(instructions)
    
    print("✅ Created MIGRATION_INSTRUCTIONS.md")

def main():
    """Main migration preparation function"""
    print("🚀 ActMon Migration Preparation (Linux)")
    print("=" * 50)
    
    # 1. Backup configurations
    backup_dir = backup_configurations()
    
    # 2. Export database configs
    server_configs = export_database_configurations()
    
    # 3. Clean ML models
    clean_ml_models()
    
    # 4. Create instructions
    create_migration_instructions(backup_dir, server_configs)
    
    print("\n🎉 Migration preparation complete!")
    print(f"📁 Backup created: {backup_dir}")
    print("📝 Read MIGRATION_INSTRUCTIONS.md for next steps")
    print("\n💡 Key Points for Linux:")
    print("   - ML models cleaned (will retrain on new server)")
    print("   - Configurations backed up safely")
    print("   - Server details exported for reference")
    print("   - Linux-specific instructions included")
    print("   - Ready for deployment to new environment")

if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"❌ Error during migration preparation: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1) 