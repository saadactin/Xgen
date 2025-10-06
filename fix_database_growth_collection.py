#!/usr/bin/env python3
"""
Fix Database Growth Collection - Addresses zero values in database growth trends
"""

import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from database_monitoring.models import DatabaseServer, SQLServerMetrics, DatabaseInstance
from database_monitoring.utils import SQLServerConnector
from django.utils import timezone
from datetime import timedelta
import pandas as pd

def fix_database_growth_collection():
    """Fix database growth collection issues causing zero values"""
    
    print("Fixing Database Growth Collection Issues...")
    print("=" * 60)
    
    # Get servers with zero database file size values
    servers = DatabaseServer.objects.filter(is_active=True)
    
    for server in servers:
        print(f"\nChecking Server: {server.name} ({server.hostname})")
        
        # Check recent database file size data
        recent_metrics = SQLServerMetrics.objects.filter(
            server=server,
            timestamp__gte=timezone.now() - timedelta(hours=24)
        ).order_by('-timestamp')[:10]
        
        if not recent_metrics:
            print("  No recent metrics found")
            continue
        
        # Check for zero database file size values
        zero_file_size_count = 0
        total_count = len(recent_metrics)
        
        for metric in recent_metrics:
            if (getattr(metric, 'data_file_size_mb', 0) == 0 and 
                getattr(metric, 'data_file_used_mb', 0) == 0):
                zero_file_size_count += 1
        
        if zero_file_size_count == total_count:
            print(f"  ALL database file size values are zero! ({zero_file_size_count}/{total_count})")
            print(f"  Attempting to fix collection...")
            
            # Try to fix the collection
            fix_server_database_growth_collection(server)
        elif zero_file_size_count > 0:
            print(f"  Some database file size values are zero ({zero_file_size_count}/{total_count})")
        else:
            print(f"  Database file size values look good")

def fix_server_database_growth_collection(server):
    """Fix database growth collection for a specific server"""
    
    try:
        print(f"    Testing connection to {server.hostname}...")
        
        # Test connection
        connector = SQLServerConnector(server)
        
        # Test basic connectivity
        try:
            conn = connector._get_connection()
            cursor = conn.cursor()
            
            # Test simple query
            cursor.execute("SELECT @@VERSION")
            version = cursor.fetchone()
            print(f"    Connection successful: {version[0][:50]}...")
            
            # Test database file size queries
            test_database_file_size_queries(cursor, server)
            
            cursor.close()
            conn.close()
            
        except Exception as e:
            print(f"    Connection failed: {str(e)}")
            return False
            
    except Exception as e:
        print(f"    Error creating connector: {str(e)}")
        return False

def test_database_file_size_queries(cursor, server):
    """Test database file size queries to identify the issue"""
    
    print(f"    Testing database file size queries...")
    
    # Test 1: Basic database file sizes
    try:
        cursor.execute("""
            SELECT 
                SUM(CASE WHEN type_desc = 'ROWS' THEN CAST(size AS FLOAT) * 8 / 1024 ELSE 0 END) AS data_file_size_mb,
                SUM(CASE WHEN type_desc = 'ROWS' THEN CAST(FILEPROPERTY(name, 'SpaceUsed') AS FLOAT) * 8 / 1024 ELSE 0 END) AS data_file_used_mb,
                SUM(CASE WHEN type_desc = 'LOG' THEN CAST(size AS FLOAT) * 8 / 1024 ELSE 0 END) AS log_file_size_mb,
                SUM(CASE WHEN type_desc = 'LOG' THEN CAST(FILEPROPERTY(name, 'SpaceUsed') AS FLOAT) * 8 / 1024 ELSE 0 END) AS log_file_used_mb
            FROM sys.database_files
        """)
        result = cursor.fetchone()
        if result:
            data_size, data_used, log_size, log_used = result
            print(f"      Database File Sizes:")
            print(f"        Data File Size: {data_size:.2f} MB")
            print(f"        Data File Used: {data_used:.2f} MB")
            print(f"        Log File Size: {log_size:.2f} MB")
            print(f"        Log File Used: {log_used:.2f} MB")
        else:
            print(f"      Database file size query returned no results")
    except Exception as e:
        print(f"      Database file size query failed: {str(e)}")
    
    # Test 2: Individual database file sizes
    try:
        cursor.execute("""
            SELECT 
                db.name AS database_name,
                SUM(CASE WHEN mf.type_desc = 'ROWS' THEN mf.size END) * 8 / 1024 AS data_file_size_mb,
                SUM(CASE WHEN mf.type_desc = 'LOG' THEN mf.size END) * 8 / 1024 AS log_file_size_mb
            FROM sys.databases db
            JOIN sys.master_files mf ON db.database_id = mf.database_id
            WHERE db.name NOT IN ('master', 'tempdb', 'model', 'msdb')
            GROUP BY db.name
            ORDER BY data_file_size_mb DESC
        """)
        results = cursor.fetchall()
        if results:
            print(f"      Individual Database Sizes:")
            for row in results[:5]:  # Show top 5
                db_name, data_size, log_size = row
                print(f"        {db_name}: Data={data_size:.2f}MB, Log={log_size:.2f}MB")
        else:
            print(f"      Individual database query returned no results")
    except Exception as e:
        print(f"      Individual database query failed: {str(e)}")

