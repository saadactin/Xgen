#!/usr/bin/env python3
"""
Test script to debug Log Bytes Flushed query output
"""

import os
import sys
import django
import pyodbc
from datetime import datetime

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from database_monitoring.models import DatabaseServer

def test_log_bytes_flushed_query():
    """Test the Log Bytes Flushed query on all servers"""
    
    servers = DatabaseServer.objects.filter(status='online')
    
    for server in servers:
        print(f"\n🔍 Testing Log Bytes Flushed query for: {server.name}")
        print("=" * 60)
        
        try:
            # Connect to the server
            conn_str = f"DRIVER={{ODBC Driver 17 for SQL Server}};SERVER={server.hostname};DATABASE=master;UID={server.username};PWD={server.password};TrustServerCertificate=yes;"
            conn = pyodbc.connect(conn_str)
            cursor = conn.cursor()
            
            # Test 1: Check if the counter exists
            print("📊 Test 1: Check if Log Bytes Flushed/sec counter exists")
            cursor.execute("""
                SELECT object_name, counter_name, instance_name, cntr_value
                FROM sys.dm_os_performance_counters
                WHERE counter_name LIKE '%Log Bytes Flushed%'
                  AND object_name LIKE '%Databases%'
                ORDER BY object_name, instance_name
            """)
            
            counters = cursor.fetchall()
            if counters:
                print("✅ Found Log Bytes Flushed counters:")
                for counter in counters:
                    print(f"   - {counter[0]}.{counter[1]} ({counter[2]}): {counter[3]}")
            else:
                print("❌ No Log Bytes Flushed counters found")
            
            # Test 2: Check _Total instance specifically
            print("\n📊 Test 2: Check _Total instance")
            cursor.execute("""
                SELECT object_name, counter_name, instance_name, cntr_value
                FROM sys.dm_os_performance_counters
                WHERE counter_name = 'Log Bytes Flushed/sec'
                  AND object_name LIKE '%Databases%'
                  AND instance_name = '_Total'
            """)
            
            total_counter = cursor.fetchone()
            if total_counter:
                print(f"✅ Found _Total counter: {total_counter[3]}")
            else:
                print("❌ _Total counter not found")
            
            # Test 3: Run the original query (without delay)
            print("\n📊 Test 3: Original query (without delay)")
            cursor.execute("""
                SELECT 
                    CAST(cntr_value AS FLOAT) AS log_bytes_flushed_per_sec
                FROM sys.dm_os_performance_counters
                WHERE counter_name = 'Log Bytes Flushed/sec'
                  AND object_name LIKE '%Databases%'
                  AND instance_name = '_Total'
            """)
            
            result = cursor.fetchone()
            if result:
                print(f"✅ Original query result: {result[0]}")
            else:
                print("❌ Original query returned no results")
            
            # Test 4: Run the new query with delay
            print("\n📊 Test 4: New query with 1-second delay")
            cursor.execute("""
                DECLARE @b1 BIGINT, @b2 BIGINT;

                SELECT @b1 = cntr_value
                FROM sys.dm_os_performance_counters
                WHERE counter_name = 'Log Bytes Flushed/sec'
                  AND object_name LIKE '%Databases%'
                  AND instance_name = '_Total';

                WAITFOR DELAY '00:00:01';

                SELECT @b2 = cntr_value
                FROM sys.dm_os_performance_counters
                WHERE counter_name = 'Log Bytes Flushed/sec'
                  AND object_name LIKE '%Databases%'
                  AND instance_name = '_Total';

                SELECT 
                    @b1 AS first_reading,
                    @b2 AS second_reading,
                    @b2 - @b1 AS log_bytes_flushed_per_sec;
            """)
            
            result = cursor.fetchone()
            if result:
                print(f"✅ New query result:")
                print(f"   - First reading: {result[0]}")
                print(f"   - Second reading: {result[1]}")
                print(f"   - Difference (bytes/sec): {result[2]}")
            else:
                print("❌ New query returned no results")
            
            # Test 5: Alternative approach - sum all instances
            print("\n📊 Test 5: Sum all instances (alternative)")
            cursor.execute("""
                SELECT 
                    SUM(CAST(cntr_value AS BIGINT)) AS total_log_bytes_flushed
                FROM sys.dm_os_performance_counters
                WHERE counter_name = 'Log Bytes Flushed/sec'
                  AND object_name LIKE '%Databases%'
            """)
            
            result = cursor.fetchone()
            if result:
                print(f"✅ Sum of all instances: {result[0]}")
            else:
                print("❌ Sum query returned no results")
            
            cursor.close()
            conn.close()
            
        except Exception as e:
            print(f"❌ Error testing {server.name}: {str(e)}")

if __name__ == "__main__":
    test_log_bytes_flushed_query() 