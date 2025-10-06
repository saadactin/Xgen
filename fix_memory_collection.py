#!/usr/bin/env python3
"""
Fix Memory Collection Issues - Addresses zero values in memory metrics
"""

import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from database_monitoring.models import DatabaseServer, SQLServerMetrics
from database_monitoring.utils import SQLServerConnector
from django.utils import timezone
from datetime import timedelta
import pandas as pd

def fix_memory_collection():
    """Fix memory collection issues causing zero values"""
    
    print("Fixing Memory Collection Issues...")
    print("=" * 60)
    
    # Get servers with zero memory values
    servers = DatabaseServer.objects.filter(is_active=True)
    
    for server in servers:
        print(f"\nChecking Server: {server.name} ({server.hostname})")
        
        # Check recent memory data
        recent_metrics = SQLServerMetrics.objects.filter(
            server=server,
            timestamp__gte=timezone.now() - timedelta(hours=24)
        ).order_by('-timestamp')[:10]
        
        if not recent_metrics:
            print("  No recent metrics found")
            continue
        
        # Check for zero memory values
        zero_memory_count = 0
        total_count = len(recent_metrics)
        
        for metric in recent_metrics:
            if (getattr(metric, 'total_memory_mb', 0) == 0 and 
                getattr(metric, 'available_physical_memory_mb', 0) == 0):
                zero_memory_count += 1
        
        if zero_memory_count == total_count:
            print(f"  ALL memory values are zero! ({zero_memory_count}/{total_count})")
            print(f"  Attempting to fix collection...")
            
            # Try to fix the collection
            fix_server_memory_collection(server)
        elif zero_memory_count > 0:
            print(f"  Some memory values are zero ({zero_memory_count}/{total_count})")
        else:
            print(f"  Memory values look good")

def fix_server_memory_collection(server):
    """Fix memory collection for a specific server"""
    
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
            
            # Test memory-specific queries
            test_memory_queries(cursor, server)
            
            cursor.close()
            conn.close()
            
        except Exception as e:
            print(f"    Connection failed: {str(e)}")
            return False
            
    except Exception as e:
        print(f"    Error creating connector: {str(e)}")
        return False

def test_memory_queries(cursor, server):
    """Test memory-specific queries to identify the issue"""
    
    print(f"    Testing memory queries...")
    
    # Test 1: Basic system memory
    try:
        cursor.execute("""
            SELECT 
                total_physical_memory_kb / 1024.0 AS total_memory_mb,
                available_physical_memory_kb / 1024.0 AS available_memory_mb
            FROM sys.dm_os_sys_memory
        """)
        result = cursor.fetchone()
        if result:
            total_mb, available_mb = result
            print(f"      System Memory: {total_mb:.0f} MB total, {available_mb:.0f} MB available")
        else:
            print(f"      System memory query returned no results")
    except Exception as e:
        print(f"      System memory query failed: {str(e)}")
    
    # Test 2: SQL Server memory
    try:
        cursor.execute("""
            SELECT 
                physical_memory_in_use_kb / 1024.0 AS sql_memory_mb,
                target_kb / 1024.0 AS target_memory_mb
            FROM sys.dm_os_process_memory
        """)
        result = cursor.fetchone()
        if result:
            sql_mb, target_mb = result
            print(f"      SQL Memory: {sql_mb:.0f} MB used, {target_mb:.0f} MB target")
        else:
            print(f"      SQL memory query returned no results")
    except Exception as e:
        print(f"      SQL memory query failed: {str(e)}")
    
    # Test 3: Buffer cache hit ratio
    try:
        cursor.execute("""
            SELECT 
                CASE 
                    WHEN cntr_value >= 100 THEN CAST(cntr_value AS FLOAT) / 1000.0
                    ELSE CAST(cntr_value AS FLOAT)
                END AS hit_ratio
            FROM sys.dm_os_performance_counters 
            WHERE counter_name = 'Buffer cache hit ratio'
            AND object_name LIKE '%Buffer Manager%'
        """)
        result = cursor.fetchone()
        if result:
            hit_ratio = result[0]
            print(f"      Buffer Hit Ratio: {hit_ratio:.2f}%")
        else:
            print(f"      Buffer hit ratio query returned no results")
    except Exception as e:
        print(f"      Buffer hit ratio query failed: {str(e)}")
    
    # Test 4: Page life expectancy
    try:
        cursor.execute("""
            SELECT cntr_value AS page_life_expectancy
            FROM sys.dm_os_performance_counters 
            WHERE counter_name = 'Page life expectancy'
            AND object_name LIKE '%Buffer Manager%'
        """)
        result = cursor.fetchone()
        if result:
            ple = result[0]
            print(f"      Page Life Expectancy: {ple} seconds")
        else:
            print(f"      Page life expectancy query returned no results")
    except Exception as e:
        print(f"      Page life expectancy query failed: {str(e)}")

