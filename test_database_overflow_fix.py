#!/usr/bin/env python
"""
Test script to diagnose and fix arithmetic overflow error in database metrics collection.
Run this script to identify which SQL Server performance counters are causing overflow.
"""

import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from database_monitoring.models import DatabaseServer, Database
from database_monitoring.utils import SQLServerConnector
import logging

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def test_database_metrics_collection():
    """Test database metrics collection with detailed error analysis"""
    
    print("🧪 Testing Database Metrics Collection for Arithmetic Overflow...")
    
    # Get KPLM12DB_SECURITY database specifically mentioned in error
    try:
        kplm_db = Database.objects.filter(name='KPLM12DB_SECURITY').first()
        if not kplm_db:
            print("❌ KPLM12DB_SECURITY database not found")
            return
        
        server = kplm_db.server
        print(f"📊 Testing database: {kplm_db.name} on server: {server.name}")
        
        connector = SQLServerConnector(server)
        
        # Test connection first
        result = connector.test_connection()
        if not result['success']:
            print(f"❌ Connection failed: {result['message']}")
            return
        
        print("✅ Connection successful")
        
        # Test individual SQL queries to isolate the overflow
        print("\n🔍 Testing individual SQL components...")
        
        conn = connector._get_connection()
        cursor = conn.cursor()
        
        # Switch to target database
        try:
            cursor.execute(f"USE [{kplm_db.name}]")
            print(f"✅ Switched to database {kplm_db.name}")
        except Exception as e:
            print(f"❌ Failed to switch to database: {str(e)}")
            return
        
        # Test session metrics
        try:
            cursor.execute("SELECT COUNT(*) FROM sys.dm_exec_sessions WHERE database_id = DB_ID()")
            result = cursor.fetchone()
            print(f"✅ Session count: {result[0]}")
        except Exception as e:
            print(f"❌ Session query failed: {str(e)}")
        
        # Test performance counters that commonly cause overflow
        problematic_counters = [
            'Batch Requests/sec',
            'SQL Compilations/sec',
            'SQL Re-Compilations/sec',
            'Database Cache Memory (KB)',
            'Connection Memory (KB)',
            'Lock Memory (KB)',
            'Page life expectancy',
            'Buffer cache hit ratio',
            'Page reads/sec',
            'Page writes/sec'
        ]
        
        for counter_name in problematic_counters:
            try:
                cursor.execute(f"""
                    SELECT TOP 1 cntr_value, cntr_type 
                    FROM sys.dm_os_performance_counters 
                    WHERE counter_name = '{counter_name}'
                """)
                result = cursor.fetchone()
                if result:
                    value = result[0]
                    counter_type = result[1]
                    print(f"✅ {counter_name}: {value} (type: {counter_type})")
                    
                    # Check if value would cause overflow
                    if value and value > 2147483647:
                        print(f"   ⚠️ WARNING: Value {value} exceeds INT max (2147483647)")
                        print(f"   🔧 Suggested fix: Use CAST({value} AS FLOAT) or BIGINT")
                else:
                    print(f"⚠️ {counter_name}: Not found")
            except Exception as e:
                print(f"❌ {counter_name} query failed: {str(e)}")
        
        # Test wait stats that can cause overflow
        try:
            cursor.execute("""
                SELECT TOP 5 wait_type, waiting_tasks_count, wait_time_ms, max_wait_time_ms
                FROM sys.dm_os_wait_stats 
                WHERE wait_time_ms > 0
                ORDER BY wait_time_ms DESC
            """)
            wait_stats = cursor.fetchall()
            print(f"\n✅ Wait stats query successful, {len(wait_stats)} records")
            
            for wait_stat in wait_stats:
                wait_type, tasks, wait_ms, max_wait = wait_stat
                print(f"   {wait_type}: tasks={tasks}, wait_ms={wait_ms}, max_wait={max_wait}")
                
                # Check for potential overflow values
                if tasks and tasks > 2147483647:
                    print(f"     ⚠️ WARNING: waiting_tasks_count {tasks} exceeds INT max")
                if wait_ms and wait_ms > 2147483647:
                    print(f"     ⚠️ WARNING: wait_time_ms {wait_ms} exceeds INT max")
                    
        except Exception as e:
            print(f"❌ Wait stats query failed: {str(e)}")
        
        cursor.close()
        conn.close()
        
        # Now test the actual metrics collection
        print(f"\n🎯 Testing full database metrics collection...")
        try:
            db_metrics = connector.collect_database_specific_metrics(kplm_db)
            if db_metrics:
                print(f"✅ Database metrics collected successfully!")
                print(f"   Sessions: {db_metrics.current_sessions}")
                print(f"   DB Size: {db_metrics.database_size_mb:.2f} MB")
                print(f"   Buffer Cache Hit: {db_metrics.buffer_cache_hit_ratio:.2f}%")
            else:
                print(f"⚠️ No metrics returned")
        except Exception as e:
            error_msg = str(e)
            print(f"❌ Full metrics collection failed: {error_msg}")
            
            if "Arithmetic overflow" in error_msg or "8115" in error_msg:
                print(f"\n🔍 ARITHMETIC OVERFLOW CONFIRMED!")
                print(f"   This error occurs when SQL Server returns values larger than 2,147,483,647")
                print(f"   Solutions:")
                print(f"   1. Use CAST(value AS BIGINT) or CAST(value AS FLOAT) in SQL")
                print(f"   2. Use safe type conversion in Python (already implemented)")
                print(f"   3. Check which specific field is causing overflow")
            
        print(f"\n🎯 Test completed!")
        
    except Exception as e:
        print(f"❌ Test failed: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == '__main__':
    test_database_metrics_collection() 