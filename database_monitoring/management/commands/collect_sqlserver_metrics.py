from django.core.management.base import BaseCommand
from django.utils import timezone
from database_monitoring.models import DatabaseServer, SQLServerMetricHistory, SQLStatementStats
from database_monitoring.utils import SQLServerConnector
import logging

logger = logging.getLogger(__name__)

class Command(BaseCommand):
    help = 'Collect SQL Server metrics from all configured servers and store in history'

    def add_arguments(self, parser):
        parser.add_argument(
            '--server-id',
            type=str,
            help='Collect metrics for a specific server ID only',
        )

    def handle(self, *args, **options):
        servers = DatabaseServer.objects.filter(status='online')
        
        if options['server_id']:
            servers = servers.filter(id=options['server_id'])
        
        if not servers.exists():
            self.stdout.write(
                self.style.WARNING('No online SQL Server instances found.')
            )
            return

        self.stdout.write(f'Starting metric collection for {servers.count()} server(s)...')
        
        for server in servers:
            try:
                self.collect_metrics_for_server(server)
                self.stdout.write(
                    self.style.SUCCESS(f'✓ Collected metrics for {server.name}')
                )
            except Exception as e:
                self.stdout.write(
                    self.style.ERROR(f'✗ Failed to collect metrics for {server.name}: {str(e)}')
                )
                logger.error(f'Failed to collect metrics for server {server.name}: {str(e)}')

    def collect_metrics_for_server(self, server):
        """Collect all metrics for a specific server"""
        connector = SQLServerConnector(server)
        connection = connector._get_connection()
        cursor = connection.cursor()
        
        try:
            # Collect all metrics
            metrics = {}
            
            # 1. Backup Metrics
            metrics.update(self.collect_backup_metrics(cursor))
            
            # 2. Connection Metrics
            metrics.update(self.collect_connection_metrics(cursor))
            
            # 3. CPU Metrics
            metrics.update(self.collect_cpu_metrics(cursor))
            
            # 4. Disk Metrics
            metrics.update(self.collect_disk_metrics(cursor))
            
            # 5. Page Reads/Writes Metrics
            metrics.update(self.collect_page_io_metrics(cursor))
            
            # 6. Memory Metrics
            memory_metrics = self.collect_memory_metrics(cursor)
            metrics.update(memory_metrics)
            
            # Store in database
            SQLServerMetricHistory.objects.create(
                server=server,
                timestamp=timezone.now(),
                metrics=metrics
            )
            
            # Also store in SQLServerMetrics table for memory monitoring APIs
            self.store_in_sqlserver_metrics(server, metrics, memory_metrics)
            # --- Collect and store SQL statement stats ---
            sql = '''
            WITH query_stats AS (
                SELECT 
                    -- Normalize query hash to positive integer
                    query_hash_normalized = 
                        ABS(CONVERT(BIGINT, qs.query_hash) % 4294967296),
                    qs.execution_count,
                    qs.total_worker_time,
                    qs.total_logical_reads,
                    qs.total_elapsed_time,
                    -- Calculate wait time (elapsed - CPU time)
                    total_wait_time_ms = qs.total_elapsed_time - qs.total_worker_time,
                    -- Extract query text
                    SUBSTRING(
                        qt.text,
                        (qs.statement_start_offset / 2) + 1,
                        ((CASE WHEN qs.statement_end_offset = -1 
                            THEN DATALENGTH(qt.text)
                            ELSE qs.statement_end_offset 
                          END - qs.statement_start_offset) / 2) + 1
                    ) AS query_text,
                    -- Current wait information
                    r.wait_type,
                    r.wait_time AS current_wait_time_ms,
                    r.session_id,
                    r.status
                FROM sys.dm_exec_query_stats qs
                CROSS APPLY sys.dm_exec_sql_text(qs.sql_handle) AS qt
                LEFT JOIN sys.dm_exec_requests r 
                    ON qs.plan_handle = r.plan_handle
            ),
         
            agg AS (
                SELECT 
                    query_hash_normalized AS sql_hash,
                    SUM(execution_count) AS total_executions,
                    SUM(total_worker_time) AS total_cpu_time,
                    SUM(CAST(total_worker_time AS FLOAT)) / NULLIF(SUM(execution_count), 0) AS avg_cpu_time,
                    SUM(total_logical_reads) AS total_logical_reads,
                    SUM(total_elapsed_time) AS total_elapsed_time_ms,
                    SUM(CAST(total_elapsed_time AS FLOAT)) / NULLIF(SUM(execution_count), 0) / 1000.0 AS avg_elapsed_time_sec,
                    -- Wait time calculations
                    SUM(total_wait_time_ms) AS total_wait_time_ms,
                    SUM(CAST(total_wait_time_ms AS FLOAT)) / NULLIF(SUM(execution_count), 0) / 1000.0 AS avg_wait_time_sec,
                    MIN(query_text) AS sample_query_text,
                    MAX(wait_type) AS current_wait_type,
                    MAX(session_id) AS session_id,
                    MAX(status) AS session_status
                FROM query_stats
                GROUP BY query_hash_normalized
            ),
         
            total_wait AS (
                SELECT SUM(total_wait_time_ms) AS grand_total_wait_time_ms FROM agg
            ),
            total_elapsed AS (
                SELECT SUM(total_elapsed_time_ms) AS grand_total_elapsed_time_ms FROM agg
            )
         
            SELECT 
                a.sql_hash AS [SQL Hash],
                a.total_executions AS [Execution Count],
                a.total_cpu_time AS [Total CPU Time (ms)],
                a.avg_cpu_time AS [Avg CPU Time (ms)],
                a.current_wait_type AS [Current Wait Type],
                a.session_id AS [Session ID],
                a.session_status AS [Session Status],
                -- Wait time metrics (primary chart data)
                a.total_wait_time_ms / 1000.0 AS [Wait Time (sec)],
                a.total_wait_time_ms AS [Total Wait Time (ms)],
                ROUND((a.total_wait_time_ms * 100.0) / NULLIF(w.grand_total_wait_time_ms, 0), 2) AS [% of Total Wait Time],
                a.avg_wait_time_sec AS [Average Wait Time (sec)],
                -- Elapsed time metrics
                a.total_elapsed_time_ms AS [Total Response Time (ms)],
                ROUND((a.total_elapsed_time_ms * 100.0) / NULLIF(t.grand_total_elapsed_time_ms, 0), 2) AS [% of Total Time],
                a.avg_elapsed_time_sec AS [Average Elapsed Time (sec)],
                a.sample_query_text AS [Sample Query Text],
                GETDATE() AS [Report Generated At]
            
            FROM 
                agg a
            CROSS JOIN total_elapsed t
            CROSS JOIN total_wait w
            WHERE session_id <> ''
            ORDER BY a.total_wait_time_ms DESC;
            '''
            cursor.execute(sql)
            now = timezone.now()
            collected_at = now  # Use actual collection time instead of rounding to hour
            for row in cursor.fetchall():
                # New query returns 16 columns:
                # 0: SQL Hash, 1: Execution Count, 2: Total CPU Time (ms), 3: Avg CPU Time (ms),
                # 4: Current Wait Type, 5: Session ID, 6: Session Status, 7: Wait Time (sec),
                # 8: Total Wait Time (ms), 9: % of Total Wait Time, 10: Average Wait Time (sec),
                # 11: Total Response Time (ms), 12: % of Total Time, 13: Average Elapsed Time (sec),
                # 14: Sample Query Text, 15: Report Generated At
                
                sql_hash = str(row[0]) if row[0] else ''
                total_wait_time_sec = float(row[7]) if row[7] is not None else 0  # Wait Time (sec)
                query_text = str(row[14]) if row[14] else ''  # Sample Query Text
                
                # Only create records for queries with active sessions (filtered by WHERE clause)
                if sql_hash:
                    SQLStatementStats.objects.create(
                        server=server,
                        sql_hash=sql_hash,
                        avg_elapsed_time_sec=total_wait_time_sec,  # <-- Store total wait time in this field
                        query_text=query_text,
                        collected_at=collected_at
                    )
            
        finally:
            cursor.close()
            connection.close()

    def collect_backup_metrics(self, cursor):
        """Collect backup-related metrics with permission handling"""
        metrics = {}
        
        try:
            # Active backup jobs - Use alternative approach that doesn't require msdb permissions
            cursor.execute("""
                SELECT COUNT(*) as active_backup_count
                FROM sys.dm_exec_requests r
                JOIN sys.dm_exec_sessions s ON r.session_id = s.session_id
                CROSS APPLY sys.dm_exec_sql_text(r.sql_handle) AS t
                WHERE r.command IN ('BACKUP DATABASE', 'BACKUP LOG')
                  AND r.status IN ('running', 'runnable', 'pending')
            """)
            result = cursor.fetchone()
            metrics['active_backup_jobs'] = result[0] if result else 0
            
            # Longest time without backup - Use backup history
            cursor.execute("""
                SELECT ISNULL(MAX(DATEDIFF(HOUR, backup_finish_date, GETDATE())), 0) as hours_without_backup
                FROM msdb.dbo.backupset
                WHERE backup_finish_date IS NOT NULL
                  AND backup_finish_date > DATEADD(DAY, -30, GETDATE())
            """)
            result = cursor.fetchone()
            metrics['longest_without_backup'] = result[0] if result else 0
            
            # Longest time without full backup - Use backup history for full backups
            cursor.execute("""
                SELECT ISNULL(MAX(DATEDIFF(HOUR, backup_finish_date, GETDATE())), 0) as hours_without_full_backup
                FROM msdb.dbo.backupset
                WHERE type = 'D'  -- Full backup
                  AND backup_finish_date IS NOT NULL
                  AND backup_finish_date > DATEADD(DAY, -30, GETDATE())
            """)
            result = cursor.fetchone()
            metrics['longest_without_full_backup'] = result[0] if result else 0
            
            # Longest time without log backup - Simplified approach
            metrics['longest_without_log_backup'] = metrics['longest_without_backup']
            
            # Transaction log size - Use sys.master_files instead of msdb
            cursor.execute("""
                SELECT SUM(CAST(size AS BIGINT) * 8 / 1024.0) as log_size_mb
                FROM sys.master_files
                WHERE type = 1
            """)
            result = cursor.fetchone()
            metrics['transaction_log_size'] = float(result[0]) if result and result[0] else 0.0
            
            # Backup assets - Simplified approach using file system info
            cursor.execute("""
                SELECT SUM(CAST(size AS BIGINT) * 8 / 1024.0 / 1024.0) as backup_assets_gb
                FROM sys.master_files
                WHERE type IN (0, 1)  -- Data and log files
            """)
            result = cursor.fetchone()
            metrics['backup_assets'] = float(result[0]) if result and result[0] else 0.0
            
        except Exception as e:
            logger.warning(f"Failed to collect backup metrics: {str(e)}")
            metrics.update({
                'active_backup_jobs': 0,
                'longest_without_backup': 0,
                'longest_without_full_backup': 0,
                'longest_without_log_backup': 0,
                'transaction_log_size': 0.0,
                'backup_assets': 0.0
            })
        
        return metrics

    def collect_connection_metrics(self, cursor):
        """Collect connection-related metrics using specific queries"""
        metrics = {}
        
        try:
            # Connected Devices - using host_name from sys.dm_exec_sessions
            cursor.execute("""
                SELECT COUNT(DISTINCT host_name) AS distinct_connected_clients
                FROM sys.dm_exec_sessions
                WHERE is_user_process = 1 AND host_name IS NOT NULL
            """)
            result = cursor.fetchone()
            metrics['connected_devices'] = result[0] if result else 0
            
            # Connected Users - using login_name from sys.dm_exec_sessions
            cursor.execute("""
                SELECT COUNT(DISTINCT login_name) AS distinct_connected_users
                FROM sys.dm_exec_sessions
                WHERE is_user_process = 1 AND login_name IS NOT NULL
            """)
            result = cursor.fetchone()
            metrics['connected_users'] = result[0] if result else 0
            
            # Sessions - total sessions (all sessions)
            cursor.execute("""
                SELECT COUNT(*) AS total_connected_sessions
                FROM sys.dm_exec_sessions
            """)
            result = cursor.fetchone()
            metrics['sessions'] = result[0] if result else 0
            
            # Active Sessions - using the new query
            cursor.execute("""
                SELECT 
                    COUNT(*) AS active_session_count
                FROM 
                    sys.dm_exec_sessions s
                JOIN 
                    sys.dm_exec_requests r
                    ON s.session_id = r.session_id
                WHERE 
                    s.is_user_process = 1
            """)
            result = cursor.fetchone()
            metrics['active_sessions'] = result[0] if result else 0
            
            # Blocked Sessions - using the new query
            cursor.execute("""
                SELECT 
                    COUNT(*) AS blocked_session_count
                FROM 
                    sys.dm_exec_requests
                WHERE 
                    blocking_session_id <> 0
            """)
            result = cursor.fetchone()
            metrics['blocked_sessions'] = result[0] if result else 0
            
        except Exception as e:
            logger.warning(f"Failed to collect connection metrics: {str(e)}")
            metrics.update({
                'connected_devices': 0,
                'connected_users': 0,
                'sessions': 0,
                'active_sessions': 0,
                'blocked_sessions': 0
            })
        
        return metrics

    def collect_cpu_metrics(self, cursor):
        """Collect CPU-related metrics using specific queries"""
        metrics = {}
        
        try:
            # 1. Core Count - using cpu_count (actual logical processors)
            cursor.execute("""
                SELECT cpu_count
                FROM sys.dm_os_sys_info
            """)
            result = cursor.fetchone()
            metrics['core_count'] = result[0] if result else 0
            
            # 2. Instance CPU Utilization (%) - using the provided query
            cursor.execute("""
                SELECT TOP 1
                    100 - CAST(rb.record AS XML).value('(//SystemIdle)[1]', 'int') AS [Total CPU Usage (%)]
                FROM sys.dm_os_ring_buffers rb
                JOIN sys.dm_os_sys_info sys ON 1 = 1
                WHERE rb.ring_buffer_type = N'RING_BUFFER_SCHEDULER_MONITOR'
                  AND rb.record LIKE '%<SystemHealth>%'
                ORDER BY rb.timestamp DESC
            """)
            result = cursor.fetchone()
            metrics['instance_cpu_utilization'] = float(result[0]) if result and result[0] is not None else 0.0
            
            # 3. OS CPU Utilization (%)
            cursor.execute("""
                SELECT TOP 1 100 - SystemIdle
                FROM (
                   SELECT record.value('(./Record/@id)[1]', 'int') AS record_id,
                          record.value('(./Record/SchedulerMonitorEvent/SystemHealth/SystemIdle)[1]', 'int') AS SystemIdle
                   FROM (
                       SELECT CAST(record AS XML) AS record
                       FROM sys.dm_os_ring_buffers
                       WHERE ring_buffer_type = N'RING_BUFFER_SCHEDULER_MONITOR'
                       AND record LIKE '%<SystemHealth>%'
                   ) AS x
                ) AS y
                ORDER BY record_id DESC
            """)
            result = cursor.fetchone()
            metrics['os_cpu_utilization'] = float(result[0]) if result and result[0] is not None else 0.0
            
            # 4. Signal Waits (Runnable Waits %)
            cursor.execute("""
                SELECT 
                    CAST(
                        100.0 * SUM(runnable_tasks_count) / NULLIF(SUM(current_tasks_count), 0)
                        AS DECIMAL(5,2)
                    ) AS runnable_waits_percent
                FROM sys.dm_os_schedulers
                WHERE status = 'VISIBLE ONLINE'
            """)
            result = cursor.fetchone()
            metrics['signal_waits'] = float(result[0]) if result and result[0] is not None else 0.0
            
            # 5. Round-trip time measurement
            cursor.execute("""
                SELECT DATEDIFF(MILLISECOND, SYSDATETIME(), (SELECT SYSDATETIME())) AS round_trip_time_ms
            """)
            result = cursor.fetchone()
            metrics['round_trip_time_ms'] = float(result[0]) if result and result[0] is not None else 0.0
            
        except Exception as e:
            logger.warning(f"Failed to collect CPU metrics: {str(e)}")
            metrics.update({
                'core_count': 0,
                'instance_cpu_utilization': 0.0,
                'os_cpu_utilization': 0.0,
                'signal_waits': 0.0,
                'round_trip_time_ms': 0.0
            })
        
        return metrics

    def collect_disk_metrics(self, cursor):
        """Collect disk-related metrics"""
        metrics = {}
        
        try:
            # Disk queue length (original calculation for compatibility)
            cursor.execute("""
                SELECT ISNULL(AVG(io_stall / NULLIF(num_of_reads + num_of_writes, 0)), 0) as disk_queue_length
                FROM sys.dm_io_virtual_file_stats(NULL, NULL)
            """)
            result = cursor.fetchone()
            metrics['disk_queue_length'] = float(result[0]) if result and result[0] else 0.0
            
            # NEW: Total I/O Wait Time using the provided script
            cursor.execute("""
                SELECT 
                    AVG(vfs.io_stall) / 1000.0 AS avg_io_wait_sec_per_file,
                    GETDATE() AS sample_time
                FROM sys.dm_io_virtual_file_stats(NULL, NULL) AS vfs
            """)
            result = cursor.fetchone()
            metrics['avg_io_wait_sec_per_file'] = float(result[0]) if result and result[0] else 0.0
            
            # Basic I/O stats for compatibility
            cursor.execute("""
                SELECT 
                    SUM(num_of_reads) as total_reads,
                    SUM(num_of_writes) as total_writes,
                    SUM(io_stall_read_ms) as read_stall_ms,
                    SUM(io_stall_write_ms) as write_stall_ms
                FROM sys.dm_io_virtual_file_stats(NULL, NULL)
            """)
            result = cursor.fetchone()
            if result:
                metrics['total_reads'] = result[0] if result[0] else 0
                metrics['total_writes'] = result[1] if result[1] else 0
                metrics['read_stall_ms'] = float(result[2]) if result[2] else 0.0
                metrics['write_stall_ms'] = float(result[3]) if result[3] else 0.0
            else:
                metrics.update({
                    'total_reads': 0,
                    'total_writes': 0,
                    'read_stall_ms': 0.0,
                    'write_stall_ms': 0.0
                })
            
            # NEW: Read I/O Wait Time using the provided script
            cursor.execute("""
                SELECT 
                    AVG(vfs.io_stall_read_ms) / 1000.0 AS avg_read_io_wait_sec,
                    GETDATE() AS captured_at
                FROM sys.dm_io_virtual_file_stats(NULL, NULL) AS vfs
            """)
            result = cursor.fetchone()
            metrics['avg_read_io_wait_sec'] = float(result[0]) if result and result[0] else 0.0
            
            # NEW: Write I/O Wait Time using the provided script
            cursor.execute("""
                SELECT 
                   avg(vfs.io_stall_write_ms) / 1000.0 AS AVG_write_io_wait_sec,
                    GETDATE() AS captured_at
                FROM sys.dm_io_virtual_file_stats(NULL, NULL) AS vfs
            """)
            result = cursor.fetchone()
            metrics['avg_write_io_wait_sec'] = float(result[0]) if result and result[0] else 0.0
            
        except Exception as e:
            logger.warning(f"Failed to collect disk metrics: {str(e)}")
            metrics.update({
                'disk_queue_length': 0.0,
                'avg_io_wait_sec_per_file': 0.0,
                'total_reads': 0,
                'total_writes': 0,
                'read_stall_ms': 0.0,
                'write_stall_ms': 0.0,
                'avg_read_io_wait_sec': 0.0,
                'avg_write_io_wait_sec': 0.0
            })
        
        return metrics 

    def collect_page_io_metrics(self, cursor):
        """Collect page reads and page writes metrics using the specific queries"""
        metrics = {}
        
        try:
            # Page Reads (pages/s) - using the provided query
            page_reads_query = """
            DECLARE @read1 BIGINT, @read2 BIGINT;
            SELECT @read1 = cntr_value
            FROM sys.dm_os_performance_counters
            WHERE counter_name = 'Page reads/sec'
              AND object_name LIKE '%Buffer Manager%';
            WAITFOR DELAY '00:00:01';
            SELECT @read2 = cntr_value
            FROM sys.dm_os_performance_counters
            WHERE counter_name = 'Page reads/sec'
              AND object_name LIKE '%Buffer Manager%';
            SELECT 
                @read2 - @read1 AS page_reads_per_sec,
                GETDATE() AS captured_at;
            """
            
            cursor.execute(page_reads_query)
            result = cursor.fetchone()
            metrics['page_reads_per_sec'] = int(result[0]) if result and result[0] else 0
            
            # Page Writes (pages/s) - similar query for writes
            page_writes_query = """
            DECLARE @write1 BIGINT, @write2 BIGINT;
            SELECT @write1 = cntr_value
            FROM sys.dm_os_performance_counters
            WHERE counter_name = 'Page writes/sec'
              AND object_name LIKE '%Buffer Manager%';
            WAITFOR DELAY '00:00:01';
            SELECT @write2 = cntr_value
            FROM sys.dm_os_performance_counters
            WHERE counter_name = 'Page writes/sec'
              AND object_name LIKE '%Buffer Manager%';
            SELECT 
                @write2 - @write1 AS page_writes_per_sec,
                GETDATE() AS captured_at;
            """
            
            cursor.execute(page_writes_query)
            result = cursor.fetchone()
            metrics['page_writes_per_sec'] = int(result[0]) if result and result[0] else 0
            
        except Exception as e:
            logger.warning(f"Failed to collect page I/O metrics: {str(e)}")
            metrics.update({
                'page_reads_per_sec': 0,
                'page_writes_per_sec': 0
            })
        
        return metrics 

    def collect_memory_metrics(self, cursor):
        """Collect memory-related metrics with overflow protection"""
        metrics = {}
        
        try:
            # Buffer Cache Hit Ratio - with safe casting
            cursor.execute("""
                SELECT 
                    CAST(
                        (100.0 *
                         (SELECT CAST(cntr_value AS BIGINT)
                          FROM sys.dm_os_performance_counters 
                          WHERE counter_name = 'Buffer cache hit ratio'
                            AND object_name LIKE '%Buffer Manager%')
                        /
                         NULLIF(
                           (SELECT CAST(cntr_value AS BIGINT)
                            FROM sys.dm_os_performance_counters 
                            WHERE counter_name = 'Buffer cache hit ratio base'
                              AND object_name LIKE '%Buffer Manager%')
                         , 0)
                        ) AS DECIMAL(10,2)
                    ) AS [Buffer Cache Hit Ratio (%)]
            """)
            result = cursor.fetchone()
            metrics['buffer_cache_hit_ratio'] = float(result[0]) if result and result[0] is not None else 0.0
            
            # Buffer Cache Size (MB) - with safe casting
            cursor.execute("""
                SELECT 
                    CAST(SUM(CAST(cntr_value AS BIGINT)) * 8.0 / 1024 AS DECIMAL(10,2)) AS [Buffer Cache Size (MB)]
                FROM sys.dm_os_performance_counters
                WHERE counter_name = 'Database pages'
                  AND object_name LIKE '%Buffer Manager%'
            """)
            result = cursor.fetchone()
            metrics['buffer_cache_size_mb'] = float(result[0]) if result and result[0] is not None else 0.0
            
            # Log Bytes Flushed per Second - simplified without WAITFOR
            cursor.execute("""
                SELECT 
                    CAST(cntr_value AS BIGINT) AS log_bytes_flushed_per_sec
                FROM sys.dm_os_performance_counters
                WHERE counter_name = 'Log Bytes Flushed/sec'
                  AND object_name LIKE '%Databases%'
                  AND instance_name = '_Total'
            """)
            result = cursor.fetchone()
            metrics['log_bytes_flushed_per_sec'] = float(result[0]) if result and result[0] is not None else 0.0
            
            # Log Flushes per Second - with safe casting
            cursor.execute("""
                SELECT 
                    CAST(cntr_value AS BIGINT) AS log_flushes_per_sec
                FROM sys.dm_os_performance_counters
                WHERE counter_name = 'Log Flushes/sec'
                  AND object_name LIKE '%Databases%'
            """)
            result = cursor.fetchone()
            metrics['log_flushes_per_sec'] = float(result[0]) if result and result[0] is not None else 0.0
            
            # O/S Memory Utilization (%) - with safe BIGINT casting
            cursor.execute("""
                SELECT 
                    CAST((CAST(total_physical_memory_kb AS BIGINT) - CAST(available_physical_memory_kb AS BIGINT)) * 100.0 
                         / NULLIF(CAST(total_physical_memory_kb AS BIGINT), 0) AS DECIMAL(5,2)) AS [O/S Memory Utilization (%)],
                    CAST(CAST(total_physical_memory_kb AS BIGINT) / 1024.0 AS DECIMAL(10,2)) AS total_memory_mb,
                    CAST(CAST(available_physical_memory_kb AS BIGINT) / 1024.0 AS DECIMAL(10,2)) AS available_physical_memory_mb,
                    CAST((CAST(total_physical_memory_kb AS BIGINT) - CAST(available_physical_memory_kb AS BIGINT)) / 1024.0 AS DECIMAL(10,2)) AS memory_usage_mb
                FROM sys.dm_os_sys_memory
            """)
            result = cursor.fetchone()
            if result:
                os_memory_utilization = float(result[0]) if result[0] is not None else 0.0
                total_memory = float(result[1]) if result[1] is not None else 0.0
                available_memory = float(result[2]) if result[2] is not None else 0.0
                memory_usage = float(result[3]) if result[3] is not None else 0.0
                
                metrics['memory_percentage_used'] = os_memory_utilization
                metrics['total_memory_mb'] = total_memory
                metrics['available_physical_memory_mb'] = available_memory
                metrics['memory_usage_mb'] = memory_usage
            else:
                metrics.update({
                    'memory_usage_mb': 0.0,
                    'total_memory_mb': 0.0,
                    'available_physical_memory_mb': 0.0,
                    'memory_percentage_used': 0.0
                })
            
            # Page Life Expectancy - with safe casting
            cursor.execute("""
                SELECT 
                    CAST(cntr_value AS BIGINT) AS page_life_expectancy
                FROM sys.dm_os_performance_counters
                WHERE counter_name = 'Page life expectancy'
                  AND object_name LIKE '%Buffer Manager%'
            """)
            result = cursor.fetchone()
            metrics['page_life_expectancy'] = int(result[0]) if result and result[0] is not None else 0
            
            # Plan Cache Size (MB) - with safe BIGINT casting
            cursor.execute("""
                SELECT 
                    CAST(SUM(CAST(size_in_bytes AS BIGINT)) / 1024.0 / 1024.0 AS DECIMAL(10,2)) AS plan_cache_size_mb
                FROM sys.dm_exec_cached_plans
            """)
            result = cursor.fetchone()
            metrics['plan_cache_size_mb'] = float(result[0]) if result and result[0] is not None else 0.0
            
            # SQL Compilations per Second - with safe casting
            cursor.execute("""
                SELECT 
                    CAST(cntr_value AS BIGINT) AS sql_compilations_per_sec
                FROM sys.dm_os_performance_counters
                WHERE counter_name = 'SQL Compilations/sec'
                  AND object_name LIKE '%SQL Statistics%'
            """)
            result = cursor.fetchone()
            metrics['sql_compilations_per_sec'] = float(result[0]) if result and result[0] is not None else 0.0
            
            # SQL Re-Compilations per Second - with safe casting
            cursor.execute("""
                SELECT 
                    CAST(cntr_value AS BIGINT) AS sql_recompilations_per_sec
                FROM sys.dm_os_performance_counters
                WHERE counter_name = 'SQL Re-Compilations/sec'
                  AND object_name LIKE '%SQL Statistics%'
            """)
            result = cursor.fetchone()
            metrics['sql_recompilations_per_sec'] = float(result[0]) if result and result[0] is not None else 0.0
            
        except Exception as e:
            logger.warning(f"Failed to collect memory metrics: {str(e)}")
            metrics.update({
                'buffer_cache_hit_ratio': 0.0,
                'buffer_cache_size_mb': 0.0,
                'log_bytes_flushed_per_sec': 0.0,
                'log_flushes_per_sec': 0.0,
                'memory_usage_mb': 0.0,
                'total_memory_mb': 0.0,
                'available_physical_memory_mb': 0.0,
                'memory_percentage_used': 0.0,
                'page_life_expectancy': 0,
                'plan_cache_size_mb': 0.0,
                'sql_compilations_per_sec': 0.0,
                'sql_recompilations_per_sec': 0.0
            })
        
        return metrics

    def store_in_sqlserver_metrics(self, server, all_metrics, memory_metrics):
        """Store metrics in SQLServerMetrics table for memory monitoring APIs"""
        try:
            from database_monitoring.models import SQLServerMetrics
            
            # Get connection metrics
            connected_devices = all_metrics.get('connected_devices', 0)
            connected_users = all_metrics.get('connected_users', 0)
            sessions = all_metrics.get('sessions', 0)
            blocked_sessions = all_metrics.get('blocked_sessions', 0)
            
            # Get CPU metrics
            cpu_usage = all_metrics.get('instance_cpu_utilization', 0.0)
            os_cpu_usage = all_metrics.get('os_cpu_utilization', 0.0)
            core_count = all_metrics.get('core_count', 0)
            
            # Get disk metrics
            total_reads = max(all_metrics.get('total_reads', 1), 1)
            total_writes = max(all_metrics.get('total_writes', 1), 1)
            avg_disk_read_ms = all_metrics.get('read_stall_ms', 0.0) / total_reads
            avg_disk_write_ms = all_metrics.get('write_stall_ms', 0.0) / total_writes
            
            # Create SQLServerMetrics record
            SQLServerMetrics.objects.create(
                server=server,
                cpu_usage_percent=cpu_usage or 0.0,
                memory_usage_mb=memory_metrics.get('memory_usage_mb', 0.0) or 0.0,
                total_memory_mb=memory_metrics.get('total_memory_mb', 0.0) or 0.0,
                available_physical_memory_mb=memory_metrics.get('available_physical_memory_mb', 0.0) or 0.0,
                memory_percentage_used=memory_metrics.get('memory_percentage_used', 0.0) or 0.0,
                logical_processors=core_count or 0,
                user_connections=connected_users or 0,
                max_connections=1000,  # Default value
                blocked_processes=blocked_sessions or 0,
                batch_requests_per_sec=0.0,  # Not collected yet
                page_reads_per_sec=all_metrics.get('page_reads_per_sec', 0.0) or 0.0,
                page_writes_per_sec=all_metrics.get('page_writes_per_sec', 0.0) or 0.0,
                lock_waits_per_sec=0.0,  # Not collected yet
                log_flushes_per_sec=memory_metrics.get('log_flushes_per_sec', 0.0) or 0.0,
                log_flush_wait_time=0.0,  # Not collected yet
                buffer_cache_hit_ratio=memory_metrics.get('buffer_cache_hit_ratio', 0.0) or 0.0,
                page_life_expectancy=memory_metrics.get('page_life_expectancy', 0) or 0,
                plan_cache_size_mb=memory_metrics.get('plan_cache_size_mb', 0.0) or 0.0,
                sql_compilations_per_sec=memory_metrics.get('sql_compilations_per_sec', 0.0) or 0.0,
                sql_recompilations_per_sec=memory_metrics.get('sql_recompilations_per_sec', 0.0) or 0.0,
                buffer_cache_size_mb=memory_metrics.get('buffer_cache_size_mb', 0.0) or 0.0,
                log_bytes_flushed_per_sec=memory_metrics.get('log_bytes_flushed_per_sec', 0.0) or 0.0,
                avg_io_wait_sec_per_file=all_metrics.get('avg_io_wait_sec_per_file', 0.0) or 0.0,
                avg_disk_read_ms=avg_disk_read_ms or 0.0,
                avg_disk_write_ms=avg_disk_write_ms or 0.0,
                round_trip_time_ms=all_metrics.get('round_trip_time_ms', 0.0) or 0.0
            )
            
        except Exception as e:
            logger.warning(f"Failed to store in SQLServerMetrics: {str(e)}") 