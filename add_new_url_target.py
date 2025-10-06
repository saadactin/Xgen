#!/usr/bin/env python
"""
Script to add a new URL monitoring target
"""
import os
import sys
import django

# Add the project directory to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from database_monitoring.models import (
    URLMonitoringTarget, URLBaseline, MonitoringLocation
)

def add_new_url_target():
    """Add a new URL monitoring target"""
    
    # Get the existing location (assuming it's the first active one)
    location = MonitoringLocation.objects.filter(is_active=True).first()
    
    if not location:
        print("❌ No active monitoring location found!")
        return
    
    print(f"📍 Using location: {location.name} ({location.city}, {location.country})")
    
    # Create the new target
    target = URLMonitoringTarget.objects.create(
        name='TTestas Website',
        url='http://ttestas.com',
        description='TTestas company website for monitoring',
        method='GET',
        expected_status_code=200,
        category='other',
        priority='medium',
        is_active=True
    )
    
    print(f"✅ Created new monitoring target:")
    print(f"   Name: {target.name}")
    print(f"   URL: {target.url}")
    print(f"   Method: {target.method}")
    print(f"   Expected Status: {target.expected_status_code}")
    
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
    
    print(f"📊 Created baseline:")
    print(f"   Baseline: {baseline.baseline_response_time_ms}ms")
    print(f"   Warning: {baseline.warning_threshold_ms}ms")
    print(f"   Critical: {baseline.critical_threshold_ms}ms")
    
    print(f"\n🎉 New URL target added successfully!")
    print(f"   The agent will automatically start monitoring this URL in the next cycle.")
    print(f"   You can view it in the ERP dashboard at: http://127.0.0.1:8000/database/erp/")

if __name__ == "__main__":
    try:
        add_new_url_target()
    except Exception as e:
        print(f"❌ Error adding URL target: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1) 