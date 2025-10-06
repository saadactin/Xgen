#!/usr/bin/env python3
"""
Check Database Metrics Storage - Find where database-specific metrics are stored
"""

import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from database_monitoring.models import DatabaseServer, SQLServerMetrics, DatabaseMetrics, DatabaseInstance
from django.utils import timezone
from datetime import timedelta

def check_database_metrics_storage():
    """Check where database-specific metrics are stored"""
    
    print("Checking Database Metrics Storage...")
    print("=" * 60)
    
    # Get all active servers
    servers = DatabaseServer.objects.filter(is_active=True)
    
    for server in servers:
        print(f"\nChecking Server: {server.name} ({server.hostname})")
        print("-" * 50)
        
        # Check SQLServerMetrics (server-level metrics)
        sqlserver_metrics = SQLServerMetrics.objects.filter(
            server=server,
            timestamp__gte=timezone.now() - timedelta(hours=1)
        ).order_by('-timestamp')[:3]
        
        print(f"  SQLServerMetrics (server-level): {sqlserver_metrics.count()} recent records")
        for i, metric in enumerate(sqlserver_metrics):
            print(f"    {i+1}: data_file_size_mb={getattr(metric, 'data_file_size_mb', 0)}")
        
        # Check DatabaseMetrics (database-specific metrics)
        database_metrics = DatabaseMetrics.objects.filter(
            server=server,
            timestamp__gte=timezone.now() - timedelta(hours=1)
        ).order_by('-timestamp')[:3]
        
        print(f"  DatabaseMetrics (database-specific): {database_metrics.count()} recent records")
        for i, metric in enumerate(database_metrics):
            print(f"    {i+1}: data_file_size_mb={getattr(metric, 'data_file_size_mb', 0)}")
        
        # Check DatabaseInstance sizes
        databases = DatabaseInstance.objects.filter(server=server)
        print(f"  DatabaseInstance sizes:")
        for db in databases:
            print(f"    {db.name}: {db.size_mb} MB")

def check_database_growth_api_data_source():
    """Check what data source the database growth API uses"""
    
    print(f"\nChecking Database Growth API Data Source...")
    print("=" * 60)
    
    # Get a sample server
    server = DatabaseServer.objects.filter(is_active=True).first()
    if not server:
        print("No active servers found")
        return
    
    print(f"Testing for server: {server.name}")
    
    # Check what data the API actually uses
    # The API uses SQLServerMetrics, not DatabaseMetrics
    
    # Get recent SQLServerMetrics
    recent_sqlserver_metrics = SQLServerMetrics.objects.filter(
        server=server,
        timestamp__gte=timezone.now() - timedelta(days=30)
    ).order_by('timestamp')
    
    print(f"SQLServerMetrics data points: {recent_sqlserver_metrics.count()}")
    
    if recent_sqlserver_metrics.exists():
        latest = recent_sqlserver_metrics.latest('timestamp')
        oldest = recent_sqlserver_metrics.earliest('timestamp')
        
        print(f"Latest SQLServerMetrics:")
        print(f"  data_file_size_mb: {getattr(latest, 'data_file_size_mb', 0)}")
        print(f"  data_file_used_mb: {getattr(latest, 'data_file_used_mb', 0)}")
        
        print(f"Oldest SQLServerMetrics:")
        print(f"  data_file_size_mb: {getattr(oldest, 'data_file_size_mb', 0)}")
        print(f"  data_file_used_mb: {getattr(oldest, 'data_file_used_mb', 0)}")
        
        # Check if any have non-zero values
        non_zero_count = recent_sqlserver_metrics.filter(data_file_size_mb__gt=0).count()
        print(f"SQLServerMetrics with non-zero data_file_size_mb: {non_zero_count}")
        
        if non_zero_count == 0:
            print(f"  ❌ All SQLServerMetrics have zero data_file_size_mb")
            print(f"  This means the main collection process is not populating database file sizes")
        else:
            print(f"  ✅ Found {non_zero_count} SQLServerMetrics with non-zero data_file_size_mb")
    
    # Check DatabaseMetrics
    recent_database_metrics = DatabaseMetrics.objects.filter(
        server=server,
        timestamp__gte=timezone.now() - timedelta(days=30)
    ).order_by('timestamp')
    
    print(f"DatabaseMetrics data points: {recent_database_metrics.count()}")
    
    if recent_database_metrics.exists():
        latest = recent_database_metrics.latest('timestamp')
        oldest = recent_database_metrics.earliest('timestamp')
        
        print(f"Latest DatabaseMetrics:")
        print(f"  data_file_size_mb: {getattr(latest, 'data_file_size_mb', 0)}")
        print(f"  data_file_used_mb: {getattr(latest, 'data_file_used_mb', 0)}")
        
        print(f"Oldest DatabaseMetrics:")
        print(f"  data_file_size_mb: {getattr(oldest, 'data_file_size_mb', 0)}")
        print(f"  data_file_used_mb: {getattr(oldest, 'data_file_used_mb', 0)}")
        
        # Check if any have non-zero values
        non_zero_count = recent_database_metrics.filter(data_file_size_mb__gt=0).count()
        print(f"DatabaseMetrics with non-zero data_file_size_mb: {non_zero_count}")
        
        if non_zero_count > 0:
            print(f"  ✅ Found {non_zero_count} DatabaseMetrics with non-zero data_file_size_mb")
            print(f"  But the API uses SQLServerMetrics, not DatabaseMetrics!")

def fix_sqlserver_metrics_collection():
    """Fix the main SQLServerMetrics collection to include database file sizes"""
    
    print(f"\nFixing SQLServerMetrics Collection...")
    print("=" * 60)
    
    # The issue is that the main collect_metrics() method doesn't include database file sizes
    # We need to modify the main collection process to include database file sizes
    
    # Get a sample server
    server = DatabaseServer.objects.filter(is_active=True).first()
    if not server:
        print("No active servers found")
        return
    
    print(f"Testing for server: {server.name}")
    
    try:
        from database_monitoring.utils import SQLServerConnector
        connector = SQLServerConnector(server)
        
        # Test the main collect_metrics method
        print(f"Testing main collect_metrics method...")
        metrics = connector.collect_metrics()
        
        if metrics:
            print(f"  ✅ Main metrics collection successful")
            print(f"    data_file_size_mb: {getattr(metrics, 'data_file_size_mb', 0)}")
            print(f"    data_file_used_mb: {getattr(metrics, 'data_file_used_mb', 0)}")
            
            if getattr(metrics, 'data_file_size_mb', 0) > 0:
                print(f"    ✅ Database file sizes are being collected in main process")
            else:
                print(f"    ❌ Database file sizes are NOT being collected in main process")
                print(f"    This is why the API returns zero values")
        else:
            print(f"  ❌ Main metrics collection failed")
            
    except Exception as e:
        print(f"Error testing main metrics collection: {str(e)}")

if __name__ == "__main__":
    check_database_metrics_storage()
    check_database_growth_api_data_source()
    fix_sqlserver_metrics_collection()
    
    print(f"\nSummary:")
    print(f"  1. Database-specific metrics are stored in DatabaseMetrics")
    print(f"  2. But the API uses SQLServerMetrics")
    print(f"  3. The main collection process doesn't populate database file sizes in SQLServerMetrics")
    print(f"  4. Need to modify the main collection process to include database file sizes") 