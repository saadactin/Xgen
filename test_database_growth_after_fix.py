#!/usr/bin/env python3
"""
Test Database Growth Trends After Fix - Check if API now shows proper values
"""

import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from database_monitoring.models import DatabaseServer, SQLServerMetrics
from django.utils import timezone
from datetime import timedelta
from django.test import Client
from django.contrib.auth import get_user_model

def test_database_growth_after_fix():
    """Test the database growth trends API after the fix"""
    
    print("Testing Database Growth Trends After Fix...")
    print("=" * 60)
    
    # Get all active servers
    servers = DatabaseServer.objects.filter(is_active=True)
    
    for server in servers:
        print(f"\nTesting Server: {server.name} ({server.hostname})")
        print("-" * 50)
        
        # Check recent database file size data
        recent_metrics = SQLServerMetrics.objects.filter(
            server=server,
            timestamp__gte=timezone.now() - timedelta(hours=1)
        ).order_by('-timestamp')[:5]
        
        if not recent_metrics:
            print("  No recent metrics found")
            continue
        
        print(f"  Found {len(recent_metrics)} recent metrics")
        
        # Check database file size values
        for i, metric in enumerate(recent_metrics):
            print(f"  Metric {i+1} ({metric.timestamp}):")
            data_file_size_mb = getattr(metric, 'data_file_size_mb', 0)
            data_file_used_mb = getattr(metric, 'data_file_used_mb', 0)
            log_file_size_mb = getattr(metric, 'log_file_size_mb', 0)
            log_file_used_mb = getattr(metric, 'log_file_used_mb', 0)
            
            print(f"    data_file_size_mb: {data_file_size_mb}")
            print(f"    data_file_used_mb: {data_file_used_mb}")
            print(f"    log_file_size_mb: {log_file_size_mb}")
            print(f"    log_file_used_mb: {log_file_used_mb}")
            
            # Calculate GB values
            current_size_gb = data_file_size_mb / 1024 if data_file_size_mb else 0
            used_size_gb = data_file_used_mb / 1024 if data_file_used_mb else 0
            
            print(f"    current_size_gb: {current_size_gb:.4f} GB")
            print(f"    used_size_gb: {used_size_gb:.4f} GB")
            
            if data_file_size_mb > 0:
                print(f"    ✅ Database file size data is now populated!")
            else:
                print(f"    ❌ Database file size data is still zero")
        
        # Test the API call
        print(f"  Testing API Call...")
        try:
            User = get_user_model()
            admin_user = User.objects.filter(is_superuser=True).first()
            
            if admin_user:
                client = Client()
                client.force_login(admin_user)
                
                response = client.get(f'/database/ml/{server.id}/database-growth-trends/')
                
                if response.status_code == 200:
                    data = response.json()
                    metrics = data.get('metrics', {})
                    growth_data = data.get('growth_data', [])
                    
                    print(f"    API Response:")
                    print(f"      current_size_gb: {metrics.get('current_size_gb', 0)}")
                    print(f"      growth_rate_percent: {metrics.get('growth_rate_percent', 0)}")
                    print(f"      available_space_gb: {metrics.get('available_space_gb', 0)}")
                    print(f"      growth_data_count: {len(growth_data)}")
                    
                    # Check if values are now non-zero
                    current_size = metrics.get('current_size_gb', 0)
                    if current_size > 0:
                        print(f"      ✅ API now returns non-zero current size: {current_size} GB")
                    else:
                        print(f"      ❌ API still returns zero current size")
                    
                    # Check growth data
                    if growth_data:
                        print(f"      Growth Data Sample:")
                        for i, item in enumerate(growth_data[:3]):
                            actual = item.get('actual_size_gb', 0)
                            predicted = item.get('predicted_size_gb', 0)
                            print(f"        {i+1}: actual={actual}, predicted={predicted}")
                            
                            if actual > 0:
                                print(f"          ✅ Actual size is non-zero")
                            else:
                                print(f"          ❌ Actual size is still zero")
                    else:
                        print(f"      ❌ No growth data returned")
                        
                else:
                    print(f"    ❌ API call failed: {response.status_code}")
                    if response.status_code == 404:
                        print(f"      API endpoint not found")
                    elif response.status_code == 403:
                        print(f"      Permission denied")
                    else:
                        print(f"      Response: {response.content.decode()}")
            else:
                print(f"    ❌ No admin user found for testing")
                
        except Exception as e:
            print(f"    ❌ Error testing API: {str(e)}")

def test_display_formatting():
    """Test the display formatting for small values"""
    
    print(f"\nTesting Display Formatting...")
    print("=" * 60)
    
    # Test with the actual values we found
    test_values = [
        0.0059,  # 5.94 MB in GB
        0.0080,  # 8.0 MB in GB
        0.0181,  # 18.5625 MB in GB
        0.1,     # 100 MB in GB
        1.0,     # 1 GB
        10.0     # 10 GB
    ]
    
    print(f"Testing different database sizes:")
    for size in test_values:
        if size < 0.01:
            display = f"{size * 1024:.2f} MB"
            recommendation = "Show as MB"
        elif size < 1:
            display = f"{size:.4f} GB"
            recommendation = "Show as GB with 4 decimals"
        else:
            display = f"{size:.2f} GB"
            recommendation = "Show as GB with 2 decimals"
        
        print(f"  {size:.4f} GB -> {display} ({recommendation})")

if __name__ == "__main__":
    test_database_growth_after_fix()
    test_display_formatting()
    
    print(f"\nSummary:")
    print(f"  1. Database file size data should now be populated")
    print(f"  2. API should return non-zero values")
    print(f"  3. Small values should be displayed as MB instead of 0 GB")
    print(f"  4. Check the Database Growth Trends Analysis page") 