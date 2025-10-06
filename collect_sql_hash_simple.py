#!/usr/bin/env python
"""
Simple SQL Hash Collection Script
Collects basic SQL hash data without complex queries to avoid timeouts
"""

import os
import sys
import django
import logging
from datetime import timedelta

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from django.utils import timezone
from database_monitoring.models import DatabaseServer, SQLHashDetailedData
from database_monitoring.utils import SQLServerConnector

logger = logging.getLogger(__name__)

def collect_sql_hash_simple(server_hostname):
    """Collect simple SQL hash data for a specific server"""
    try:
        # Get the server
        server = DatabaseServer.objects.get(hostname=server_hostname, is_active=True)
        print(f"🔍 Collecting SQL hash data for {server.name} ({server.hostname})")
        
        # Connect to database
        connector = SQLServerConnector(server)
        conn = connector._get_connection()
        cursor = conn.cursor()
        
        try:
            # Simple query that won't timeout
            simple_query = """
            SELECT TOP 50
                ABS(CONVERT(BIGINT, qs.query_hash) % 4294967296) AS sql_hash,
                qs.execution_count,
                qs.total_worker_time AS total_cpu_time_ms,
                qs.total_logical_reads,
                qs.total_elapsed_time AS total_elapsed_time_ms,
                (qs.total_elapsed_time - qs.total_worker_time) AS total_wait_time_ms,
                CAST((qs.total_elapsed_time - qs.total_worker_time) AS FLOAT) / NULLIF(qs.execution_count, 0) / 1000.0 AS avg_wait_time_sec,
                CAST(qs.total_elapsed_time AS FLOAT) / NULLIF(qs.execution_count, 0) / 1000.0 AS avg_elapsed_time_sec,
                SUBSTRING(qt.text, 1, 200) AS sample_query_text,
                DB_NAME(r.database_id) AS database_name,
                ISNULL(r.session_id, 0) AS session_id,
                ISNULL(r.wait_type, '') AS wait_type
            FROM sys.dm_exec_query_stats qs
            CROSS APPLY sys.dm_exec_sql_text(qs.sql_handle) AS qt
            LEFT JOIN sys.dm_exec_requests r ON qs.plan_handle = r.plan_handle
            WHERE qt.text IS NOT NULL 
                AND LEN(qt.text) > 0
                AND qs.execution_count > 0
                AND qs.total_elapsed_time > 0
            ORDER BY qs.total_elapsed_time DESC
            """
            
            print(f"🔍 Executing simple query...")
            cursor.execute(simple_query)
            rows = cursor.fetchall()
            print(f"🔍 Query returned {len(rows)} rows")
            
            if len(rows) == 0:
                print(f"ℹ️  No SQL activity found for {server.name}")
                return
            
            # Clean up old records (older than 1 hour)
            one_hour_ago = timezone.now() - timedelta(hours=1)
            old_records_deleted = SQLHashDetailedData.objects.filter(
                server=server,
                collected_at__lt=one_hour_ago
            ).delete()[0]
            
            if old_records_deleted > 0:
                print(f"🗑️  Cleaned up {old_records_deleted} old records")
            
            # Store the data
            collected_at = timezone.now()
            records_created = 0
            
            for row in rows:
                try:
                    sql_hash = str(row[0]) if row[0] else ''
                    sample_query_text = str(row[8]) if row[8] else ''
                    
                    # Skip if no SQL hash or empty query text
                    if not sql_hash or not sample_query_text.strip():
                        continue
                    
                    SQLHashDetailedData.objects.create(
                        server=server,
                        sql_hash=sql_hash,
                        execution_count=int(row[1]) if row[1] else 0,
                        total_cpu_time_ms=int(row[2]) if row[2] else 0,
                        total_logical_reads=int(row[3]) if row[3] else 0,
                        total_elapsed_time_ms=int(row[4]) if row[4] else 0,
                        avg_elapsed_time_sec=float(row[7]) if row[7] else 0,
                        total_wait_time_ms=int(row[5]) if row[5] else 0,
                        avg_wait_time_sec=float(row[6]) if row[6] else 0,
                        sample_query_text=sample_query_text,
                        database_name=str(row[9]) if row[9] else 'system',
                        session_id=int(row[10]) if row[10] else None,
                        wait_type=str(row[11]) if row[11] else '',
                        collected_at=collected_at
                    )
                    records_created += 1
                    
                    if records_created <= 3:  # Log first 3 records
                        print(f"📝 Created record {records_created}: Hash {sql_hash}, Wait {row[5]}ms")
                        
                except Exception as e:
                    print(f"⚠️  Error creating record: {e}")
                    continue
            
            print(f"✅ Successfully created {records_created} SQL hash records for {server.name}")
            
        finally:
            cursor.close()
            conn.close()
            
    except DatabaseServer.DoesNotExist:
        print(f"❌ Server {server_hostname} not found or not active")
    except Exception as e:
        print(f"❌ Error collecting data for {server_hostname}: {e}")

def main():
    """Main function"""
    print("🔧 Simple SQL Hash Collection Tool")
    print("=" * 50)
    
    # Collect for WVKGBPSMNTDBSRV
    collect_sql_hash_simple('172.30.54.28')
    
    print("\n📋 Collection completed!")

if __name__ == "__main__":
    main() 