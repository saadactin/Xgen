#!/usr/bin/env python3
"""
Check monitoring targets and locations in the database
"""
import os
import sys
import django

# Setup Django
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from database_monitoring.models import URLMonitoringTarget, MonitoringLocation, URLBaseline

def check_targets():
    """Check what monitoring targets exist and their assignments"""
    
    print("🎯 ERP Monitor - Target Analysis")
    print("=" * 40)
    
    # Check monitoring targets
    targets = URLMonitoringTarget.objects.all()
    print(f"\n📊 Total Monitoring Targets: {targets.count()}")
    
    if targets.count() == 0:
        print("❌ NO MONITORING TARGETS FOUND!")
        print("   This is why agents show 'No targets to monitor'")
        print("\n💡 To fix this:")
        print("   1. Run: python add_new_url_target.py")
        print("   2. Or add targets via Django admin")
        return
    
    print("\n📋 Monitoring Targets:")
    for target in targets:
        print(f"   • {target.name}")
        print(f"     URL: {target.url}")
        print(f"     Method: {target.method}")
        print(f"     Expected Status: {target.expected_status_code}")
        
        # Check assigned locations via baselines
        baselines = URLBaseline.objects.filter(target=target)
        if baselines.exists():
            location_names = [baseline.location.name for baseline in baselines]
            print(f"     Assigned Locations: {', '.join(location_names)}")
        else:
            print(f"     Assigned Locations: None")
        
        print(f"     Active: {target.is_active}")
        print()
    
    # Check monitoring locations
    locations = MonitoringLocation.objects.all()
    print(f"\n📍 Total Monitoring Locations: {locations.count()}")
    
    if locations.count() == 0:
        print("❌ NO MONITORING LOCATIONS FOUND!")
        print("   Agents need to register first")
        return
    
    print("\n🏢 Monitoring Locations:")
    for location in locations:
        print(f"   • {location.name}")
        print(f"     ID: {location.id}")
        print(f"     City: {location.city}")
        print(f"     Country: {location.country}")
        print(f"     Last Heartbeat: {location.last_heartbeat}")
        print(f"     Active: {location.is_active}")
        
        # Count assigned targets via baselines
        assigned_baselines = URLBaseline.objects.filter(location=location)
        print(f"     Assigned Targets: {assigned_baselines.count()}")
        for baseline in assigned_baselines:
            print(f"       - {baseline.target.name} ({baseline.target.url})")
        print()
    
    # Analysis
    print("\n🔍 Analysis:")
    
    # Check for targets without locations (no baselines)
    orphaned_targets = []
    for target in targets:
        if not URLBaseline.objects.filter(target=target).exists():
            orphaned_targets.append(target)
    
    if orphaned_targets:
        print(f"⚠️  {len(orphaned_targets)} targets have no assigned location:")
        for target in orphaned_targets:
            print(f"     - {target.name} ({target.url})")
    
    # Check for locations without targets
    empty_locations = []
    for location in locations:
        if URLBaseline.objects.filter(location=location).count() == 0:
            empty_locations.append(location)
    
    if empty_locations:
        print(f"⚠️  {len(empty_locations)} locations have no assigned targets:")
        for location in empty_locations:
            print(f"     - {location.name} (ID: {location.id})")
    
    # Recommendations
    print(f"\n💡 Recommendations:")
    if targets.count() == 0:
        print("   1. Add monitoring targets: python add_new_url_target.py")
    elif orphaned_targets:
        print("   1. Assign targets to locations via Django admin")
    elif empty_locations:
        print("   1. Either assign existing targets to agent locations")
        print("   2. Or create new targets for specific locations")
    else:
        print("   ✅ Configuration looks good!")
        print("   🔄 Restart agents to pick up targets")

if __name__ == "__main__":
    check_targets() 