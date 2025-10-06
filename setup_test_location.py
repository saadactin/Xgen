#!/usr/bin/env python
"""
Setup script to create test monitoring location and URLs for ERP monitoring
"""
import os
import sys
import django
import uuid

# Add the project directory to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from database_monitoring.models import (
    MonitoringLocation, URLMonitoringTarget, URLBaseline
)

def create_test_setup():
    """Create test location and monitoring targets"""
    
    print("🚀 Setting up ERP monitoring test environment...\n")
    
    # Create a test location
    location_id = str(uuid.uuid4())
    location = MonitoringLocation.objects.create(
        id=location_id,
        name="Test Office - Mumbai",
        city="Mumbai",
        country="India",
        region="Asia-Pacific",
        latitude=19.0760,
        longitude=72.8777,
        os_type="windows",
        is_active=True
    )
    
    print(f"✅ Created monitoring location:")
    print(f"   ID: {location.id}")
    print(f"   Name: {location.name}")
    print(f"   Location: {location.city}, {location.country}")
    print(f"   Coordinates: {location.latitude}, {location.longitude}")
    
    # Create test monitoring targets
    targets_data = [
        {
            'name': 'Google Homepage',
            'url': 'https://www.google.com',
            'description': 'Google homepage for basic connectivity test',
            'category': 'connectivity',
            'priority': 'medium'
        },
        {
            'name': 'GitHub API',
            'url': 'https://api.github.com',
            'description': 'GitHub API endpoint test',
            'category': 'api',
            'priority': 'high'
        },
        {
            'name': 'JSONPlaceholder API',
            'url': 'https://jsonplaceholder.typicode.com/posts/1',
            'description': 'Test REST API endpoint',
            'category': 'api',
            'priority': 'medium'
        }
    ]
    
    print(f"\n📋 Creating monitoring targets:")
    
    for target_data in targets_data:
        target = URLMonitoringTarget.objects.create(
            name=target_data['name'],
            url=target_data['url'],
            description=target_data['description'],
            method="GET",
            expected_status_code=200,
            category=target_data['category'],
            priority=target_data['priority'],
            is_active=True
        )
        
        # Create baseline for this target/location
        baseline = URLBaseline.objects.create(
            target=target,
            location=location,
            baseline_response_time_ms=1000.0,  # 1 second baseline
            warning_threshold_ms=2000.0,       # 2 seconds warning
            critical_threshold_ms=5000.0,      # 5 seconds critical
            confidence_level=0.95,
            sample_size=50,
            auto_update=True
        )
        
        print(f"   ✅ {target.name} - {target.url}")
        print(f"      Baseline: {baseline.baseline_response_time_ms}ms")
    
    # Create agent config file
    config_content = f"""[server]
url = http://127.0.0.1:8000
api_key = 
verify_ssl = false

[location]
id = {location_id}
name = {location.name}
city = {location.city}
country = {location.country}
latitude = {location.latitude}
longitude = {location.longitude}

[monitoring]
check_interval_seconds = 30
timeout_seconds = 15
heartbeat_interval_seconds = 60
max_retries = 3
"""
    
    config_file = "agents/windows/erp_monitor_config.ini"
    with open(config_file, 'w') as f:
        f.write(config_content)
    
    print(f"\n📝 Created agent configuration file: {config_file}")
    print(f"   Location ID: {location_id}")
    print(f"   Server URL: http://127.0.0.1:8000")
    
    print(f"\n🎉 Setup completed successfully!")
    print(f"\nNext steps:")
    print(f"1. Install agent dependencies: cd agents/windows && pip install -r requirements.txt")
    print(f"2. Run the agent: python agents/windows/erp_monitor_windows.py")
    print(f"3. Check the ERP dashboard at: http://127.0.0.1:8000/database/erp/")
    
    return location_id

if __name__ == "__main__":
    try:
        location_id = create_test_setup()
    except Exception as e:
        print(f"❌ Error during setup: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1) 