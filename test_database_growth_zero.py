#!/usr/bin/env python3
"""
Test script to diagnose why Database Growth Trends Analysis shows zero values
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
import pandas as pd

def test_database_growth_zero():
    """Test why Database Growth Trends Analysis shows zero values"""
    
    print("Testing Database Growth Trends Analysis Zero Values...")
    print("=" * 60)
    
    # Get all active servers
    servers = DatabaseServer.objects.filter(is_active=True)
    
    for server in servers:
        print(f"\nTesting Server: {server.name} ({server.hostname})")
        print("-" * 50)
        
        # Check if server has recent data
        recent_data = SQLServerMetrics.objects.filter(
            server=server,
            timestamp__gte=timezone.now() - timedelta(days=30)
        ).order_by('timestamp')
        
        if not recent_data:
            print("  No recent data found (last 30 days)")
            continue
        
        print(f"  Found {recent_data.count()} data points in last 30 days")
        
        # Convert to DataFrame
        df = pd.DataFrame(recent_data.values())
        
        # Check database growth metrics availability
        growth_metrics = {
            'data_file_size_mb': 'Data File Size MB',
            'data_file_used_mb': 'Data File Used MB',
            'log_file_size_mb': 'Log File Size MB',
            'log_file_used_mb': 'Log File Used MB'
        }
        
        print(f"\nDatabase Growth Metrics Availability:")
        for metric_key, metric_name in growth_metrics.items():
            if metric_key in df.columns:
                non_null_count = df[metric_key].notna().sum()
                total_count = len(df)
                avg_value = df[metric_key].mean() if non_null_count > 0 else 0
                
                status = "OK" if non_null_count > 0 else "MISSING"
                print(f"  {status} {metric_name}: {non_null_count}/{total_count} non-null values, avg: {avg_value:.2f}")
                
                # Check for all zeros
                if non_null_count > 0:
                    zero_count = (df[metric_key] == 0).sum()
                    if zero_count == non_null_count:
                        print(f"    WARNING: All values are zero!")
                    elif zero_count > 0:
                        print(f"    {zero_count} zero values out of {non_null_count} total")
            else:
                print(f"  MISSING {metric_name}: Column not found in data")
        
        # Check for specific database growth calculation issues
        print(f"\nDatabase Growth Calculation Analysis:")
        
        # Check if we have the required fields
        data_file_size_col = 'data_file_size_mb' in df.columns
        data_file_used_col = 'data_file_used_mb' in df.columns
        
        print(f"  Data File Size Column: {'OK' if data_file_size_col else 'MISSING'}")
        print(f"  Data File Used Column: {'OK' if data_file_used_col else 'MISSING'}")
        
        if data_file_size_col and data_file_used_col:
            # Test growth calculation
            sample_row = df.iloc[-1] if len(df) > 0 else None
            if sample_row is not None:
                data_file_size = sample_row.get('data_file_size_mb', 0)
                data_file_used = sample_row.get('data_file_used_mb', 0)
                
                print(f"  Sample Database Values:")
                print(f"    Data File Size: {data_file_size} MB")
                print(f"    Data File Used: {data_file_used} MB")
                
                # Calculate GB values
                current_size_gb = data_file_size / 1024 if data_file_size else 0
                used_size_gb = data_file_used / 1024 if data_file_used else 0
                
                print(f"    Current Size GB: {current_size_gb:.2f} GB")
                print(f"    Used Size GB: {used_size_gb:.2f} GB")
                
                if current_size_gb == 0:
                    print(f"    WARNING: Current size is zero!")
                
                # Calculate growth rate
                if len(df) > 1:
                    oldest_row = df.iloc[0]
                    oldest_size = oldest_row.get('data_file_size_mb', 0) / 1024
                    
                    if oldest_size > 0:
                        growth_rate = ((current_size_gb - oldest_size) / oldest_size) * 100
                        print(f"    Growth Rate: {growth_rate:.2f}%")
                    else:
                        print(f"    Growth Rate: Cannot calculate (oldest size is zero)")
                else:
                    print(f"    Growth Rate: Cannot calculate (insufficient data)")
        
        # Test the actual API call
        print(f"\nTesting Database Growth Trends API...")
        try:
            from django.test import Client
            from django.contrib.auth import get_user_model
            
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
                    
                    print(f"  API call successful")
                    print(f"  Current Size: {metrics.get('current_size_gb', 0)} GB")
                    print(f"  Growth Rate: {metrics.get('growth_rate_percent', 0)}%")
                    print(f"  Available Space: {metrics.get('available_space_gb', 0)} GB")
                    print(f"  Growth Data Points: {len(growth_data)}")
                    
                    if metrics.get('current_size_gb', 0) == 0:
                        print(f"  WARNING: Current size is zero!")
                    if metrics.get('growth_rate_percent', 0) == 0:
                        print(f"  WARNING: Growth rate is zero!")
                        
                else:
                    print(f"  API call failed: {response.status_code}")
                    if response.status_code == 404:
                        print(f"    API endpoint not found - check URL configuration")
                    elif response.status_code == 403:
                        print(f"    Permission denied - check user permissions")
            else:
                print(f"  No admin user found for testing")
                
        except Exception as e:
            print(f"  Error testing API: {str(e)}")
        
        print(f"\n" + "="*60)

if __name__ == "__main__":
    test_database_growth_zero() 