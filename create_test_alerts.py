#!/usr/bin/env python
"""
Test Alert Creation Script
This script creates test alerts to verify the alert system is working.
"""

import os
import sys
import django
from datetime import datetime, timedelta

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from monitoring.models import Alert, User
from database_monitoring.models import DatabaseAlert, DatabaseServer

def create_system_alerts():
    """Create test system alerts"""
    print("🔔 Creating test system alerts...")
    
    # Create different types of system alerts
    alerts_data = [
        {
            'title': 'High CPU Usage Detected',
            'message': 'CPU usage has exceeded 80% threshold on server-01',
            'level': 'warning',
            'server_name': 'server-01'
        },
        {
            'title': 'Database Connection Failed',
            'message': 'Unable to connect to database server db-01',
            'level': 'critical',
            'server_name': 'db-01'
        },
        {
            'title': 'Disk Space Low',
            'message': 'Disk usage is at 85% on storage-server',
            'level': 'error',
            'server_name': 'storage-server'
        },
        {
            'title': 'System Backup Completed',
            'message': 'Daily backup completed successfully',
            'level': 'info',
            'server_name': 'backup-server'
        }
    ]
    
    created_alerts = []
    for alert_data in alerts_data:
        try:
            alert = Alert.objects.create(**alert_data)
            created_alerts.append(alert)
            print(f"✅ Created system alert: {alert.title} ({alert.level})")
        except Exception as e:
            print(f"❌ Failed to create system alert '{alert_data['title']}': {e}")
    
    return created_alerts

def create_database_alerts():
    """Create test database alerts"""
    print("\n🔔 Creating test database alerts...")
    
    # Get available servers
    servers = DatabaseServer.objects.filter(is_active=True)
    if not servers.exists():
        print("⚠️ No database servers found. Creating a test server...")
        try:
            from database_monitoring.models import DatabaseType
            db_type, created = DatabaseType.objects.get_or_create(
                name='sqlserver',
                defaults={
                    'display_name': 'Microsoft SQL Server',
                    'driver_class': 'pyodbc',
                    'default_port': 1433
                }
            )
            
            # Create a test server
            test_server = DatabaseServer.objects.create(
                name='Test SQL Server',
                hostname='test-server.local',
                port=1433,
                database_type=db_type,
                username='test_user',
                password='test_password',
                environment='testing',
                status='online',
                created_by=User.objects.first() or User.objects.create_user(
                    username='testadmin',
                    password='testpass123',
                    role='admin'
                )
            )
            servers = [test_server]
            print(f"✅ Created test server: {test_server.name}")
        except Exception as e:
            print(f"❌ Failed to create test server: {e}")
            return []
    
    # Create different types of database alerts
    alerts_data = [
        {
            'alert_type': 'high_cpu',
            'severity': 'critical',
            'title': 'Database CPU Usage Critical',
            'description': 'CPU usage has reached 95% on database server',
            'threshold_value': 90.0,
            'current_value': 95.5
        },
        {
            'alert_type': 'connection_limit',
            'severity': 'high',
            'title': 'Connection Pool Exhausted',
            'description': 'Database connection pool is at maximum capacity',
            'threshold_value': 100,
            'current_value': 100
        },
        {
            'alert_type': 'slow_queries',
            'severity': 'medium',
            'title': 'Slow Query Detection',
            'description': 'Multiple queries taking longer than 5 seconds detected',
            'threshold_value': 5.0,
            'current_value': 8.2
        },
        {
            'alert_type': 'disk_space',
            'severity': 'warning',
            'title': 'Database Disk Space Low',
            'description': 'Database disk space is running low',
            'threshold_value': 20.0,
            'current_value': 15.5
        }
    ]
    
    created_alerts = []
    for i, alert_data in enumerate(alerts_data):
        try:
            server = servers[i % len(servers)]
            alert = DatabaseAlert.objects.create(
                server=server,
                **alert_data
            )
            created_alerts.append(alert)
            print(f"✅ Created database alert: {alert.title} ({alert.severity}) on {server.name}")
        except Exception as e:
            print(f"❌ Failed to create database alert '{alert_data['title']}': {e}")
    
    return created_alerts

def verify_alerts_in_dashboard():
    """Verify that alerts appear in the dashboard"""
    print("\n🔍 Verifying alerts in dashboard...")
    
    try:
        # Check system alerts
        system_alerts = Alert.objects.filter(resolved_at__isnull=True)
        print(f"✅ Active system alerts: {system_alerts.count()}")
        
        # Check database alerts
        db_alerts = DatabaseAlert.objects.filter(status='active')
        print(f"✅ Active database alerts: {db_alerts.count()}")
        
        # Check if they would appear in dashboard
        recent_system_alerts = system_alerts.order_by('-created_at')[:5]
        recent_db_alerts = db_alerts.order_by('-created_at')[:10]
        
        print(f"✅ Recent system alerts for dashboard: {recent_system_alerts.count()}")
        print(f"✅ Recent database alerts for dashboard: {recent_db_alerts.count()}")
        
        if recent_system_alerts:
            print("\n📋 Recent system alerts:")
            for alert in recent_system_alerts:
                print(f"   - {alert.title} ({alert.level})")
        
        if recent_db_alerts:
            print("\n📋 Recent database alerts:")
            for alert in recent_db_alerts:
                print(f"   - {alert.title} ({alert.severity}) - {alert.server.name}")
        
    except Exception as e:
        print(f"❌ Error verifying alerts: {e}")

def main():
    """Main function"""
    print("🚀 Test Alert Creation Tool")
    print("=" * 50)
    print(f"Timestamp: {datetime.now()}")
    
    # Create test alerts
    system_alerts = create_system_alerts()
    db_alerts = create_database_alerts()
    
    # Verify alerts
    verify_alerts_in_dashboard()
    
    print("\n" + "=" * 50)
    print("🏁 Test alert creation complete!")
    print(f"✅ Created {len(system_alerts)} system alerts")
    print(f"✅ Created {len(db_alerts)} database alerts")
    print("\nNow check your dashboard to see if the alerts appear:")
    print("1. Go to http://127.0.0.1:8000/dashboard/")
    print("2. Look for 'Recent System Alerts' section")
    print("3. Look for 'Recent Database Alerts' section")
    print("4. Verify that the test alerts are displayed")

if __name__ == "__main__":
    main() 