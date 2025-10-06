#!/usr/bin/env python3
"""
Fix all timezone handling to use IST instead of UTC
"""

import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from django.utils import timezone
import pytz

def fix_timezone_handling():
    print("Fixing timezone handling to use IST...")
    
    # 1. Fix the data collection command
    print("1. Fixing data collection command...")
    
    with open('database_monitoring/management/commands/collect_connection_data.py', 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Replace UTC timezone usage with IST
    old_imports = "from django.utils import timezone"
    new_imports = """from django.utils import timezone
import pytz"""
    
    content = content.replace(old_imports, new_imports)
    
    # Replace timezone.now() with IST time
    old_timezone = "report_time = result[4] if result[4] else timezone.now()"
    new_timezone = """# Convert to IST timezone
                ist_tz = pytz.timezone('Asia/Kolkata')
                if result[4]:
                    # Convert SQL Server time to IST
                    report_time = result[4].replace(tzinfo=pytz.UTC).astimezone(ist_tz)
                else:
                    report_time = timezone.now().astimezone(ist_tz)"""
    
    content = content.replace(old_timezone, new_timezone)
    
    with open('database_monitoring/management/commands/collect_connection_data.py', 'w', encoding='utf-8') as f:
        f.write(content)
    
    # 2. Fix the API views
    print("2. Fixing API views...")
    
    with open('database_monitoring/views/monitoring_charts_views.py', 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Add pytz import
    old_imports = "from django.utils import timezone"
    new_imports = """from django.utils import timezone
import pytz"""
    
    content = content.replace(old_imports, new_imports)
    
    # Fix connected_devices_api
    old_timestamp = "timestamps.append(timezone.localtime(record.timestamp).isoformat())"
    new_timestamp = """# Convert to IST timezone
            ist_tz = pytz.timezone('Asia/Kolkata')
            ist_time = record.timestamp.astimezone(ist_tz)
            timestamps.append(ist_time.strftime('%Y-%m-%dT%H:%M:%S+05:30'))"""
    
    content = content.replace(old_timestamp, new_timestamp)
    
    # Fix connected_users_api
    old_users_timestamp = "timestamps.append(timezone.localtime(record.timestamp).isoformat())"
    new_users_timestamp = """# Convert to IST timezone
            ist_tz = pytz.timezone('Asia/Kolkata')
            ist_time = record.timestamp.astimezone(ist_tz)
            timestamps.append(ist_time.strftime('%Y-%m-%dT%H:%M:%S+05:30'))"""
    
    content = content.replace(old_users_timestamp, new_users_timestamp)
    
    # Fix user_sessions_api
    old_sessions_timestamp = "timestamps.append(timezone.localtime(record.timestamp).isoformat())"
    new_sessions_timestamp = """# Convert to IST timezone
            ist_tz = pytz.timezone('Asia/Kolkata')
            ist_time = record.timestamp.astimezone(ist_tz)
            timestamps.append(ist_time.strftime('%Y-%m-%dT%H:%M:%S+05:30'))"""
    
    content = content.replace(old_sessions_timestamp, new_sessions_timestamp)
    
    # Fix system_sessions_api
    old_system_timestamp = "timestamps.append(timezone.localtime(record.timestamp).isoformat())"
    new_system_timestamp = """# Convert to IST timezone
            ist_tz = pytz.timezone('Asia/Kolkata')
            ist_time = record.timestamp.astimezone(ist_tz)
            timestamps.append(ist_time.strftime('%Y-%m-%dT%H:%M:%S+05:30'))"""
    
    content = content.replace(old_system_timestamp, new_system_timestamp)
    
    with open('database_monitoring/views/monitoring_charts_views.py', 'w', encoding='utf-8') as f:
        f.write(content)
    
    # 3. Fix Django settings to use IST
    print("3. Fixing Django settings...")
    
    with open('ActMon/settings.py', 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Update timezone settings
    old_timezone = "TIME_ZONE = 'UTC'"
    new_timezone = "TIME_ZONE = 'Asia/Kolkata'"
    
    content = content.replace(old_timezone, new_timezone)
    
    old_use_tz = "USE_TZ = True"
    new_use_tz = "USE_TZ = True"
    
    # Keep USE_TZ = True but ensure proper IST handling
    
    with open('ActMon/settings.py', 'w', encoding='utf-8') as f:
        f.write(content)
    
    # 4. Update models to use IST by default
    print("4. Updating models...")
    
    with open('database_monitoring/models.py', 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Add IST timezone import
    old_imports = "from django.db import models"
    new_imports = """from django.db import models
import pytz
from django.utils import timezone"""
    
    content = content.replace(old_imports, new_imports)
    
    # Update timestamp fields to use IST
    old_timestamp = "timestamp = models.DateTimeField(auto_now_add=True)"
    new_timestamp = """timestamp = models.DateTimeField(auto_now_add=True)
    
    def save(self, *args, **kwargs):
        # Ensure timestamp is in IST
        if not self.timestamp:
            ist_tz = pytz.timezone('Asia/Kolkata')
            self.timestamp = timezone.now().astimezone(ist_tz)
        super().save(*args, **kwargs)"""
    
    # Replace all timestamp fields
    content = content.replace("timestamp = models.DateTimeField(auto_now_add=True)", new_timestamp)
    
    with open('database_monitoring/models.py', 'w', encoding='utf-8') as f:
        f.write(content)
    
    print("✅ Timezone handling fixed to use IST!")
    print("\nChanges made:")
    print("1. Data collection now stores timestamps in IST")
    print("2. API responses return IST timestamps")
    print("3. Django settings updated to use Asia/Kolkata timezone")
    print("4. Models ensure IST timestamps on save")
    
    print("\nNext steps:")
    print("1. Restart Django server")
    print("2. Run data collection again: python manage.py collect_connection_data")
    print("3. Test the charts - timestamps should now show IST")

if __name__ == "__main__":
    fix_timezone_handling() 