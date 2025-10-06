#!/usr/bin/env python3
"""
Check Database Size Units - Verify if sizes are in MB or GB
"""

import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from database_monitoring.models import DatabaseServer, SQLServerMetrics, DatabaseInstance
from django.utils import timezone
from datetime import timedelta
import pandas as pd

def check_database_size_units():
    """Check the actual units of database size data"""
    
    print("Checking Database Size Units...")
    print("=" * 60)
    
    # Get all active servers
    servers = DatabaseServer.objects.filter(is_active=True)
    
    for server in servers:
        print(f"\nChecking Server: {server.name} ({server.hostname})")
        print("-" * 50)
        
        # Get recent metrics
        recent_metrics = SQLServerMetrics.objects.filter(
            server=server,
            timestamp__gte=timezone.now() - timedelta(hours=24)
        ).order_by('-timestamp')[:5]
        
        if not recent_metrics:
            print("  No recent metrics found")
            continue
        
        print(f"  Found {len(recent_metrics)} recent metrics")
        
        # Check database file size values
        for i, metric in enumerate(recent_metrics):
            print(f"  Metric {i+1} ({metric.timestamp}):")
            
            # Check all database size fields
            size_fields = {
                'data_file_size_mb': getattr(metric, 'data_file_size_mb', 0),
                'data_file_used_mb': getattr(metric, 'data_file_used_mb', 0),
                'log_file_size_mb': getattr(metric, 'log_file_size_mb', 0),
                'log_file_used_mb': getattr(metric, 'log_file_used_mb', 0),
                'database_size_mb': getattr(metric, 'database_size_mb', 0),
                'data_size_mb': getattr(metric, 'data_size_mb', 0),
                'log_size_mb': getattr(metric, 'log_size_mb', 0)
            }
            
            for field_name, value in size_fields.items():
                if value > 0:
                    print(f"    {field_name}: {value} (likely MB)")
                    # Convert to GB to see what it would be
                    gb_value = value / 1024
                    print(f"      -> {gb_value:.2f} GB")
                elif value == 0:
                    print(f"    {field_name}: {value} (zero)")
                else:
                    print(f"    {field_name}: {value} (null/negative)")
        
        # Check DatabaseInstance sizes (without is_active filter)
        databases = DatabaseInstance.objects.filter(server=server)
        if databases.exists():
            print(f"  Database Instances:")
            for db in databases:
                print(f"    {db.name}: {db.size_mb} MB")
                if db.size_mb > 0:
                    print(f"      -> {db.size_mb / 1024:.2f} GB")
        
        # Test the actual API calculation
        print(f"  Testing API Calculation:")
        if recent_metrics:
            latest = recent_metrics[0]
            data_file_size_mb = getattr(latest, 'data_file_size_mb', 0)
            
            # Current API calculation (dividing by 1024)
            current_size_gb_api = data_file_size_mb / 1024 if data_file_size_mb else 0
            
            # If data_file_size_mb is already in MB, this should be correct
            # But if data_file_size_mb is actually in KB or bytes, this would be wrong
            
            print(f"    data_file_size_mb: {data_file_size_mb}")
            print(f"    API calculation (MB/1024): {current_size_gb_api:.2f} GB")
            
            # Test different conversions
            if data_file_size_mb > 0:
                print(f"    If MB->GB (divide by 1024): {data_file_size_mb / 1024:.2f} GB")
                print(f"    If KB->GB (divide by 1048576): {data_file_size_mb / 1048576:.2f} GB")
                print(f"    If bytes->GB (divide by 1073741824): {data_file_size_mb / 1073741824:.2f} GB")
                
                # Determine most likely unit based on value size
                if data_file_size_mb > 1000:
                    print(f"    LIKELY: Already in MB (large value)")
                elif data_file_size_mb > 100:
                    print(f"    LIKELY: In MB (medium value)")
                else:
                    print(f"    LIKELY: In KB or wrong unit (small value)")