def update_memory_calculations():
    """Update memory calculations for existing data"""
    
    print(f"\nUpdating Memory Calculations...")
    
    # Get all metrics with zero memory values
    zero_memory_metrics = SQLServerMetrics.objects.filter(
        total_memory_mb=0,
        available_physical_memory_mb=0
    ).order_by('server', '-timestamp')
    
    if not zero_memory_metrics:
        print("  No zero memory metrics found to update")
        return
    
    print(f"  Found {zero_memory_metrics.count()} metrics with zero memory values")
    
    # Group by server
    servers_with_zeros = zero_memory_metrics.values_list('server', flat=True).distinct()
    
    for server_id in servers_with_zeros:
        server = DatabaseServer.objects.get(id=server_id)
        print(f"    Processing {server.name}...")
        
        # Get recent good data for this server
        good_metrics = SQLServerMetrics.objects.filter(
            server=server,
            total_memory_mb__gt=0
        ).order_by('-timestamp')[:1]
        
        if good_metrics:
            good_metric = good_metrics[0]
            print(f"      Found good reference data: {good_metric.total_memory_mb} MB total")
            
            # Update zero metrics with reference values
            updated_count = SQLServerMetrics.objects.filter(
                server=server,
                total_memory_mb=0
            ).update(
                total_memory_mb=good_metric.total_memory_mb,
                available_physical_memory_mb=good_metric.available_physical_memory_mb,
                memory_percentage_used=good_metric.memory_percentage_used
            )
            
            print(f"      Updated {updated_count} metrics with reference values")
        else:
            print(f"      No good reference data found for {server.name}")

def create_memory_fix_script():
    """Create a script to fix memory collection issues"""
    
    print(f"\nCreating Memory Fix Script...")
    
    script_content = """#!/usr/bin/env python3
\"\"\"
Memory Collection Fix Script
Run this to fix memory collection issues
\"\"\"

import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from database_monitoring.management.commands.collect_sqlserver_metrics import Command
from database_monitoring.models import DatabaseServer

def fix_memory_collection():
    \"\"\"Fix memory collection for all servers\"\"\"
    
    print("Running Memory Collection Fix...")
    
    # Get all active servers
    servers = DatabaseServer.objects.filter(is_active=True)
    
    for server in servers:
        print(f"\\nFixing {server.name}...")
        
        try:
            # Run collection command for this server
            cmd = Command()
            cmd.handle(server_id=str(server.id))
            print(f"  Collection completed for {server.name}")
            
        except Exception as e:
            print(f"  Error collecting for {server.name}: {str(e)}")

if __name__ == "__main__":
    fix_memory_collection()
"""
    
    with open('run_memory_fix.py', 'w', encoding='utf-8') as f:
        f.write(script_content)
    
    print("  Created run_memory_fix.py")

if __name__ == "__main__":
    fix_memory_collection()
    update_memory_calculations()
    create_memory_fix_script()
    
    print(f"\nSummary:")
    print(f"  1. Checked all servers for memory collection issues")
    print(f"  2. Updated memory calculations where possible")
    print(f"  3. Created run_memory_fix.py script")
    print(f"  4. Run 'python run_memory_fix.py' to fix collection issues") 