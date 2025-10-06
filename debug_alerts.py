#!/usr/bin/env python
"""
Alert System Diagnostic Script
This script helps diagnose alert system issues when moving to a different server.
"""

import os
import sys
import django
from datetime import datetime, timedelta

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from django.db import connection
from django.conf import settings
from monitoring.models import Alert, User
from database_monitoring.models import DatabaseAlert, DatabaseServer, DatabaseInstance

def check_database_connection():
    """Check if database connection is working"""
    print("🔍 Checking database connection...")
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            result = cursor.fetchone()
            if result[0] == 1:
                print("✅ Database connection successful")
                return True
    except Exception as e:
        print(f"❌ Database connection failed: {e}")
        return False

def check_models_exist():
    """Check if all required models exist in the database"""
    print("\n🔍 Checking if models exist in database...")
    
    models_to_check = [
        ('Alert', Alert),
        ('DatabaseAlert', DatabaseAlert),
        ('DatabaseServer', DatabaseServer),
        ('DatabaseInstance', DatabaseInstance),
        ('User', User),
    ]
    
    for model_name, model in models_to_check:
        try:
            count = model.objects.count()
            print(f"✅ {model_name}: {count} records found")
        except Exception as e:
            print(f"❌ {model_name}: Error - {e}")

def check_system_alerts():
    """Check system alerts"""
    print("\n🔍 Checking system alerts...")
    try:
        total_alerts = Alert.objects.count()
        active_alerts = Alert.objects.filter(resolved_at__isnull=True).count()
        critical_alerts = Alert.objects.filter(level='critical', resolved_at__isnull=True).count()
        
        print(f"✅ Total system alerts: {total_alerts}")
        print(f"✅ Active system alerts: {active_alerts}")
        print(f"✅ Critical system alerts: {critical_alerts}")
        
        # Show recent alerts
        recent_alerts = Alert.objects.filter(resolved_at__isnull=True).order_by('-created_at')[:5]
        if recent_alerts:
            print("\n📋 Recent system alerts:")
            for alert in recent_alerts:
                print(f"   - {alert.title} ({alert.level}) - {alert.created_at}")
        else:
            print("📋 No recent system alerts found")
            
    except Exception as e:
        print(f"❌ Error checking system alerts: {e}")

def check_database_alerts():
    """Check database alerts"""
    print("\n🔍 Checking database alerts...")
    try:
        total_db_alerts = DatabaseAlert.objects.count()
        active_db_alerts = DatabaseAlert.objects.filter(status='active').count()
        critical_db_alerts = DatabaseAlert.objects.filter(severity='critical', status='active').count()
        
        print(f"✅ Total database alerts: {total_db_alerts}")
        print(f"✅ Active database alerts: {active_db_alerts}")
        print(f"✅ Critical database alerts: {critical_db_alerts}")
        
        # Show recent alerts
        recent_db_alerts = DatabaseAlert.objects.filter(status='active').order_by('-created_at')[:5]
        if recent_db_alerts:
            print("\n📋 Recent database alerts:")
            for alert in recent_db_alerts:
                print(f"   - {alert.title} ({alert.severity}) - {alert.server.name} - {alert.created_at}")
        else:
            print("📋 No recent database alerts found")
            
    except Exception as e:
        print(f"❌ Error checking database alerts: {e}")

def check_database_servers():
    """Check database servers"""
    print("\n🔍 Checking database servers...")
    try:
        total_servers = DatabaseServer.objects.count()
        online_servers = DatabaseServer.objects.filter(status='online').count()
        offline_servers = DatabaseServer.objects.filter(status='offline').count()
        
        print(f"✅ Total database servers: {total_servers}")
        print(f"✅ Online servers: {online_servers}")
        print(f"✅ Offline servers: {offline_servers}")
        
        # Show server details
        if total_servers > 0:
            print("\n📋 Server details:")
            for server in DatabaseServer.objects.all()[:5]:
                print(f"   - {server.name} ({server.hostname}:{server.port}) - Status: {server.status}")
        else:
            print("📋 No database servers found")
            
    except Exception as e:
        print(f"❌ Error checking database servers: {e}")