def check_database_growth_api_calculation():
    """Check how the Database Growth API calculates sizes"""
    
    print(f"\nChecking Database Growth API Calculation...")
    print("=" * 60)
    
    # Get a sample server
    server = DatabaseServer.objects.filter(is_active=True).first()
    if not server:
        print("No active servers found")
        return
    
    print(f"Testing API for server: {server.name}")
    
    # Get recent metrics
    recent_metrics = SQLServerMetrics.objects.filter(
        server=server,
        timestamp__gte=timezone.now() - timedelta(days=30)
    ).order_by('timestamp')
    
    if not recent_metrics:
        print("No recent metrics found")
        return
    
    print(f"Found {recent_metrics.count()} metrics in last 30 days")
    
    # Test the API calculation logic
    for i, metric in enumerate(recent_metrics[:3]):  # Test first 3
        print(f"\nMetric {i+1} ({metric.timestamp}):")
        
        data_file_size_mb = getattr(metric, 'data_file_size_mb', 0)
        data_file_used_mb = getattr(metric, 'data_file_used_mb', 0)
        
        print(f"  Raw values:")
        print(f"    data_file_size_mb: {data_file_size_mb}")
        print(f"    data_file_used_mb: {data_file_used_mb}")
        
        # API calculation (from ml_views.py)
        actual_size_gb = (data_file_size_mb / 1024) if data_file_size_mb else 0
        used_size_gb = (data_file_used_mb / 1024) if data_file_used_mb else 0
        
        print(f"  API calculation:")
        print(f"    actual_size_gb = {data_file_size_mb} / 1024 = {actual_size_gb:.2f} GB")
        print(f"    used_size_gb = {data_file_used_mb} / 1024 = {used_size_gb:.2f} GB")
        
        # Test if the issue is the conversion
        if data_file_size_mb > 0 and actual_size_gb < 1:
            print(f"  ISSUE: Small GB value suggests wrong conversion!")
            print(f"  If data_file_size_mb is actually in KB:")
            print(f"    Correct GB = {data_file_size_mb} / 1048576 = {data_file_size_mb / 1048576:.2f} GB")
        elif data_file_size_mb == 0:
            print(f"  ISSUE: Zero value - no data being collected")

def check_sql_query_units():
    """Check what units the SQL queries are returning"""
    
    print(f"\nChecking SQL Query Units...")
    print("=" * 60)
    
    # Get a sample server
    server = DatabaseServer.objects.filter(is_active=True).first()
    if not server:
        print("No active servers found")
        return
    
    print(f"Testing SQL queries for server: {server.name}")
    
    try:
        from database_monitoring.utils import SQLServerConnector
        connector = SQLServerConnector(server)
        
        # Test the actual SQL query
        conn = connector._get_connection()
        cursor = conn.cursor()
        
        # Test the database file size query from utils.py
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
            print(f"SQL Query Results:")
            print(f"  data_file_size_mb: {data_size}")
            print(f"  data_file_used_mb: {data_used}")
            print(f"  log_file_size_mb: {log_size}")
            print(f"  log_file_used_mb: {log_used}")
            
            # Check if these are reasonable values
            if data_size > 0:
                print(f"  Data file size: {data_size:.2f} MB")
                print(f"  Data file size: {data_size / 1024:.2f} GB")
                
                if data_size > 1000:
                    print(f"  LIKELY: Correctly in MB")
                elif data_size > 100:
                    print(f"  LIKELY: In MB (reasonable size)")
                else:
                    print(f"  SUSPICIOUS: Very small value")
            else:
                print(f"  ISSUE: Zero or null values")
        
        cursor.close()
        conn.close()
        
    except Exception as e:
        print(f"Error testing SQL query: {str(e)}")

if __name__ == "__main__":
    check_database_size_units()
    check_database_growth_api_calculation()
    check_sql_query_units() 