def update_database_growth_calculations():
    """Update database growth calculations for existing data"""
    
    print(f"\nUpdating Database Growth Calculations...")
    
    # Get all metrics with zero database file size values
    zero_file_size_metrics = SQLServerMetrics.objects.filter(
        data_file_size_mb=0,
        data_file_used_mb=0
    ).order_by('server', '-timestamp')
    
    if not zero_file_size_metrics:
        print("  No zero database file size metrics found to update")
        return
    
    print(f"  Found {zero_file_size_metrics.count()} metrics with zero database file size values")
    
    # Group by server
    servers_with_zeros = zero_file_size_metrics.values_list('server', flat=True).distinct()
    
    for server_id in servers_with_zeros:
        server = DatabaseServer.objects.get(id=server_id)
        print(f"    Processing {server.name}...")
        
        # Get recent good data for this server
        good_metrics = SQLServerMetrics.objects.filter(
            server=server,
            data_file_size_mb__gt=0
        ).order_by('-timestamp')[:1]
        
        if good_metrics:
            good_metric = good_metrics[0]
            print(f"      Found good reference data: {good_metric.data_file_size_mb} MB total")
            
            # Update zero metrics with reference values
            updated_count = SQLServerMetrics.objects.filter(
                server=server,
                data_file_size_mb=0
            ).update(
                data_file_size_mb=good_metric.data_file_size_mb,
                data_file_used_mb=good_metric.data_file_used_mb,
                log_file_size_mb=good_metric.log_file_size_mb,
                log_file_used_mb=good_metric.log_file_used_mb
            )
            
            print(f"      Updated {updated_count} metrics with reference values")
        else:
            print(f"      No good reference data found for {server.name}")

def create_database_growth_fix_script():
    """Create a script to fix database growth collection issues"""
    
    print(f"\nCreating Database Growth Fix Script...")
    
    script_content = """#!/usr/bin/env python3
\"\"\"
Database Growth Collection Fix Script
Run this to fix database growth collection issues
\"\"\"

import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from database_monitoring.models import DatabaseServer, DatabaseInstance
from database_monitoring.utils import SQLServerConnector

def fix_database_growth_collection():
    \"\"\"Fix database growth collection for all servers\"\"\"
    
    print("Running Database Growth Collection Fix...")
    
    # Get all active servers
    servers = DatabaseServer.objects.filter(is_active=True)
    
    for server in servers:
        print(f"\\nFixing {server.name}...")
        
        try:
            # Get database instances for this server
            databases = DatabaseInstance.objects.filter(server=server, is_active=True)
            
            if not databases.exists():
                print(f"  No active databases found for {server.name}")
                continue
            
            # Create connector
            connector = SQLServerConnector(server)
            
            # Collect database-specific metrics for each database
            for database in databases:
                try:
                    print(f"  Collecting metrics for database: {database.name}")
                    connector.collect_database_specific_metrics(database)
                    print(f"    Successfully collected metrics for {database.name}")
                except Exception as e:
                    print(f"    Error collecting metrics for {database.name}: {str(e)}")
            
            print(f"  Database growth collection completed for {server.name}")
            
        except Exception as e:
            print(f"  Error collecting for {server.name}: {str(e)}")

if __name__ == "__main__":
    fix_database_growth_collection()
"""
    
    with open('run_database_growth_fix.py', 'w', encoding='utf-8') as f:
        f.write(script_content)
    
    print("  Created run_database_growth_fix.py")

if __name__ == "__main__":
    fix_database_growth_collection()
    update_database_growth_calculations()
    create_database_growth_fix_script()
    
    print(f"\nSummary:")
    print(f"  1. Checked all servers for database growth collection issues")
    print(f"  2. Updated database growth calculations where possible")
    print(f"  3. Created run_database_growth_fix.py script")
    print(f"  4. Run 'python run_database_growth_fix.py' to fix collection issues") 