#!/usr/bin/env python
"""
Simple Server Alert Testing Script
Creates test alerts for different servers to verify alert display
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

def create_server_specific_alerts():
    """Create alerts for different servers"""
    print("🚀 Creating Server-Specific Test Alerts")
    print("=" * 50)
    
    # Get all active servers
    servers = DatabaseServer.objects.filter(is_active=True)
    print(f"Found {servers.count()} active servers")
    
    for i, server in enumerate(servers):
        print(f"\n📊 Creating alerts for server: {server.name}")
        
        # Create different types of alerts for each server
        alert_types = [
            {
                'alert_type': 'high_cpu',
                'severity': 'critical',
                'title': f'Critical CPU Usage - {server.name}',
                'description': f'CPU usage has reached 95% on {server.name}. Immediate attention required.',
                'threshold_value': 90.0,
                'current_value': 95.0
            },
            {
                'alert_type': 'memory_pressure',
                'severity': 'high',
                'title': f'Memory Pressure - {server.name}',
                'description': f'Memory usage is high at 88% on {server.name}.',
                'threshold_value': 85.0,
                'current_value': 88.0
            },
            {
                'alert_type': 'connection_limit',
                'severity': 'medium',
                'title': f'Connection Limit - {server.name}',
                'description': f'Connection usage approaching limit on {server.name}.',
                'threshold_value': 80.0,
                'current_value': 82.0
            }
        ]
        
        for alert_data in alert_types:
            alert = DatabaseAlert.objects.create(
                server=server,
                **alert_data
            )
            print(f"  ✅ Created {alert.severity} alert: {alert.title}")
    
    # Create system alerts for different servers
    system_servers = ['Web-Server-01', 'DB-Server-01', 'App-Server-01', 'Monitoring-Server']
    
    for server_name in system_servers:
        alert = Alert.objects.create(
            title=f'System Alert - {server_name}',
            message=f'This is a test system alert for {server_name}. Created at {timezone.now()}',
            level='warning',
            server_name=server_name
        )
        print(f"  ✅ Created system alert for {server_name}")

def show_alert_summary():
    """Show summary of all alerts"""
    print("\n📊 Alert Summary:")
    print("=" * 30)
    
    # Database alerts by server
    servers = DatabaseServer.objects.filter(is_active=True)
    for server in servers:
        alerts = DatabaseAlert.objects.filter(server=server, status='active')
        critical = alerts.filter(severity='critical').count()
        high = alerts.filter(severity='high').count()
        medium = alerts.filter(severity='medium').count()
        
        print(f"\n{server.name}:")
        print(f"  Critical: {critical}, High: {high}, Medium: {medium}")
        
        # Show recent alerts
        recent = alerts.order_by('-created_at')[:2]
        for alert in recent:
            print(f"    - {alert.title} ({alert.severity})")
    
    # System alerts
    system_alerts = Alert.objects.filter(resolved_at__isnull=True)
    print(f"\nSystem Alerts: {system_alerts.count()} total")
    recent_system = system_alerts.order_by('-created_at')[:3]
    for alert in recent_system:
        print(f"  - {alert.title} ({alert.level}) - {alert.server_name}")

def cleanup_test_alerts():
    """Clean up test alerts"""
    print("\n🧹 Cleaning up test alerts...")
    
    # Clean up database alerts with test titles
    test_db_alerts = DatabaseAlert.objects.filter(
        title__icontains='Critical CPU Usage'
    ) | DatabaseAlert.objects.filter(
        title__icontains='Memory Pressure'
    ) | DatabaseAlert.objects.filter(
        title__icontains='Connection Limit'
    )
    
    db_count = test_db_alerts.count()
    if db_count > 0:
        test_db_alerts.delete()
        print(f"✅ Deleted {db_count} test database alerts")
    
    # Clean up system alerts with test titles
    test_system_alerts = Alert.objects.filter(
        title__icontains='System Alert -'
    )
    
    system_count = test_system_alerts.count()
    if system_count > 0:
        test_system_alerts.delete()
        print(f"✅ Deleted {system_count} test system alerts")

def main():
    import argparse
    
    parser = argparse.ArgumentParser(description='Test alerts for different servers')
    parser.add_argument('--cleanup', action='store_true', help='Clean up test alerts')
    parser.add_argument('--summary', action='store_true', help='Show alert summary only')
    
    args = parser.parse_args()
    
    if args.cleanup:
        cleanup_test_alerts()
    elif args.summary:
        show_alert_summary()
    else:
        create_server_specific_alerts()
        show_alert_summary()
        
        print("\n✅ Test alerts created successfully!")
        print("\n📋 To test on different servers:")
        print("1. Run this script on each server")
        print("2. Check the dashboard for alerts")
        print("3. Verify alerts appear in the right panel")
        print("4. Test acknowledgment functionality")

if __name__ == "__main__":
    main() 