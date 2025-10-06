#!/usr/bin/env python3
"""
Debug Database Growth Trends API - Check why actual and predicted size are still zero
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

def debug_database_growth_api():
    """Debug why the database growth trends API returns zero values"""
    
    print("Debugging Database Growth Trends API...")
    print("=" * 60)
    
    # Get all active servers
    servers = DatabaseServer.objects.filter(is_active=True)
    
    for server in servers:
        print(f"\nDebugging Server: {server.name} ({server.hostname})")
        print("-" * 50)
        
        # Check if server has recent data
        recent_data = SQLServerMetrics.objects.filter(
            server=server,
            timestamp__gte=timezone.now() - timedelta(days=30)
        ).order_by('timestamp')
        
        if not recent_data.exists():
            print("  No recent data found (last 30 days)")
            continue
        
        print(f"  Found {recent_data.count()} data points in last 30 days")
        
        # Check the actual data values
        latest_metric = recent_data.latest('timestamp')
        oldest_metric = recent_data.earliest('timestamp')
        
        print(f"  Latest metric ({latest_metric.timestamp}):")
        print(f"    data_file_size_mb: {getattr(latest_metric, 'data_file_size_mb', 0)}")
        print(f"    data_file_used_mb: {getattr(latest_metric, 'data_file_used_mb', 0)}")
        print(f"    log_file_size_mb: {getattr(latest_metric, 'log_file_size_mb', 0)}")
        print(f"    log_file_used_mb: {getattr(latest_metric, 'log_file_used_mb', 0)}")
        
        print(f"  Oldest metric ({oldest_metric.timestamp}):")
        print(f"    data_file_size_mb: {getattr(oldest_metric, 'data_file_size_mb', 0)}")
        print(f"    data_file_used_mb: {getattr(oldest_metric, 'data_file_used_mb', 0)}")
        
        # Test the API calculation logic
        print(f"  API Calculation Logic:")
        
        # Get the actual values
        latest_data_file_size_mb = getattr(latest_metric, 'data_file_size_mb', 0)
        latest_data_file_used_mb = getattr(latest_metric, 'data_file_used_mb', 0)
        oldest_data_file_size_mb = getattr(oldest_metric, 'data_file_size_mb', 0)
        
        # Calculate current size GB (API logic)
        current_size_gb = (latest_data_file_size_mb / 1024) if latest_data_file_size_mb else 0
        used_size_gb = (latest_data_file_used_mb / 1024) if latest_data_file_used_mb else 0
        
        print(f"    current_size_gb = {latest_data_file_size_mb} / 1024 = {current_size_gb:.4f} GB")
        print(f"    used_size_gb = {latest_data_file_used_mb} / 1024 = {used_size_gb:.4f} GB")
        
        # Calculate growth rate (API logic)
        if oldest_data_file_size_mb > 0:
            growth_rate_percent = ((current_size_gb - (oldest_data_file_size_mb / 1024)) / (oldest_data_file_size_mb / 1024)) * 100
            print(f"    growth_rate_percent = (({current_size_gb:.4f} - {oldest_data_file_size_mb / 1024:.4f}) / {oldest_data_file_size_mb / 1024:.4f}) * 100 = {growth_rate_percent:.4f}%")
        else:
            growth_rate_percent = 0
            print(f"    growth_rate_percent = 0 (oldest size is zero)")
        
        # Calculate available space (API logic)
        available_space_gb = 300 - current_size_gb
        print(f"    available_space_gb = 300 - {current_size_gb:.4f} = {available_space_gb:.4f} GB")
        
        # Test the actual API call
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
                    
                    # Check if the API values match our calculations
                    api_current = metrics.get('current_size_gb', 0)
                    api_growth = metrics.get('growth_rate_percent', 0)
                    api_available = metrics.get('available_space_gb', 0)
                    
                    if abs(api_current - current_size_gb) < 0.001:
                        print(f"      ✅ API current size matches calculation")
                    else:
                        print(f"      ❌ API current size mismatch: API={api_current}, Calc={current_size_gb:.4f}")
                    
                    if abs(api_growth - growth_rate_percent) < 0.001:
                        print(f"      ✅ API growth rate matches calculation")
                    else:
                        print(f"      ❌ API growth rate mismatch: API={api_growth}, Calc={growth_rate_percent:.4f}")
                    
                    if abs(api_available - available_space_gb) < 0.001:
                        print(f"      ✅ API available space matches calculation")
                    else:
                        print(f"      ❌ API available space mismatch: API={api_available}, Calc={available_space_gb:.4f}")
                    
                    # Check growth data
                    if growth_data:
                        print(f"      Growth Data Sample:")
                        for i, item in enumerate(growth_data[:3]):
                            print(f"        {i+1}: actual={item.get('actual_size_gb', 0)}, predicted={item.get('predicted_size_gb', 0)}")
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

def check_database_file_size_collection():
    """Check if database file sizes are being collected properly"""
    
    print(f"\nChecking Database File Size Collection...")
    print("=" * 60)
    
    # Get a sample server
    server = DatabaseServer.objects.filter(is_active=True).first()
    if not server:
        print("No active servers found")
        return
    
    print(f"Testing database file size collection for: {server.name}")
    
    try:
        from database_monitoring.utils import SQLServerConnector
        connector = SQLServerConnector(server)
        
        # Test the database file size query
        conn = connector._get_connection()
        cursor = conn.cursor()
        
        # Test the exact query used in collect_database_specific_metrics
        query = """
        SELECT 
            SUM(CASE WHEN type_desc = 'ROWS' THEN CAST(size AS FLOAT) * 8 / 1024 ELSE 0 END) AS data_file_size_mb,
            SUM(CASE WHEN type_desc = 'ROWS' THEN CAST(FILEPROPERTY(name, 'SpaceUsed') AS FLOAT) * 8 / 1024 ELSE 0 END) AS data_file_used_mb,
            SUM(CASE WHEN type_desc = 'LOG' THEN CAST(size AS FLOAT) * 8 / 1024 ELSE 0 END) AS log_file_size_mb,
            SUM(CASE WHEN type_desc = 'LOG' THEN CAST(FILEPROPERTY(name, 'SpaceUsed') AS FLOAT) * 8 / 1024 ELSE 0 END) AS log_file_used_mb
        FROM sys.database_files
        """
        
        cursor.execute(query)
        result = cursor.fetchone()
        
        if result:
            data_size, data_used, log_size, log_used = result
            print(f"Database File Size Query Results:")
            print(f"  data_file_size_mb: {data_size}")
            print(f"  data_file_used_mb: {data_used}")
            print(f"  log_file_size_mb: {log_size}")
            print(f"  log_file_used_mb: {log_used}")
            
            # Check if these values are being stored in SQLServerMetrics
            recent_metrics = SQLServerMetrics.objects.filter(
                server=server,
                timestamp__gte=timezone.now() - timedelta(hours=1)
            ).order_by('-timestamp')[:1]
            
            if recent_metrics:
                metric = recent_metrics[0]
                stored_data_size = getattr(metric, 'data_file_size_mb', 0)
                stored_data_used = getattr(metric, 'data_file_used_mb', 0)
                
                print(f"Stored in SQLServerMetrics:")
                print(f"  data_file_size_mb: {stored_data_size}")
                print(f"  data_file_used_mb: {stored_data_used}")
                
                if abs(stored_data_size - data_size) < 0.1:
                    print(f"  ✅ Stored values match query results")
                else:
                    print(f"  ❌ Stored values don't match query results")
                    print(f"    Query: {data_size}, Stored: {stored_data_size}")
            else:
                print(f"  ❌ No recent metrics found to compare")
        else:
            print(f"  ❌ Query returned no results")
        
        cursor.close()
        conn.close()
        
    except Exception as e:
        print(f"Error testing database file size collection: {str(e)}")

if __name__ == "__main__":
    debug_database_growth_api()
    check_database_file_size_collection() 