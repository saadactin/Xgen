#!/usr/bin/env python
import os
import sys
import django
import logging
from datetime import timedelta

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from django.core.management.base import BaseCommand
from django.utils import timezone
from database_monitoring.models import DatabaseServer, SQLHashDetailedData
from database_monitoring.utils import SQLServerConnector

logger = logging.getLogger(__name__)

class Command(BaseCommand):
    help = 'Collects detailed SQL hash data with comprehensive metrics from PostgreSQL'

    def add_arguments(self, parser):
        parser.add_argument(
            '--server',
            type=str,
            help='Specific server hostname to collect data for'
        )

    def handle(self, *args, **options):
        servers = DatabaseServer.objects.filter(is_active=True)
        
        if options['server']:
            servers = servers.filter(hostname=options['server'])
        
        if not servers.exists():
            self.stdout.write(self.style.WARNING('No active servers found'))
            return
        
        self.stdout.write(f"🔍 Collecting detailed SQL hash data for {servers.count()} server(s)")
        
        for server in servers:
            try:
                self.collect_sql_hash_detailed_data(server)
                self.stdout.write(self.style.SUCCESS(f'✓ Collected detailed SQL hash data for {server.hostname}'))
            except Exception as e:
                self.stdout.write(self.style.ERROR(f'✗ Failed to collect data for {server.hostname}: {str(e)}'))
                logger.error(f'Error collecting detailed SQL hash data for {server.hostname}: {str(e)}', exc_info=True)

    def collect_sql_hash_detailed_data(self, server):
        """Collect and store detailed SQL hash data with comprehensive metrics for a server"""
        connector = SQLServerConnector(server)
        conn = connector._get_connection()
        cursor = conn.cursor()
        
        try:
            # First, let's test with a simple query to see what's available
            test_query = """
            SELECT TOP 5
                qs.query_hash,
                qs.execution_count,
                qs.total_worker_time,
                qs.total_logical_reads,
                qs.total_elapsed_time,
                qt.text AS query_text
            FROM sys.dm_exec_query_stats qs
            CROSS APPLY sys.dm_exec_sql_text(qs.sql_handle) AS qt
            WHERE qt.text IS NOT NULL AND LEN(qt.text) > 0
            ORDER BY qs.total_elapsed_time DESC
            """
            
            self.stdout.write(f"🔍 Testing connection with simple query...")
            cursor.execute(test_query)
            test_rows = cursor.fetchall()
            self.stdout.write(f"🔍 Test query returned {len(test_rows)} rows")
            
            if test_rows:
                self.stdout.write(f"🔍 First test row: {test_rows[0]}")
            
            # Now run the main query - only collect LIVE data
            sql_query = """
            SELECT 
                ABS(CONVERT(BIGINT, qs.query_hash) % 4294967296) AS sql_hash,
                qs.execution_count,
                qs.total_worker_time AS total_cpu_time,
                CAST(qs.total_worker_time AS FLOAT) / NULLIF(qs.execution_count, 0) AS avg_cpu_time,
                qs.total_logical_reads,
                qs.total_elapsed_time AS total_elapsed_time_ms,
                CAST(qs.total_elapsed_time AS FLOAT) / NULLIF(qs.execution_count, 0) / 1000.0 AS avg_elapsed_time_sec,
                -- Wait time calculations
                (qs.total_elapsed_time - qs.total_worker_time) AS total_wait_time_ms,
                CAST((qs.total_elapsed_time - qs.total_worker_time) AS FLOAT) / NULLIF(qs.execution_count, 0) / 1000.0 AS avg_wait_time_sec,
                (qs.total_elapsed_time - qs.total_worker_time) / 1000.0 AS wait_time_sec,
                -- Extract query text
                SUBSTRING(
                    qt.text,
                    (qs.statement_start_offset / 2) + 1,
                    ((CASE WHEN qs.statement_end_offset = -1 
                        THEN DATALENGTH(qt.text)
                        ELSE qs.statement_end_offset 
                      END - qs.statement_start_offset) / 2) + 1
                ) AS sample_query_text,
                -- Session info from active requests (with proper NULL handling)
                ISNULL(r.wait_type, '') AS current_wait_type,
                ISNULL(r.session_id, 0) AS session_id,
                ISNULL(r.status, '') AS session_status,
                -- Database information (always provide a default value)
                CASE 
                    WHEN r.database_id IS NOT NULL THEN ISNULL(DB_NAME(r.database_id), 'system')
                    ELSE 'system'
                END AS database_name,
                -- Wait and blocking information (handle NULLs)
                ISNULL(r.wait_type, '') AS wait_type,
                ISNULL(r.wait_resource, '') AS wait_resource,
                ISNULL(r.blocking_session_id, 0) AS blocking_session_id,
                -- Memory and resource usage (handle NULLs)
                ISNULL(s.memory_usage, 0) AS memory_usage,
                -- Query plan (handle NULLs)
                ISNULL(CAST(qp.query_plan AS NVARCHAR(MAX)), '') AS query_plan,
                -- Placeholder values for percentages (we'll calculate these in Python)
                0.0 AS percent_of_total_wait_time,
                0.0 AS percent_of_total_time,
                qs.total_elapsed_time AS total_response_time_ms,
                CAST(qs.total_elapsed_time AS FLOAT) / NULLIF(qs.execution_count, 0) / 1000.0 AS avg_response_time_sec
            FROM sys.dm_exec_query_stats qs
            CROSS APPLY sys.dm_exec_sql_text(qs.sql_handle) AS qt
            LEFT JOIN sys.dm_exec_requests r ON qs.plan_handle = r.plan_handle
            LEFT JOIN sys.dm_exec_sessions s ON r.session_id = s.session_id
            OUTER APPLY sys.dm_exec_query_plan(qs.plan_handle) AS qp
            WHERE qt.text IS NOT NULL 
                AND LEN(qt.text) > 0
                AND qs.execution_count > 0
                -- Only collect LIVE data - queries that are currently running or recently executed
                AND (
                    -- Currently running queries
                    r.session_id IS NOT NULL
                    OR 
                    -- Queries executed in the last 10 minutes (increased from 5 for testing)
                    qs.last_execution_time > DATEADD(MINUTE, -10, GETDATE())
                )
            ORDER BY (qs.total_elapsed_time - qs.total_worker_time) DESC
            """
            
            cursor.execute(sql_query)
            rows = cursor.fetchall()
            collected_at = timezone.now()
            
            # Debug: Log the number of rows returned
            self.stdout.write(f"🔍 Query returned {len(rows)} rows for {server.hostname}")
            
            if len(rows) == 0:
                self.stdout.write(f"ℹ️  No live SQL activity found in the last 10 minutes for {server.hostname}")
            else:
                self.stdout.write(f"📊 Found {len(rows)} active SQL queries for {server.hostname}")
            
            # Clean up old records (older than 30 days)
            cutoff_date = collected_at - timedelta(days=30)
            SQLHashDetailedData.objects.filter(
                server=server,
                collected_at__lt=cutoff_date
            ).delete()
            
            # Also clean up records older than 1 hour to keep only recent live data
            one_hour_ago = collected_at - timedelta(hours=1)
            old_records_deleted = SQLHashDetailedData.objects.filter(
                server=server,
                collected_at__lt=one_hour_ago
            ).delete()[0]
            
            if old_records_deleted > 0:
                self.stdout.write(f"🗑️  Cleaned up {old_records_deleted} old records (older than 1 hour)")
            
            records_created = 0
            for i, row in enumerate(rows):
                try:
                    # Debug: Log the first few rows to understand the structure
                    if i < 3:
                        self.stdout.write(f"🔍 Row {i}: {row}")
                    
                    sql_hash = str(row[0]) if row[0] else ''
                    sample_query_text = str(row[10]) if len(row) > 10 and row[10] else ''
                    
                    # Skip if no SQL hash or empty query text
                    if not sql_hash or not sample_query_text.strip():
                        continue
                    
                    # Safe conversion with error handling
                    SQLHashDetailedData.objects.create(
                        server=server,
                        sql_hash=sql_hash,
                        execution_count=int(row[1]) if row[1] and str(row[1]).isdigit() else 0,
                        total_cpu_time_ms=int(row[2]) if row[2] and str(row[2]).isdigit() else 0,
                        avg_cpu_time_ms=float(row[3]) if row[3] and str(row[3]).replace('.', '').replace('-', '').isdigit() else 0,
                        total_logical_reads=int(row[4]) if row[4] and str(row[4]).isdigit() else 0,
                        total_elapsed_time_ms=int(row[5]) if len(row) > 5 and row[5] and str(row[5]).isdigit() else 0,
                        avg_elapsed_time_sec=float(row[6]) if len(row) > 6 and row[6] and str(row[6]).replace('.', '').replace('-', '').isdigit() else 0,
                        total_wait_time_ms=int(row[7]) if len(row) > 7 and row[7] and str(row[7]).isdigit() else 0,
                        avg_wait_time_sec=float(row[8]) if len(row) > 8 and row[8] and str(row[8]).replace('.', '').replace('-', '').isdigit() else 0,
                        wait_time_sec=float(row[9]) if len(row) > 9 and row[9] and str(row[9]).replace('.', '').replace('-', '').isdigit() else 0,
                        percent_of_total_wait_time=float(row[20]) if len(row) > 20 and row[20] and str(row[20]).replace('.', '').replace('-', '').isdigit() else 0,
                        total_response_time_ms=int(row[22]) if len(row) > 22 and row[22] and str(row[22]).isdigit() else 0,
                        percent_of_total_time=float(row[21]) if len(row) > 21 and row[21] and str(row[21]).replace('.', '').replace('-', '').isdigit() else 0,
                        avg_response_time_sec=float(row[23]) if len(row) > 23 and row[23] and str(row[23]).replace('.', '').replace('-', '').isdigit() else 0,
                        session_id=int(row[12]) if len(row) > 12 and row[12] and str(row[12]).isdigit() else None,
                        session_status=str(row[13]) if len(row) > 13 and row[13] else '',
                        current_wait_type=str(row[11]) if len(row) > 11 and row[11] else '',
                        # New fields with proper NULL handling - these should now have default values from ISNULL
                        database_name=str(row[14]) if len(row) > 14 and row[14] else 'system',
                        wait_type=str(row[15]) if len(row) > 15 and row[15] else '',
                        wait_resource=str(row[16]) if len(row) > 16 and row[16] else '',
                        blocking_session_id=int(row[17]) if len(row) > 17 and row[17] and str(row[17]).isdigit() else None,
                        memory_usage=int(row[18]) if len(row) > 18 and row[18] and str(row[18]).isdigit() else 0,
                        sample_query_text=sample_query_text,
                        query_plan=str(row[19]) if len(row) > 19 and row[19] else '',
                        collected_at=collected_at
                    )
                    records_created += 1
                    
                    if sample_query_text and len(sample_query_text.strip()) > 0:
                        logger.info(f"Stored detailed SQL data for hash {sql_hash}: {len(sample_query_text)} characters")
                        
                except Exception as e:
                    self.stdout.write(f"⚠️  Error processing row {i}: {e}")
                    self.stdout.write(f"🔍 Row data: {row}")
                    continue
            
            self.stdout.write(f"📊 Created {records_created} detailed SQL hash records for {server.hostname}")
            
        finally:
            cursor.close()
            conn.close() 