def check_user_permissions():
    """Check user permissions and roles"""
    print("\n🔍 Checking user permissions...")
    try:
        total_users = User.objects.count()
        admin_users = User.objects.filter(role='admin').count()
        db_admin_users = User.objects.filter(role='database_admin').count()
        
        print(f"✅ Total users: {total_users}")
        print(f"✅ Admin users: {admin_users}")
        print(f"✅ Database admin users: {db_admin_users}")
        
        # Show users with database access
        db_access_users = User.objects.filter(role__in=['admin', 'database_admin'])
        if db_access_users:
            print("\n📋 Users with database access:")
            for user in db_access_users:
                print(f"   - {user.username} ({user.get_role_display()})")
        else:
            print("📋 No users with database access found")
            
    except Exception as e:
        print(f"❌ Error checking user permissions: {e}")

def check_environment_variables():
    """Check environment variables"""
    print("\n🔍 Checking environment variables...")
    
    env_vars = [
        'DB_NAME', 'DB_USER', 'DB_PASSWORD', 'DB_HOST', 'DB_PORT',
        'SECRET_KEY', 'DEBUG', 'ALLOWED_HOSTS'
    ]
    
    for var in env_vars:
        value = os.environ.get(var, 'Not set')
        if var in ['DB_PASSWORD', 'SECRET_KEY']:
            value = '***' if value != 'Not set' else value
        print(f"   {var}: {value}")

def check_django_settings():
    """Check Django settings"""
    print("\n🔍 Checking Django settings...")
    
    settings_to_check = [
        'DEBUG', 'ALLOWED_HOSTS', 'DATABASES', 'INSTALLED_APPS',
        'AUTH_USER_MODEL', 'TIME_ZONE'
    ]
    
    for setting in settings_to_check:
        try:
            value = getattr(settings, setting, 'Not found')
            if setting == 'DATABASES':
                value = f"Engine: {value['default']['ENGINE']}, Host: {value['default']['HOST']}"
            elif setting == 'INSTALLED_APPS':
                value = f"{len(value)} apps installed"
            print(f"   {setting}: {value}")
        except Exception as e:
            print(f"   {setting}: Error - {e}")

def create_test_alert():
    """Create a test alert to verify alert creation works"""
    print("\n🔍 Creating test alert...")
    try:
        # Create a test system alert
        test_alert = Alert.objects.create(
            title="Test Alert - System Check",
            message="This is a test alert to verify the alert system is working",
            level="info",
            server_name="Test Server"
        )
        print(f"✅ Test system alert created: {test_alert.id}")
        
        # Try to create a test database alert if servers exist
        servers = DatabaseServer.objects.filter(is_active=True)
        if servers.exists():
            server = servers.first()
            test_db_alert = DatabaseAlert.objects.create(
                server=server,
                alert_type="test_alert",
                severity="info",
                title="Test Alert - Database Check",
                description="This is a test database alert to verify the system is working"
            )
            print(f"✅ Test database alert created: {test_db_alert.id}")
        else:
            print("⚠️ No database servers found, skipping database alert test")
            
    except Exception as e:
        print(f"❌ Error creating test alert: {e}")

def main():
    """Main diagnostic function"""
    print("🚀 Alert System Diagnostic Tool")
    print("=" * 50)
    print(f"Timestamp: {datetime.now()}")
    print(f"Python version: {sys.version}")
    print(f"Django version: {django.get_version()}")
    
    # Run all checks
    check_database_connection()
    check_models_exist()
    check_system_alerts()
    check_database_alerts()
    check_database_servers()
    check_user_permissions()
    check_environment_variables()
    check_django_settings()
    create_test_alert()
    
    print("\n" + "=" * 50)
    print("🏁 Diagnostic complete!")
    print("\nIf alerts are not showing, check the following:")
    print("1. Database connection and migrations")
    print("2. User permissions and roles")
    print("3. Alert creation processes")
    print("4. Environment variables and settings")
    print("5. Server timezone and date/time settings")

if __name__ == "__main__":
    main() 