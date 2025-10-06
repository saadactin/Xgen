#!/usr/bin/env python
"""
Quick Alert Test Script
Simple script to quickly test alerts on any server
"""

import os
import sys
import django

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from django.utils import timezone
from monitoring.models import Alert
from database_monitoring.models import DatabaseAlert, DatabaseServer

def quick_test():
    """Quick test to create a few alerts"""
    print("🚀 Quick Alert Test")
    print("=" * 30)
    
    # Get server name from environment or use default
    server_name = os.environ.get('SERVER_NAME', 'Test-Server')
    
    # Create a system alert
    system_alert = Alert.objects.create(
        title=f'Quick Test Alert - {server_name}',
        message=f'This is a quick test alert from {server_name} at {timezone.now()}',
        level='warning',
        server_name=server_name
    )
    print(f"✅ Created system alert: {system_alert.title}")
    
    # Create a database alert if servers exist
    servers = DatabaseServer.objects.filter(is_active=True)
    if servers.exists():
        server = servers.first()
        db_alert = DatabaseAlert.objects.create(
            server=server,
            alert_type='quick_test',
            severity='high',
            title=f'Quick DB Test - {server.name}',
            description=f'Quick database alert test from {server_name}',
            threshold_value=80.0,
            current_value=85.0
        )
        print(f"✅ Created database alert: {db_alert.title}")
    else:
        print("⚠️  No active database servers found")
    
    # Show current alert counts
    system_count = Alert.objects.filter(resolved_at__isnull=True).count()
    db_count = DatabaseAlert.objects.filter(status='active').count()
    
    print(f"\n📊 Current Alert Counts:")
    print(f"  System Alerts: {system_count}")
    print(f"  Database Alerts: {db_count}")
    
    print(f"\n✅ Quick test completed for {server_name}!")
    print("Check your dashboard to see the alerts.")

def cleanup_quick_test():
    """Clean up quick test alerts"""
    print("🧹 Cleaning up quick test alerts...")
    
    # Clean up quick test alerts
    quick_system = Alert.objects.filter(title__icontains='Quick Test Alert')
    system_count = quick_system.count()
    if system_count > 0:
        quick_system.delete()
        print(f"✅ Deleted {system_count} quick test system alerts")
    
    quick_db = DatabaseAlert.objects.filter(title__icontains='Quick DB Test')
    db_count = quick_db.count()
    if db_count > 0:
        quick_db.delete()
        print(f"✅ Deleted {db_count} quick test database alerts")

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == '--cleanup':
        cleanup_quick_test()
    else:
        quick_test() 