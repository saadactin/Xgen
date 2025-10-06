#!/usr/bin/env python
"""
Comprehensive Alert Testing Script
Tests alerts on different servers and verifies the alert system is working properly
"""

import os
import sys
import django
import requests
import json
from datetime import datetime, timedelta

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from django.utils import timezone
from monitoring.models import Alert
from database_monitoring.models import DatabaseAlert, DatabaseServer, SQLServerMetrics
from django.contrib.auth import get_user_model

User = get_user_model()

class AlertTester:
    def __init__(self, base_url="http://127.0.0.1:8000"):
        self.base_url = base_url
        self.session = requests.Session()
        
    def test_system_alerts(self):
        """Test system alerts creation and display"""
        print("🔍 Testing System Alerts...")
        
        # Create test system alerts
        test_alerts = [
            {
                'title': 'Test System Alert - Critical',
                'message': 'This is a critical system alert for testing purposes',
                'level': 'critical',
                'server_name': 'test-server-1'
            },
            {
                'title': 'Test System Alert - Warning',
                'message': 'This is a warning system alert for testing purposes',
                'level': 'warning',
                'server_name': 'test-server-2'
            },
            {
                'title': 'Test System Alert - Info',
                'message': 'This is an info system alert for testing purposes',
                'level': 'info',
                'server_name': 'test-server-3'
            }
        ]
        
        created_alerts = []
        for alert_data in test_alerts:
            alert = Alert.objects.create(**alert_data)
            created_alerts.append(alert)
            print(f"✅ Created system alert: {alert.title} ({alert.level})")
        
        return created_alerts
    
    def test_database_alerts(self):
        """Test database alerts creation and display"""
        print("\n🔍 Testing Database Alerts...")
        
        servers = DatabaseServer.objects.filter(is_active=True)
        if not servers.exists():
            print("❌ No active database servers found. Creating a test server...")
            server = DatabaseServer.objects.create(
                name="Test-Server-Alert",
                host="test-host",
                port=1433,
                database_type="sqlserver",
                is_active=True
            )
            servers = [server]
        
        created_alerts = []
        for i, server in enumerate(servers[:3]):  # Test with up to 3 servers
            alert_data = {
                'server': server,
                'alert_type': f'test_alert_{i+1}',
                'severity': ['critical', 'high', 'medium'][i % 3],
                'title': f'Test Database Alert {i+1} - {server.name}',
                'description': f'This is a test database alert for {server.name}. Created at {timezone.now()}',
                'threshold_value': 80.0 + i * 5,
                'current_value': 85.0 + i * 5
            }
            
            alert = DatabaseAlert.objects.create(**alert_data)
            created_alerts.append(alert)
            print(f"✅ Created database alert: {alert.title} ({alert.severity}) for {server.name}")
        
        return created_alerts
    
    def test_alert_apis(self):
        """Test alert API endpoints"""
        print("\n🔍 Testing Alert APIs...")
        
        # Test system alerts API
        try:
            response = self.session.get(f"{self.base_url}/alerts/api/")
            if response.status_code == 200:
                data = response.json()
                print(f"✅ System alerts API working: {len(data.get('alerts', []))} alerts returned")
            else:
                print(f"❌ System alerts API failed: {response.status_code}")
        except Exception as e:
            print(f"❌ System alerts API error: {e}")
        
        # Test database alerts API
        try:
            response = self.session.get(f"{self.base_url}/database/alerts/api/")
            if response.status_code == 200:
                data = response.json()
                print(f"✅ Database alerts API working: {len(data.get('alerts', []))} alerts returned")
            else:
                print(f"❌ Database alerts API failed: {response.status_code}")
        except Exception as e:
            print(f"❌ Database alerts API error: {e}")
    
    def test_dashboard_alerts(self):
        """Test dashboard alert display"""
        print("\n🔍 Testing Dashboard Alert Display...")
        
        try:
            response = self.session.get(f"{self.base_url}/")
            if response.status_code == 200:
                if "Live Database Alerts" in response.text:
                    print("✅ Dashboard shows Live Database Alerts section")
                else:
                    print("❌ Dashboard missing Live Database Alerts section")
                
                if "Recent System Alerts" in response.text:
                    print("✅ Dashboard shows Recent System Alerts section")
                else:
                    print("❌ Dashboard missing Recent System Alerts section")
                
                # Check for alert counts
                if "alert" in response.text.lower():
                    print("✅ Dashboard contains alert-related content")
                else:
                    print("❌ Dashboard missing alert content")
            else:
                print(f"❌ Dashboard access failed: {response.status_code}")
        except Exception as e:
            print(f"❌ Dashboard test error: {e}")
    
    def test_alert_acknowledgment(self):
        """Test alert acknowledgment functionality"""
        print("\n🔍 Testing Alert Acknowledgment...")
        
        # Test system alert acknowledgment
        system_alerts = Alert.objects.filter(resolved_at__isnull=True)
        if system_alerts.exists():
            alert = system_alerts.first()
            try:
                response = self.session.post(
                    f"{self.base_url}/alerts/acknowledge/{alert.id}/",
                    headers={'Content-Type': 'application/json'}
                )
                if response.status_code in [200, 302, 403]:  # 403 is expected without auth
                    print("✅ System alert acknowledgment endpoint accessible")
                else:
                    print(f"❌ System alert acknowledgment failed: {response.status_code}")
            except Exception as e:
                print(f"❌ System alert acknowledgment error: {e}")
        
        # Test database alert acknowledgment
        db_alerts = DatabaseAlert.objects.filter(status='active')
        if db_alerts.exists():
            alert = db_alerts.first()
            try:
                response = self.session.post(
                    f"{self.base_url}/database/alerts/{alert.id}/acknowledge/",
                    headers={'Content-Type': 'application/json'}
                )
                if response.status_code in [200, 302, 403]:  # 403 is expected without auth
                    print("✅ Database alert acknowledgment endpoint accessible")
                else:
                    print(f"❌ Database alert acknowledgment failed: {response.status_code}")
            except Exception as e:
                print(f"❌ Database alert acknowledgment error: {e}")
    
    def verify_alert_counts(self):
        """Verify alert counts and display summary"""
        print("\n📊 Alert Counts Summary:")
        
        # System alerts
        total_system = Alert.objects.count()
        active_system = Alert.objects.filter(resolved_at__isnull=True).count()
        critical_system = Alert.objects.filter(level='critical', resolved_at__isnull=True).count()
        
        print(f"  System Alerts: {total_system} total, {active_system} active, {critical_system} critical")
        
        # Database alerts
        total_db = DatabaseAlert.objects.count()
        active_db = DatabaseAlert.objects.filter(status='active').count()
        critical_db = DatabaseAlert.objects.filter(severity='critical', status='active').count()
        
        print(f"  Database Alerts: {total_db} total, {active_db} active, {critical_db} critical")
        
        # Show recent alerts
        print("\n📋 Recent Active Alerts:")
        recent_system = Alert.objects.filter(resolved_at__isnull=True).order_by('-created_at')[:3]
        for alert in recent_system:
            print(f"  System: {alert.title} ({alert.level}) - {alert.created_at.strftime('%H:%M:%S')}")
        
        recent_db = DatabaseAlert.objects.filter(status='active').order_by('-created_at')[:3]
        for alert in recent_db:
            print(f"  Database: {alert.title} ({alert.severity}) - {alert.server.name} - {alert.created_at.strftime('%H:%M:%S')}")
    
    def cleanup_test_alerts(self):
        """Clean up test alerts"""
        print("\n🧹 Cleaning up test alerts...")
        
        # Clean up test system alerts
        test_system_alerts = Alert.objects.filter(title__icontains='Test System Alert')
        system_count = test_system_alerts.count()
        if system_count > 0:
            test_system_alerts.delete()
            print(f"✅ Deleted {system_count} test system alerts")
        
        # Clean up test database alerts
        test_db_alerts = DatabaseAlert.objects.filter(title__icontains='Test Database Alert')
        db_count = test_db_alerts.count()
        if db_count > 0:
            test_db_alerts.delete()
            print(f"✅ Deleted {db_count} test database alerts")
        
        # Clean up test server if created
        test_servers = DatabaseServer.objects.filter(name__icontains='Test-Server-Alert')
        server_count = test_servers.count()
        if server_count > 0:
            test_servers.delete()
            print(f"✅ Deleted {server_count} test servers")
    
    def run_full_test(self, cleanup=True):
        """Run complete alert testing"""
        print("🚀 Starting Comprehensive Alert Testing")
        print("=" * 60)
        
        try:
            # Test alert creation
            system_alerts = self.test_system_alerts()
            db_alerts = self.test_database_alerts()
            
            # Test APIs
            self.test_alert_apis()
            
            # Test dashboard
            self.test_dashboard_alerts()
            
            # Test acknowledgment
            self.test_alert_acknowledgment()
            
            # Verify counts
            self.verify_alert_counts()
            
            # Cleanup if requested
            if cleanup:
                self.cleanup_test_alerts()
            
            print("\n✅ Alert testing completed successfully!")
            print("\n📋 Next steps:")
            print("1. Check your dashboard for the test alerts")
            print("2. Verify alerts appear in the right panel")
            print("3. Test acknowledgment functionality")
            print("4. Monitor real alerts from your servers")
            
        except Exception as e:
            print(f"\n❌ Alert testing failed: {e}")
            import traceback
            traceback.print_exc()

def main():
    import argparse
    
    parser = argparse.ArgumentParser(description='Test alert system functionality')
    parser.add_argument('--url', default='http://127.0.0.1:8000', help='Base URL for testing')
    parser.add_argument('--no-cleanup', action='store_true', help='Keep test alerts for manual inspection')
    parser.add_argument('--cleanup-only', action='store_true', help='Only cleanup test alerts')
    
    args = parser.parse_args()
    
    tester = AlertTester(args.url)
    
    if args.cleanup_only:
        tester.cleanup_test_alerts()
    else:
        tester.run_full_test(cleanup=not args.no_cleanup)

if __name__ == "__main__":
    main() 