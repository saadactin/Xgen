#!/usr/bin/env python
"""
Script to check location data in the database
"""
import os
import sys
import django

# Add the project directory to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from database_monitoring.models import MonitoringLocation

def check_location_data():
    """Check location data in the database"""
    
    location_id = 'a3aabf8a-4ba2-49ae-9123-e05252555c8e'
    
    try:
        location = MonitoringLocation.objects.get(id=location_id)
        
        print(f"📍 Location Data in Database:")
        print(f"   Name: {location.name}")
        print(f"   City: {location.city}")
        print(f"   Country: {location.country}")
        print(f"   Latitude: {location.latitude}")
        print(f"   Longitude: {location.longitude}")
        print(f"   Last Heartbeat: {location.last_heartbeat}")
        print(f"   Is Active: {location.is_active}")
        
        # Check if location name matches city
        if location.city and location.city in location.name:
            print(f"✅ Location name matches detected city: {location.city}")
        else:
            print(f"⚠️  Location name doesn't match city: {location.city}")
            
    except MonitoringLocation.DoesNotExist:
        print(f"❌ Location with ID {location_id} not found in database")
    except Exception as e:
        print(f"❌ Error checking location data: {str(e)}")

if __name__ == "__main__":
    check_location_data() 