#!/usr/bin/env python
"""
Test Alert Cooldown Script
Tests the 30-minute cooldown functionality for preventing duplicate alerts
"""

import os
import sys
import django
from datetime import datetime, timedelta

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from django.utils import timezone
from database_monitoring.models import DatabaseAlert, DatabaseServer, SQLServerMetrics, DatabaseType
from database_monitoring.alert_generator import AlertGenerator

def test_alert_cooldown():
    """Test the 30-minute alert cooldown functionality"""
    print("🔍 Testing Alert Cooldown Functionality...")
    
    # Get or create a database type
    db_type, created = DatabaseType.objects.get_or_create(
        name='sqlserver',
        defaults={
            'display_name': 'Microsoft SQL Server',
            'driver_class': 'pyodbc',
            'default_port': 1433
        }
    )
    
    # Get or create a test server
    server, created = DatabaseServer.objects.get_or_create(
        name="Test-Cooldown-Server",
        defaults={
            'hostname': 'test-host',
            'port': 1433,
            'database_type': db_type,
            'username': 'test_user',
            'password': 'test_pass',
            'environment': 'testing',
            'is_active': True,
            'created_by_id': 1  # Assuming user ID 1 exists
        }
    )
    
    if created:
        print(f"✅ Created test server: {server.name}")
    else:
        print(f"✅ Using existing test server: {server.name}")
    
    # Create a test metrics record with high CPU usage
    test_metrics = SQLServerMetrics.objects.create(
        server=server,
        cpu_usage_percent=95.0,  # Critical threshold
        memory_usage_mb=8000.0,
        total_memory_mb=16000.0,
        available_physical_memory_mb=1600.0,
        memory_percentage_used=90.0,  # High threshold
        user_connections=50,
        max_connections=100,
        buffer_cache_hit_ratio=85.0,  # Below warning threshold
        timestamp=timezone.now()
    )
    
    print(f"✅ Created test metrics with critical CPU usage: {test_metrics.cpu_usage_percent}%")
    
    # Initialize alert generator
    alert_generator = AlertGenerator()
    
    # Test 1: Generate first alert
    print("\n📋 Test 1: Generating first alert...")
    alerts_1 = alert_generator.generate_alerts_for_metrics(test_metrics)
    print(f"✅ Generated {len(alerts_1)} alerts")
    
    for alert in alerts_1:
        print(f"   - {alert.severity.upper()}: {alert.title}")
    
    # Test 2: Try to generate same alert immediately (should be blocked by cooldown)
    print("\n📋 Test 2: Attempting to generate duplicate alert immediately...")
    alerts_2 = alert_generator.generate_alerts_for_metrics(test_metrics)
    print(f"✅ Generated {len(alerts_2)} alerts (should be 0 due to cooldown)")
    
    # Test 3: Check cooldown method directly
    print("\n📋 Test 3: Testing cooldown check method...")
    has_recent = alert_generator._has_recent_alert(server, 'high_cpu', 'critical')
    print(f"✅ Has recent alert: {has_recent} (should be True)")
    
    # Test 4: Create an alert with different severity (should be allowed)
    print("\n📋 Test 4: Testing different severity alert...")
    has_recent_high = alert_generator._has_recent_alert(server, 'high_cpu', 'high')
    print(f"✅ Has recent HIGH severity alert: {has_recent_high} (should be False)")
    
    # Test 5: Create an alert with different type (should be allowed)
    print("\n📋 Test 5: Testing different alert type...")
    has_recent_memory = alert_generator._has_recent_alert(server, 'memory_pressure', 'critical')
    print(f"✅ Has recent memory alert: {has_recent_memory} (should be False)")
    
    # Test 6: Check cooldown period configuration
    print(f"\n📋 Test 6: Cooldown period configuration...")
    print(f"✅ Cooldown period: {alert_generator.ALERT_COOLDOWN_MINUTES} minutes")
    
    # Test 7: Show all alerts for this server
    print("\n📋 Test 7: All alerts for test server...")
    all_alerts = DatabaseAlert.objects.filter(server=server).order_by('-created_at')
    print(f"✅ Total alerts: {all_alerts.count()}")
    
    for alert in all_alerts:
        print(f"   - {alert.created_at.strftime('%H:%M:%S')} | {alert.severity.upper()}: {alert.alert_type}")
    
    # Test 8: Test resolution of alerts when metrics return to normal
    print("\n📋 Test 8: Testing alert resolution...")
    
    # Create normal metrics
    normal_metrics = SQLServerMetrics.objects.create(
        server=server,
        cpu_usage_percent=50.0,  # Normal
        memory_usage_mb=8000.0,
        total_memory_mb=16000.0,
        available_physical_memory_mb=6400.0,
        memory_percentage_used=60.0,  # Normal
        user_connections=30,
        max_connections=100,
        buffer_cache_hit_ratio=98.0,  # Normal
        timestamp=timezone.now()
    )
    
    print(f"✅ Created normal metrics with CPU: {normal_metrics.cpu_usage_percent}%")
    
    # Generate alerts (should resolve existing ones)
    resolution_alerts = alert_generator.generate_alerts_for_metrics(normal_metrics)
    print(f"✅ Generated {len(resolution_alerts)} alerts (should be 0)")
    
    # Check resolved alerts
    resolved_alerts = DatabaseAlert.objects.filter(
        server=server,
        status='resolved'
    )
    print(f"✅ Resolved alerts: {resolved_alerts.count()}")
    
    # Summary
    print("\n" + "="*50)
    print("📊 ALERT COOLDOWN TEST SUMMARY")
    print("="*50)
    
    active_alerts = DatabaseAlert.objects.filter(server=server, status='active')
    resolved_alerts = DatabaseAlert.objects.filter(server=server, status='resolved')
    
    print(f"✅ Active alerts: {active_alerts.count()}")
    print(f"✅ Resolved alerts: {resolved_alerts.count()}")
    print(f"✅ Cooldown period: {alert_generator.ALERT_COOLDOWN_MINUTES} minutes")
    
    if len(alerts_1) > 0 and len(alerts_2) == 0:
        print("✅ COOLDOWN TEST PASSED: Duplicate alerts were properly blocked")
    else:
        print("❌ COOLDOWN TEST FAILED: Duplicate alerts were not blocked properly")
    
    print("\n🧹 Cleaning up test data...")
    
    # Clean up test data
    DatabaseAlert.objects.filter(server=server).delete()
    SQLServerMetrics.objects.filter(server=server).delete()
    server.delete()
    
    print("✅ Test data cleaned up")

if __name__ == "__main__":
    test_alert_cooldown() 