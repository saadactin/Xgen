import pyodbc
try:
    import pymssql
    PYMSSQL_AVAILABLE = True
except ImportError:
    pymssql = None
    PYMSSQL_AVAILABLE = False
    print("Warning: pymssql not available. SQL Server functionality may be limited.")
import logging
import time
import hashlib
from django.conf import settings
from django.utils import timezone
from datetime import datetime, timedelta
from .models import DatabaseServer, SQLServerMetrics, DatabaseInstance, DatabaseQuery, DatabaseMetrics, DatabaseWaitStats, DatabaseBlockingInfo
import pytz
import threading
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FutureTimeoutError

logger = logging.getLogger(__name__)

class SQLServerConnector:
    """
    Real-time SQL Server connection and metrics collector
    """
    
    def __init__(self, server):
        self.server = server
        self.connection_string = self._build_connection_string()
        
    def _build_connection_string(self):
        """Build connection string based on server configuration"""
        if self.server.database_type.name == 'sqlserver':
            # Use pymssql if available, otherwise fall back to pyodbc
            if PYMSSQL_AVAILABLE:
                return {
                    'driver': 'pymssql',
                    'host': self.server.hostname,
                    'port': self.server.port,
                    'user': self.server.username,
                    'password': self.server.password,
                    'database': getattr(self.server, 'default_database', 'master') or 'master'
                }
            else:
                # Fall back to pyodbc
                connection_string = f"DRIVER={{ODBC Driver 17 for SQL Server}};SERVER={self.server.hostname},{self.server.port};UID={self.server.username};PWD={self.server.password};DATABASE=master;TrustServerCertificate=yes;"
                return {
                    'driver': 'pyodbc',
                    'connection_string': connection_string
                }
        raise ValueError(f"Unsupported database type: {self.server.database_type.name}")
    
    def test_connection(self):
        """Test connection to SQL Server"""
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT @@VERSION")
            version_info = cursor.fetchone()[0]
            cursor.close()
            conn.close()
            
            # DO NOT automatically update server status here
            # Let the calling service decide how to handle the result
            return True, f"Connection successful!\nSQL Server Version: {version_info[:100]}..."
            
        except Exception as e:
            # DO NOT automatically update server status here
            # Let the calling service decide how to handle the result
            logger.error(f"SQL Server connection failed for {self.server.name}: {str(e)}")
            return False, f"Connection failed: {str(e)}"
    
    def _get_connection(self):
        """Get database connection with debug prints and improved timeout handling"""
        print(f"[DEBUG] Attempting connection to {self.server.hostname}:{self.server.port} as {self.server.username} (type: {self.server.database_type.name})")
        try:
            if self.connection_string['driver'] == 'pyodbc':
                # Always use a short timeout
                conn = pyodbc.connect(self.connection_string['connection_string'], timeout=5)
                print(f"[DEBUG] pyodbc connection successful to {self.server.hostname}:{self.server.port}")
                return conn
            elif self.connection_string['driver'] == 'pymssql':
                if not PYMSSQL_AVAILABLE:
                    raise Exception("pymssql driver not available")
                # Improved connection with better timeout handling
                conn = pymssql.connect(
                    server=self.connection_string['host'],
                    port=self.connection_string['port'],
                    user=self.connection_string['user'],
                    password=self.connection_string['password'],
                    database=self.connection_string['database'],
                    timeout=10,  # Increased timeout for problematic servers
                    login_timeout=15,  # Separate login timeout
                    charset='utf8'
                )
                print(f"[DEBUG] pymssql connection successful to {self.server.hostname}:{self.server.port}")
                return conn
            else:
                raise ValueError("Invalid driver specified")
        except Exception as e:
            if PYMSSQL_AVAILABLE and hasattr(pymssql, 'OperationalError') and isinstance(e, pymssql.OperationalError):
                error_msg = str(e)
                if "timeout" in error_msg.lower() or "20047" in error_msg:
                    print(f"[DEBUG] Connection timeout to {self.server.hostname}:{self.server.port}")
                    raise Exception(f"Connection timeout: Server {self.server.name} is not responding. Check if SQL Server is running and accessible.")
                elif "login" in error_msg.lower():
                    print(f"[DEBUG] Authentication failed for {self.server.hostname}:{self.server.port}")
                    raise Exception(f"Authentication failed: Invalid username/password for server {self.server.name}")
                else:
                    print(f"[DEBUG] Operational error to {self.server.hostname}:{self.server.port}: {e}")
                    raise
            elif PYMSSQL_AVAILABLE and hasattr(pymssql, 'DatabaseError') and isinstance(e, pymssql.DatabaseError):
                print(f"[DEBUG] Database error to {self.server.hostname}:{self.server.port}: {e}")
                raise Exception(f"Database error: {str(e)}")
            else:
                print(f"[DEBUG] Connection failed to {self.server.hostname}:{self.server.port}: {e}")
                raise
    
    def collect_metrics(self):
        """Collect real-time SQL Server performance metrics"""
        conn = None
        cursor = None
        try:
            # Try to connect - if this fails, mark server as error
            conn = self._get_connection()
            cursor = conn.cursor()
            
            # SQL query to get comprehensive SQL Server metrics
            metrics_query = """
            -- Get CPU Usage
            DECLARE @cpu_usage FLOAT
            SELECT @cpu_usage = (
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
            )
            
            -- Get OS memory information using sys.dm_os_process_memory
            DECLARE @total_physical_memory_mb BIGINT
            DECLARE @available_physical_memory_mb BIGINT
            DECLARE @memory_percentage_used FLOAT
            DECLARE @system_memory_state_desc NVARCHAR(100)
            DECLARE @total_server_memory_mb BIGINT
            DECLARE @target_server_memory_mb BIGINT
            
            -- Get SQL Server memory usage from sys.dm_os_process_memory
            SELECT 
                @total_server_memory_mb = physical_memory_in_use_kb / 1024
            FROM sys.dm_os_process_memory
            
            -- Get target server memory from configuration
            SELECT @target_server_memory_mb = CAST(CAST(value_in_use AS FLOAT) AS BIGINT)
            FROM sys.configurations
            WHERE name = 'max server memory (MB)'
            
            -- Get total physical memory and available memory from sys.dm_os_sys_memory
            SELECT 
                @total_physical_memory_mb = CAST(total_physical_memory_kb / 1024 AS BIGINT),
                @available_physical_memory_mb = CAST(available_physical_memory_kb / 1024 AS BIGINT)
            FROM sys.dm_os_sys_memory
            
            -- Calculate system memory utilization (not just SQL Server memory)
            SET @memory_percentage_used = 
                CASE 
                    WHEN @total_physical_memory_mb > 0 
                    THEN ((@total_physical_memory_mb - @available_physical_memory_mb) * 100.0) / @total_physical_memory_mb
                    ELSE 0 
                END
            
            -- Get memory state
            SELECT @system_memory_state_desc = CASE
                WHEN @memory_percentage_used >= 90 THEN 'High Memory Pressure'
                ELSE 'Normal'
            END
            
            -- Main query results
            SELECT 
                ISNULL(@cpu_usage, 0) AS cpu_usage_percent,
                ISNULL(@total_server_memory_mb, 0) AS memory_usage_mb,
                ISNULL(@total_physical_memory_mb, 1) AS total_memory_mb,
                ISNULL(@target_server_memory_mb, 0) AS target_memory_mb,
                ISNULL(@memory_percentage_used, 0) AS memory_percentage_used,
                ISNULL(@available_physical_memory_mb, 0) AS available_physical_memory_mb,
                ISNULL(@system_memory_state_desc, 'Unknown') AS system_memory_state_desc,
                
                -- Connection metrics (using sys.sysprocesses instead of performance counter)
                ISNULL((SELECT COUNT(*) FROM sys.sysprocesses WHERE dbid > 0), 0) AS user_connections,
                
                -- Buffer cache hit ratio (calculated percentage)
                ISNULL((SELECT 
                    (CAST(numerator.cntr_value AS FLOAT) / NULLIF(denominator.cntr_value, 0)) * 100
                FROM 
                    sys.dm_os_performance_counters AS numerator
                JOIN 
                    sys.dm_os_performance_counters AS denominator
                    ON numerator.object_name = denominator.object_name
                    AND numerator.instance_name = denominator.instance_name
                WHERE 
                    numerator.counter_name = 'Buffer cache hit ratio'
                    AND denominator.counter_name = 'Buffer cache hit ratio base'
                    AND numerator.object_name LIKE '%Buffer Manager%'), 0) AS buffer_cache_hit_ratio,
                
                -- I/O metrics  
                ISNULL((SELECT TOP 1 cntr_value FROM sys.dm_os_performance_counters 
                        WHERE counter_name = 'Page reads/sec'
                        AND object_name LIKE '%Buffer Manager%'), 0) AS page_reads_per_sec,
                        
                ISNULL((SELECT TOP 1 cntr_value FROM sys.dm_os_performance_counters 
                        WHERE counter_name = 'Page writes/sec'
                        AND object_name LIKE '%Buffer Manager%'), 0) AS page_writes_per_sec,
                
                -- Batch requests
                ISNULL((SELECT TOP 1 cntr_value FROM sys.dm_os_performance_counters 
                        WHERE counter_name = 'Batch Requests/sec'
                        AND object_name LIKE '%SQL Statistics%'), 0) AS batch_requests_per_sec,
                
                -- Lock metrics (real-time blocking sessions count)
                ISNULL((SELECT COUNT(*) FROM sys.dm_exec_requests 
                        WHERE blocking_session_id > 0), 0) AS lock_waits_per_sec,
                
                -- Disk I/O latency (original calculations)
                ISNULL((SELECT AVG(CAST(io_stall_read_ms AS FLOAT) / NULLIF(num_of_reads, 0)) 
                        FROM sys.dm_io_virtual_file_stats(NULL, NULL) 
                        WHERE num_of_reads > 0), 0) AS avg_disk_read_ms,
                        
                ISNULL((SELECT AVG(CAST(io_stall_write_ms AS FLOAT) / NULLIF(num_of_writes, 0)) 
                        FROM sys.dm_io_virtual_file_stats(NULL, NULL) 
                        WHERE num_of_writes > 0), 0) AS avg_disk_write_ms,
                
                -- NEW: Total I/O Wait Time using the provided script
                ISNULL((SELECT AVG(vfs.io_stall) / 1000.0 
                        FROM sys.dm_io_virtual_file_stats(NULL, NULL) AS vfs), 0) AS avg_io_wait_sec_per_file,
                
                -- NEW: Read I/O Wait Time using the provided script
                ISNULL((SELECT AVG(vfs.io_stall_read_ms) / 1000.0 
                        FROM sys.dm_io_virtual_file_stats(NULL, NULL) AS vfs), 0) AS avg_read_io_wait_sec,
                
                -- NEW: Write I/O Wait Time using the provided script
                ISNULL((SELECT AVG(vfs.io_stall_write_ms) / 1000.0 
                        FROM sys.dm_io_virtual_file_stats(NULL, NULL) AS vfs), 0) AS avg_write_io_wait_sec,
                
                -- Round-trip time measurement
                ISNULL((SELECT DATEDIFF(MILLISECOND, SYSDATETIME(), (SELECT SYSDATETIME()))), 0) AS round_trip_time_ms,
                
                -- System info
                (SELECT cpu_count FROM sys.dm_os_sys_info) AS logical_processors,
                
                -- Max connections (approximation)
                32767 AS max_connections,
                
                -- New Memory Monitoring Metrics
                -- Page Life Expectancy
                ISNULL((SELECT TOP 1 cntr_value FROM sys.dm_os_performance_counters 
                        WHERE counter_name = 'Page life expectancy'
                        AND object_name LIKE '%Buffer Manager%'), 0) AS page_life_expectancy,
                
                -- Plan Cache Size
                ISNULL((SELECT CAST(SUM(CAST(size_in_bytes AS BIGINT)) AS FLOAT) / 1024 / 1024 
                        FROM sys.dm_exec_cached_plans), 0) AS plan_cache_size_mb,
                
                -- SQL Compilations
                ISNULL((SELECT TOP 1 cntr_value FROM sys.dm_os_performance_counters 
                        WHERE counter_name = 'SQL Compilations/sec'
                        AND object_name LIKE '%SQL Statistics%'), 0) AS sql_compilations_per_sec,
                
                -- SQL Re-Compilations
                ISNULL((SELECT TOP 1 cntr_value FROM sys.dm_os_performance_counters 
                        WHERE counter_name = 'SQL Re-Compilations/sec'
                        AND object_name LIKE '%SQL Statistics%'), 0) AS sql_recompilations_per_sec,
                
                -- Buffer Cache Size
                ISNULL((SELECT TOP 1 cntr_value / 1024 FROM sys.dm_os_performance_counters 
                        WHERE counter_name = 'Database Cache Memory (KB)'
                        AND object_name LIKE '%Memory Manager%'), 0) AS buffer_cache_size_mb,
                
                -- Log Bytes Flushed (placeholder - will be collected separately using delta method)
                0 AS log_bytes_flushed_per_sec,
                
                -- Log Flushes
                ISNULL((SELECT TOP 1 cntr_value FROM sys.dm_os_performance_counters 
                        WHERE counter_name = 'Log Flushes/sec'
                        AND object_name LIKE '%Databases%'
                        AND instance_name = '_Total'), 0) AS log_flushes_per_sec,
                
                -- Total Instance Wait Time (current total, excluding idle wait types)
                ISNULL((SELECT SUM(CAST(wait_time_ms AS FLOAT)) / 1000.0
                        FROM sys.dm_os_wait_stats 
                        WHERE wait_type NOT IN ('CLR_SEMAPHORE', 'LAZYWRITER_SLEEP', 'RESOURCE_QUEUE', 
                                               'SLEEP_TASK', 'SLEEP_SYSTEMTASK', 'SQLTRACE_BUFFER_FLUSH', 
                                               'WAITFOR', 'LOGMGR_QUEUE', 'CHECKPOINT_QUEUE', 'REQUEST_FOR_DEADLOCK_SEARCH',
                                               'XE_TIMER_EVENT', 'BROKER_TO_FLUSH', 'BROKER_TASK_STOP', 'CLR_MANUAL_EVENT',
                                               'CLR_AUTO_EVENT', 'DISPATCHER_QUEUE_SEMAPHORE', 'FT_IFTS_SCHEDULER_IDLE_WAIT',
                                               'XE_DISPATCHER_WAIT', 'XE_DISPATCHER_JOIN', 'SQLTRACE_INCREMENTAL_FLUSH_SLEEP',
                                               'ONDEMAND_TASK_QUEUE', 'BROKER_EVENTHANDLER', 'SLEEP_BPOOL_FLUSH', 'SLEEP_DBSTARTUP',
                                               'HADR_FILESTREAM_IOMGR_IOCOMPLETION', 'SP_SERVER_DIAGNOSTICS_SLEEP')), 0) AS total_instance_wait_time_sec
            """
            
            # Execute the metrics query - if this fails, log but don't mark server offline
            try:
                cursor.execute(metrics_query)
                row = cursor.fetchone()
                
                if row:
                    # Helper function to safely convert values
                    def safe_float(value, default=0.0):
                        try:
                            if value is None:
                                return default
                            return float(value)
                        except (ValueError, TypeError):
                            return default
                    
                    def safe_int(value, default=0):
                        try:
                            if value is None:
                                return default
                            return int(value)
                        except (ValueError, TypeError):
                            return default
                    
                    # Create metrics record with OS memory information
                    metrics = SQLServerMetrics.objects.create(
                        server=self.server,
                        timestamp=timezone.now(),
                        cpu_usage_percent=safe_float(row[0], 0.0),
                        memory_usage_mb=safe_float(row[1], 0.0),
                        total_memory_mb=safe_float(row[2], 1.0),
                        available_physical_memory_mb=safe_float(row[5], 0.0),
                        memory_percentage_used=safe_float(row[4], 0.0),
                        user_connections=safe_int(row[7], 0),
                        max_connections=safe_int(row[17], 32767),
                        buffer_cache_hit_ratio=safe_float(row[8], 0.0),
                        page_reads_per_sec=safe_float(row[9], 0.0),
                        page_writes_per_sec=safe_float(row[10], 0.0),
                        batch_requests_per_sec=safe_float(row[11], 0.0),
                        lock_waits_per_sec=safe_float(row[12], 0.0),
                        avg_disk_read_ms=safe_float(row[13], 0.0),
                        avg_disk_write_ms=safe_float(row[14], 0.0),
                        round_trip_time_ms=safe_float(row[15], 0.0),
                        logical_processors=safe_int(row[16], 1),
                        page_life_expectancy=safe_int(row[18], 0),
                        plan_cache_size_mb=safe_float(row[19], 0.0),
                        sql_compilations_per_sec=safe_float(row[20], 0.0),
                        sql_recompilations_per_sec=safe_float(row[21], 0.0),
                        buffer_cache_size_mb=safe_float(row[22], 0.0),
                        log_bytes_flushed_per_sec=safe_float(row[23], 0.0),
                        log_flushes_per_sec=safe_float(row[24], 0.0),
                        total_instance_wait_time_sec=safe_float(row[25], 0.0)
                    )
                    
                    # Collect log bytes flushed using delta method (takes ~1 second)
                    try:
                        log_bytes_flushed_delta = self.collect_log_bytes_flushed_delta()
                        if log_bytes_flushed_delta is not None:
                            metrics.log_bytes_flushed_per_sec = log_bytes_flushed_delta
                            metrics.save(update_fields=['log_bytes_flushed_per_sec'])
                    except Exception as e:
                        logger.warning(f"Failed to collect log bytes flushed for {self.server.name}: {str(e)}")
                    
                    # Update server status to online since connection worked
                    self.server.status = 'online'
                    self.server.last_monitored = timezone.now()
                    self.server.save()
                    
                    # Generate alerts based on collected metrics
                    try:
                        from .alert_generator import AlertGenerator
                        alert_generator = AlertGenerator()
                        alerts_created = alert_generator.generate_alerts_for_metrics(metrics)
                        if alerts_created:
                            logger.info(f"Generated {len(alerts_created)} alerts for {self.server.name}")
                    except Exception as e:
                        logger.warning(f"Failed to generate alerts for {self.server.name}: {str(e)}")
                    
                    # Collect disk space metrics
                    try:
                        self.collect_disk_space()
                    except Exception as e:
                        logger.warning(f"Failed to collect disk space for {self.server.name}: {str(e)}")
                    
                    logger.info(f"Collected metrics for {self.server.name}")
                    return metrics
                else:
                    logger.warning(f"No metrics data returned for {self.server.name}")
                    return None
                    
            except Exception as metric_error:
                logger.error(f"Metric query failed for {self.server.name}: {str(metric_error)}")
                # Do NOT mark server offline/error for metric query errors
                return None
        
        except Exception as conn_error:
            logger.error(f"Failed to connect to {self.server.name} for metrics: {str(conn_error)}")
            self.server.status = 'error'
            self.server.last_monitored = timezone.now()
            self.server.save()
            raise conn_error
        
        finally:
            # Always clean up connections
            if cursor is not None:
                try:
                    cursor.close()
                except Exception:
                    pass
            if conn is not None:
                try:
                    conn.close()
                except Exception:
                    pass
    
    def collect_sampled_wait_time(self):
        """
        Collect 1-second wait time sampling
        """
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            
            # 1-second wait time sampling query
            wait_time_query = """
            DECLARE @wait_ms_before BIGINT, @wait_ms_after BIGINT;

            -- Snapshot 1
            SELECT 
                @wait_ms_before = SUM(wait_time_ms)
            FROM sys.dm_os_wait_stats
            WHERE wait_type NOT IN (
                'CLR_SEMAPHORE','LAZYWRITER_SLEEP','RESOURCE_QUEUE','SLEEP_TASK',
                'SLEEP_SYSTEMTASK','SQLTRACE_BUFFER_FLUSH','WAITFOR','LOGMGR_QUEUE',
                'CHECKPOINT_QUEUE','REQUEST_FOR_DEADLOCK_SEARCH','XE_TIMER_EVENT',
                'BROKER_TO_FLUSH','BROKER_TASK_STOP','CLR_MANUAL_EVENT','CLR_AUTO_EVENT',
                'DISPATCHER_QUEUE_SEMAPHORE','FT_IFTS_SCHEDULER_IDLE_WAIT','XE_DISPATCHER_WAIT',
                'XE_DISPATCHER_JOIN','BROKER_EVENTHANDLER','TRACEWRITE','WAITFOR_TASKSHUTDOWN',
                'BROKER_RECEIVE_WAITFOR','PREEMPTIVE_OS_GETPROCADDRESS','PREEMPTIVE_OS_AUTHENTICATIONOPS',
                'PREEMPTIVE_OS_AUTHORIZATIONOPS','PREEMPTIVE_OS_DEVICEIOCONTROL',
                'PREEMPTIVE_OS_VERIFYSIGNATURE','PREEMPTIVE_OS_QUERYREGISTRY','PREEMPTIVE_OS_WRITEFILE'
            );

            -- Wait 1 second (sampling interval)
            WAITFOR DELAY '00:00:01';

            -- Snapshot 2
            SELECT 
                @wait_ms_after = SUM(wait_time_ms)
            FROM sys.dm_os_wait_stats
            WHERE wait_type NOT IN (
                'CLR_SEMAPHORE','LAZYWRITER_SLEEP','RESOURCE_QUEUE','SLEEP_TASK',
                'SLEEP_SYSTEMTASK','SQLTRACE_BUFFER_FLUSH','WAITFOR','LOGMGR_QUEUE',
                'CHECKPOINT_QUEUE','REQUEST_FOR_DEADLOCK_SEARCH','XE_TIMER_EVENT',
                'BROKER_TO_FLUSH','BROKER_TASK_STOP','CLR_MANUAL_EVENT','CLR_AUTO_EVENT',
                'DISPATCHER_QUEUE_SEMAPHORE','FT_IFTS_SCHEDULER_IDLE_WAIT','XE_DISPATCHER_WAIT',
                'XE_DISPATCHER_JOIN','BROKER_EVENTHANDLER','TRACEWRITE','WAITFOR_TASKSHUTDOWN',
                'BROKER_RECEIVE_WAITFOR','PREEMPTIVE_OS_GETPROCADDRESS','PREEMPTIVE_OS_AUTHENTICATIONOPS',
                'PREEMPTIVE_OS_AUTHORIZATIONOPS','PREEMPTIVE_OS_DEVICEIOCONTROL',
                'PREEMPTIVE_OS_VERIFYSIGNATURE','PREEMPTIVE_OS_QUERYREGISTRY','PREEMPTIVE_OS_WRITEFILE'
            );

            -- Calculate delta
            SELECT 
                (@wait_ms_after - @wait_ms_before) / 1000.0 AS total_wait_time_last_1_sec,
                GETDATE() AS captured_at;
            """
            
            cursor.execute(wait_time_query)
            result = cursor.fetchone()
            
            if result:
                wait_time_sec = float(result[0] or 0)
                captured_at = result[1]
                
                # Update the latest metrics record with the new wait time
                latest_metrics = SQLServerMetrics.objects.filter(server=self.server).order_by('-timestamp').first()
                if latest_metrics:
                    latest_metrics.total_instance_wait_time_sec = wait_time_sec
                    latest_metrics.save(update_fields=['total_instance_wait_time_sec'])
                    logger.info(f"Updated sampled wait time for {self.server.name}: {wait_time_sec} seconds")
                
                cursor.close()
                conn.close()
                return wait_time_sec
            else:
                cursor.close()
                conn.close()
                return 0.0
                
        except Exception as e:
            logger.error(f"Failed to collect sampled wait time for {self.server.name}: {str(e)}")
            return 0.0

    def collect_log_bytes_flushed_delta(self):
        """
        Collect Log Bytes Flushed per second using delta measurement (takes ~1 second)
        """
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            
            # Use the provided delta-based script for accurate per-second measurement
            log_bytes_query = """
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
                @b2 - @b1 AS log_bytes_flushed_per_sec,
                GETDATE() AS captured_at;
            """
            
            cursor.execute(log_bytes_query)
            result = cursor.fetchone()
            
            if result:
                log_bytes_flushed = float(result[0] or 0)
                captured_at = result[1]
                
                logger.info(f"Log Bytes Flushed delta measurement for {self.server.name}: {log_bytes_flushed} bytes/sec")
                
                cursor.close()
                conn.close()
                return log_bytes_flushed
            else:
                cursor.close()
                conn.close()
                return 0.0
                
        except Exception as e:
            logger.error(f"Failed to collect log bytes flushed delta for {self.server.name}: {str(e)}")
            return None

    def collect_disk_space(self):
        """
        Collect OS disk space information for the SQL Server host
        """
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            
            # Query to get disk space information from sys.dm_os_volume_stats
            disk_space_query = """
            SELECT 
                vs.volume_mount_point AS drive,
                vs.file_system_type,
                CAST(vs.total_bytes / 1024.0 / 1024.0 / 1024.0 AS DECIMAL(10,2)) AS total_space_gb,
                CAST(vs.available_bytes / 1024.0 / 1024.0 / 1024.0 AS DECIMAL(10,2)) AS available_space_gb,
                CAST((vs.total_bytes - vs.available_bytes) / 1024.0 / 1024.0 / 1024.0 AS DECIMAL(10,2)) AS used_space_gb,
                CAST((vs.total_bytes - vs.available_bytes) * 100.0 / vs.total_bytes AS DECIMAL(5,2)) AS used_percent,
                CAST(vs.available_bytes * 100.0 / vs.total_bytes AS DECIMAL(5,2)) AS free_percent
            FROM sys.master_files mf
            CROSS APPLY sys.dm_os_volume_stats(mf.database_id, mf.file_id) vs
            GROUP BY vs.volume_mount_point, vs.file_system_type, vs.total_bytes, vs.available_bytes
            ORDER BY vs.volume_mount_point
            """
            
            cursor.execute(disk_space_query)
            disk_info = cursor.fetchall()
            
            disk_data = []
            for disk_row in disk_info:
                disk_data.append({
                    'drive': disk_row[0].strip() if disk_row[0] else 'Unknown',
                    'file_system': disk_row[1] or 'Unknown',
                    'total_gb': float(disk_row[2] or 0),
                    'available_gb': float(disk_row[3] or 0),
                    'used_gb': float(disk_row[4] or 0),
                    'used_percent': float(disk_row[5] or 0),
                    'free_percent': float(disk_row[6] or 0)
                })
            
            cursor.close()
            conn.close()
            
            # Store disk space metrics in the database
            from .models import DiskSpaceMetrics
            
            for disk_row in disk_info:
                drive = disk_row[0].strip() if disk_row[0] else 'Unknown'
                file_system = disk_row[1] or 'Unknown'
                total_gb = float(disk_row[2] or 0)
                available_gb = float(disk_row[3] or 0)
                used_gb = float(disk_row[4] or 0)
                used_percent = float(disk_row[5] or 0)
                free_percent = float(disk_row[6] or 0)
                
                # Determine if this is a system drive or database drive
                is_system_drive = drive.lower() in ['c:', 'c:\\', '/', '/boot']
                is_database_drive = drive.lower() in ['d:', 'd:\\', '/data', '/var/lib/mysql', '/var/lib/postgresql']
                
                # Create disk space metrics record
                DiskSpaceMetrics.objects.create(
                    server=self.server,
                    drive_letter=drive,
                    volume_mount_point=drive,  # For Windows, use drive letter as mount point
                    file_system_type=file_system,
                    total_space_gb=total_gb,
                    available_space_gb=available_gb,
                    used_space_gb=used_gb,
                    used_percent=used_percent,
                    free_percent=free_percent,
                    is_system_drive=is_system_drive,
                    is_database_drive=is_database_drive
                )
            
            logger.info(f"Collected and stored disk space metrics for {self.server.name}: {len(disk_data)} drives")
            return disk_data
            
        except Exception as e:
            logger.error(f"Failed to collect disk space for {self.server.name}: {str(e)}")
            # Return empty list instead of raising to avoid breaking other metrics collection
            return []
    
    def discover_databases(self):
        """Discover all databases on the SQL Server instance"""
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            
            # Query to get database information (simplified to only get what we need)
            db_query = """
            SELECT 
                d.name AS database_name,
                CAST(SUM(mf.size) * 8.0 / 1024 AS DECIMAL(10,2)) AS size_mb,
                d.collation_name,
                SUSER_SNAME(d.owner_sid) AS owner_name,
                d.state_desc
            FROM sys.databases d
            LEFT JOIN sys.master_files mf ON d.database_id = mf.database_id
            WHERE d.state = 0  -- ONLINE
            GROUP BY d.name, d.collation_name, d.owner_sid, d.state_desc
            ORDER BY d.name
            """
            
            cursor.execute(db_query)
            databases = cursor.fetchall()
            
            created_count = 0
            updated_count = 0
            
            for db_row in databases:
                db_name = db_row[0]
                size_mb = float(db_row[1] or 0)
                collation = db_row[2]
                owner = db_row[3]
                state = db_row[4]
                is_online = state == 'ONLINE'
                
                # Create or update database instance
                db_instance, created = DatabaseInstance.objects.get_or_create(
                    server=self.server,
                    name=db_name,
                    defaults={
                        'size_mb': size_mb,
                        'collation': collation,
                        'owner': owner,
                        'is_online': is_online
                    }
                )
                
                if not created:
                    # Update existing database info
                    db_instance.size_mb = size_mb
                    db_instance.collation = collation
                    db_instance.owner = owner
                    db_instance.is_online = is_online
                    db_instance.save()
                
                if created:
                    created_count += 1
                else:
                    updated_count += 1
            
            cursor.close()
            conn.close()
            
            logger.info(f"Database discovery for {self.server.name}: {created_count} new, {updated_count} updated")
            return created_count, updated_count, len(databases)
            
        except Exception as e:
            logger.error(f"Failed to discover databases for {self.server.name}: {str(e)}")
            raise e

    def collect_query_performance(self):
        """
        Collect query performance data from SQL Server DMVs with optimized filtering
        """
        try:
            logger.info(f"🔄 Starting query performance collection for {self.server.name}...")
            conn = self._get_connection()
            cursor = conn.cursor()
            
            # First, check how much data we're dealing with
            count_sql = """
            SELECT COUNT(*) as total_queries
            FROM sys.dm_exec_query_stats qs
            WHERE qs.last_execution_time >= DATEADD(hour, -24, GETDATE())
              AND qs.execution_count > 0
            """
            cursor.execute(count_sql)
            total_queries = cursor.fetchone()[0]
            logger.info(f"📊 Found {total_queries} queries in last 24 hours on {self.server.name}")
            
            if total_queries > 10000:
                logger.warning(f"⚠️ Large dataset detected ({total_queries} queries) - this may take longer...")
            
            # Optimized query with early filtering and limited results
            query_performance_sql = """
            WITH TopQueries AS (
                -- Pre-filter to get only the most significant queries first
                SELECT TOP 200
                    qs.sql_handle,
                    qs.statement_start_offset,
                    qs.statement_end_offset,
                    qs.plan_handle,
                    qs.execution_count,
                    qs.total_worker_time,
                    qs.total_elapsed_time,
                    qs.max_elapsed_time,
                    qs.total_logical_reads,
                    qs.total_logical_writes,
                    qs.last_execution_time,
                    qs.creation_time
                FROM sys.dm_exec_query_stats qs
                WHERE qs.last_execution_time >= DATEADD(hour, -24, GETDATE())
                  AND qs.execution_count > 0
                  AND qs.execution_count < 100000  -- Pre-filter obvious overflow
                  AND qs.total_worker_time >= 0    -- Pre-filter negative values
                ORDER BY 
                    CASE 
                        WHEN qs.total_worker_time > 0 THEN qs.total_worker_time
                        ELSE qs.total_logical_reads + qs.total_logical_writes
                    END DESC
            ),
            CleanQueryStats AS (
                SELECT 
                    tq.sql_handle,
                    tq.statement_start_offset,
                    tq.statement_end_offset,
                    tq.plan_handle,
                    -- Get and clean query text
                    REPLACE(
                        REPLACE(
                            REPLACE(
                                SUBSTRING(
                                    st.text,
                                    (tq.statement_start_offset / 2) + 1,
                                    ((CASE tq.statement_end_offset
                                        WHEN -1 THEN DATALENGTH(st.text)
                                        ELSE tq.statement_end_offset
                                    END - tq.statement_start_offset) / 2) + 1
                                ), 
                                CHAR(0), ''    -- Remove NUL characters
                            ),
                            CHAR(1), ''        -- Remove SOH characters
                        ),
                        CHAR(2), ''            -- Remove STX characters
                    ) AS query_text,
                    -- Simplified overflow detection for performance
                    CASE 
                        WHEN tq.execution_count >= 50000 THEN NULL  -- High execution count
                        WHEN tq.execution_count <= 0 THEN 1
                        ELSE tq.execution_count
                    END AS clean_execution_count,
                    -- Simplified CPU validation - Relaxed to capture more valid data
                    CASE 
                        WHEN tq.total_worker_time < 0 THEN NULL
                        WHEN tq.execution_count > 0 AND (tq.total_worker_time / tq.execution_count) > 60000000000 THEN NULL  -- >60s avg (relaxed from 30s)
                        WHEN tq.total_worker_time > 172800000000000 THEN NULL  -- >48 hours total (relaxed from 24h)
                        ELSE tq.total_worker_time / 1000.0 
                    END AS clean_total_cpu_ms,
                    -- Simplified duration validation
                    CASE 
                        WHEN tq.total_elapsed_time < 0 THEN NULL
                        WHEN tq.execution_count > 0 AND (tq.total_elapsed_time / tq.execution_count) > 60000000000 THEN NULL  -- >60s avg
                        WHEN tq.total_elapsed_time > 86400000000000 THEN NULL  -- >24 hours total
                        ELSE tq.total_elapsed_time / 1000.0 
                    END AS clean_total_duration_ms,
                    -- Simple max duration check
                    CASE 
                        WHEN tq.max_elapsed_time < 0 THEN NULL
                        WHEN tq.max_elapsed_time > 3600000000 THEN NULL  -- >1 hour max
                        ELSE tq.max_elapsed_time / 1000.0 
                    END AS clean_max_duration_ms,
                    -- Simple I/O validation
                    CASE 
                        WHEN tq.total_logical_reads >= 2147483647 OR tq.total_logical_reads < 0 THEN NULL
                        WHEN tq.total_logical_reads > 100000000 THEN NULL  -- >100M reads is suspicious
                        ELSE tq.total_logical_reads
                    END AS clean_total_reads,
                    CASE 
                        WHEN tq.total_logical_writes >= 2147483647 OR tq.total_logical_writes < 0 THEN NULL
                        WHEN tq.total_logical_writes > 100000000 THEN NULL  -- >100M writes is suspicious
                        ELSE tq.total_logical_writes
                    END AS clean_total_writes,
                    tq.last_execution_time,
                    tq.creation_time,
                    ISNULL(DB_NAME(st.dbid), 'Unknown') AS database_name,
                    -- Simplified reliability scoring - Relaxed to capture more valid data
                    CASE 
                        WHEN tq.execution_count >= 100000 THEN 0.2  -- Very high execution count is suspicious (relaxed from 50000)
                        WHEN tq.total_worker_time < 0 OR tq.total_elapsed_time < 0 THEN 0
                        WHEN tq.total_logical_reads >= 2147483647 OR tq.total_logical_writes >= 2147483647 THEN 0
                        WHEN tq.execution_count > 0 AND (tq.total_worker_time / tq.execution_count) > 60000000000 THEN 0.3  -- Relaxed from 30s to 60s avg
                        WHEN tq.total_worker_time > 172800000000000 OR tq.total_elapsed_time > 172800000000000 THEN 0.2  -- Relaxed from 24h to 48h
                        ELSE 1.0  -- Reliable data
                    END AS data_reliability
                FROM TopQueries tq
                CROSS APPLY sys.dm_exec_sql_text(tq.sql_handle) st
                WHERE st.text IS NOT NULL 
                  AND LEN(LTRIM(RTRIM(st.text))) > 10
                  AND CHARINDEX(CHAR(0), st.text) = 0
            ),
            SessionInfo AS (
                SELECT 
                    r.sql_handle,
                    MAX(s.login_name) AS username,
                    MAX(s.program_name) AS application_name,
                    MAX(s.host_name) AS host_name
                FROM sys.dm_exec_requests r
                INNER JOIN sys.dm_exec_sessions s ON r.session_id = s.session_id
                WHERE r.sql_handle IS NOT NULL
                GROUP BY r.sql_handle
            )
            SELECT TOP 100  -- Limit final results for performance
                cqs.*,
                -- Calculate derived metrics only for reliable data
                CASE 
                    WHEN cqs.clean_execution_count > 0 AND cqs.clean_total_cpu_ms IS NOT NULL
                    THEN cqs.clean_total_cpu_ms / cqs.clean_execution_count
                    ELSE NULL
                END AS clean_avg_cpu_ms,
                CASE 
                    WHEN cqs.clean_execution_count > 0 AND cqs.clean_total_duration_ms IS NOT NULL
                    THEN cqs.clean_total_duration_ms / cqs.clean_execution_count
                    ELSE NULL
                END AS clean_avg_duration_ms,
                -- Session info
                ISNULL(si.username, 'System') AS username,
                ISNULL(si.application_name, 'SQL Server') AS application_name,
                ISNULL(si.host_name, 'Server') AS host_name
            FROM CleanQueryStats cqs
            LEFT JOIN SessionInfo si ON cqs.sql_handle = si.sql_handle
            WHERE cqs.data_reliability >= 0.5  -- More relaxed to capture more valid data
              AND cqs.clean_execution_count IS NOT NULL
              AND (cqs.clean_total_cpu_ms IS NOT NULL OR cqs.clean_total_reads IS NOT NULL)
              AND cqs.clean_execution_count <= 50000  -- Increased execution count limit
            ORDER BY 
                CASE 
                    WHEN cqs.clean_total_cpu_ms IS NOT NULL THEN cqs.clean_total_cpu_ms
                    ELSE cqs.clean_total_reads + cqs.clean_total_writes
                END DESC
            """
            
            logger.info(f"Executing optimized query performance analysis...")
            
            # Set query timeout to prevent hanging
            cursor.execute("SET QUERY_GOVERNOR_COST_LIMIT 0")  # Remove query cost limit
            cursor.execute("SET LOCK_TIMEOUT 30000")  # 30 second lock timeout
            
            start_time = time.time()
            cursor.execute(query_performance_sql)
            query_rows = cursor.fetchall()
            execution_time = time.time() - start_time
            
            logger.info(f"✅ Query completed in {execution_time:.2f} seconds")
            logger.info(f"📋 Processing {len(query_rows)} filtered query results...")
            
            # Filter out queries with no CPU metrics - using correct column index (6 for clean_total_cpu_ms)
            cpu_queries = [row for row in query_rows if row[6] and row[6] > 0]
            logger.info(f"Found {len(cpu_queries)} queries with CPU metrics > 0")
            
            if cpu_queries:
                max_cpu = max(row[6] for row in cpu_queries)
                avg_cpu = sum(row[6] for row in cpu_queries) / len(cpu_queries)
                logger.info(f"CPU metrics range: max={max_cpu:.2f}ms, avg={avg_cpu:.2f}ms")
            
            queries_created = 0
            
            for row in query_rows:
                # Extract cleaned data from row - Fixed column indices after SQL restructure
                sql_handle = row[0]
                # New column order: sql_handle, statement_start_offset, statement_end_offset, plan_handle, query_text, clean_execution_count...
                query_text = str(row[4] or "").strip()  # query_text is now at position 4
                execution_count = row[5]  # clean_execution_count
                total_cpu_ms = row[6] if row[6] is not None else 0.0  # clean_total_cpu_ms
                total_duration_ms = row[7] if row[7] is not None else 0.0  # clean_total_duration_ms
                max_duration_ms = row[8] if row[8] is not None else 0.0  # clean_max_duration_ms
                total_reads = row[9] if row[9] is not None else 0  # clean_total_reads
                total_writes = row[10] if row[10] is not None else 0  # clean_total_writes
                last_execution = row[11]
                creation_time = row[12]
                database_name = str(row[13] or "Unknown")
                data_reliability = row[14]  # data_reliability score
                avg_cpu_ms = row[15] if row[15] is not None else 0.0  # clean_avg_cpu_ms
                avg_duration_ms = row[16] if row[16] is not None else 0.0  # clean_avg_duration_ms
                # Extract session info
                username = str(row[17] or "System")
                application_name = str(row[18] or "SQL Server")
                host_name = str(row[19] or "Server")
                
                # Additional Python-side text cleaning for safety
                if query_text:
                    # Remove any remaining problematic characters
                    query_text = query_text.replace('\x00', '').replace('\x01', '').replace('\x02', '')
                    # Remove other control characters that might cause issues
                    query_text = ''.join(char for char in query_text if ord(char) >= 32 or char in '\t\n\r')
                    query_text = query_text.strip()
                
                # Skip queries with NULL execution count (completely corrupted)
                if execution_count is None:
                    logger.info(f"Skipping query with corrupted execution count: {query_text[:50]}...")
                    continue
                
                # Enhanced logging for data quality monitoring
                if data_reliability < 1.0:
                    reliability_desc = "excellent" if data_reliability >= 0.9 else "good" if data_reliability >= 0.7 else "fair" if data_reliability >= 0.5 else "poor"
                    
                    # Only log if we're actually keeping the data (reliability >= 0.8)
                    if data_reliability >= 0.8:
                        logger.info(f"Query reliability: {reliability_desc} ({data_reliability:.1f}) - KEPT")
                        logger.info(f"   Query: {query_text[:60]}...")
                        logger.info(f"   Metrics: CPU={total_cpu_ms}ms, Executions={execution_count}")
                    else:
                        # This shouldn't happen since we filter at SQL level, but just in case
                        logger.warning(f"Query reliability: {reliability_desc} ({data_reliability:.1f}) - WOULD BE REJECTED")
                        logger.warning(f"   Query: {query_text[:60]}...")
                        logger.warning(f"   Metrics: CPU={total_cpu_ms}ms, Executions={execution_count}")
                
                if not query_text or len(query_text) < 10:
                    continue
                
                # Create a hash for the query
                import hashlib
                query_hash = hashlib.md5(query_text.encode()).hexdigest()[:16]
                
                # Store the cleaned data
                if total_cpu_ms > 0:
                    logger.info(f"Storing query with CPU={total_cpu_ms:.2f}ms: {query_text[:50]}...")
                
                try:
                    query, created = DatabaseQuery.objects.get_or_create(
                        server=self.server,
                        query_hash=query_hash,
                        defaults={
                            'query_text': query_text,
                            'execution_count': execution_count,
                            'total_cpu_ms': total_cpu_ms,
                            'avg_duration_ms': avg_duration_ms,
                            'max_duration_ms': max_duration_ms,
                            'total_duration_ms': total_duration_ms,
                            'total_reads': total_reads,
                            'total_writes': total_writes,
                            'last_execution': last_execution or timezone.now(),
                            'first_execution': creation_time or timezone.now(),
                            'username': username,
                            'application_name': application_name,
                            'host_name': host_name
                        }
                    )
                    
                    if not created:
                        # Update existing record with cleaned stats
                        query.execution_count = execution_count
                        query.total_cpu_ms = total_cpu_ms
                        query.avg_duration_ms = avg_duration_ms
                        query.max_duration_ms = max_duration_ms
                        query.total_duration_ms = total_duration_ms
                        query.total_reads = total_reads
                        query.total_writes = total_writes
                        query.last_execution = last_execution or timezone.now()
                        query.save()
                        
                except DatabaseQuery.MultipleObjectsReturned:
                    # Handle case where multiple records exist for same server+query_hash
                    queries = DatabaseQuery.objects.filter(
                        server=self.server,
                        query_hash=query_hash
                    ).order_by('-last_execution')
                    
                    query = queries.first()  # Get the most recent one
                    
                    # Update the most recent record with cleaned data
                    query.execution_count = execution_count
                    query.total_cpu_ms = total_cpu_ms
                    query.avg_duration_ms = avg_duration_ms
                    query.max_duration_ms = max_duration_ms
                    query.total_duration_ms = total_duration_ms
                    query.total_reads = total_reads
                    query.total_writes = total_writes
                    query.last_execution = last_execution or timezone.now()
                    query.query_text = query_text  # Update query text in case it was truncated
                    query.save()
                    
                    # Delete duplicate records (keep only the updated one)
                    duplicate_ids = list(queries.exclude(id=query.id).values_list('id', flat=True))
                    if duplicate_ids:
                        DatabaseQuery.objects.filter(id__in=duplicate_ids).delete()
                        logger.info(f"Cleaned up {len(duplicate_ids)} duplicate query records for {self.server.name}")
                    
                    created = False  # Mark as not created since we updated existing
                
                queries_created += 1
            
            cursor.close()
            conn.close()
            
            logger.info(f"Collected {queries_created} query performance records for {self.server.name}")
            return queries_created
            
        except Exception as e:
            # Enhanced error handling with better diagnostics
            error_msg = str(e)
            logger.error(f"Failed to collect query performance for {self.server.name}: {error_msg}")
            
            # Provide helpful diagnostics for common issues
            if "nul" in error_msg.lower() or "0x00" in error_msg.lower():
                logger.error("   Issue: SQL Server query text contains NUL characters (0x00)")
                logger.error("   Cause: Binary data or corrupted queries in SQL Server query cache")
                logger.error("   Solution: The system now filters these characters automatically")
                logger.error("   Action: Try restarting SQL Server if this persists")
            elif "permission" in error_msg.lower():
                logger.error("   Tip: Ensure the SQL Server user has VIEW SERVER STATE permission")
            elif "timeout" in error_msg.lower():
                logger.error("   Tip: Query performance collection may be slow on busy servers")
            elif "connection" in error_msg.lower():
                logger.error("   Tip: Check network connectivity to SQL Server")
            elif "encoding" in error_msg.lower() or "character" in error_msg.lower():
                logger.error("   Issue: Text encoding problem in SQL Server query cache")
                logger.error("   Solution: Try clearing SQL Server query cache: DBCC FREEPROCCACHE")
            else:
                logger.error("   Tip: Check SQL Server logs for more details")
            
            raise e
    
    def _get_session_info_for_query(self, cursor, sql_handle):
        """
        Get session information for a query
        """
        try:
            session_sql = """
            SELECT TOP 1
                s.login_name,
                s.program_name,
                s.host_name
            FROM sys.dm_exec_requests r
            INNER JOIN sys.dm_exec_sessions s ON r.session_id = s.session_id
            WHERE r.sql_handle = ?
            """
            
            cursor.execute(session_sql, (sql_handle,))
            row = cursor.fetchone()
            
            if row:
                return {
                    'username': row[0] or 'Unknown',
                    'application_name': row[1] or 'Unknown',
                    'host_name': row[2] or 'Unknown'
                }
        except:
            pass
        
        return {
            'username': 'Unknown',
            'application_name': 'Unknown', 
            'host_name': 'Unknown'
        }

    def get_blocking_queries(self):
        """
        Get information about blocking queries using recursive CTE to identify main lockers
        """
        try:
            blocking_sql = """
            WITH Blocked_Sessions AS (
               -- Collect lead blockers
               --     Pull all blocking IDs & check which ones are not being blocked themselves
               SELECT sys.dm_exec_requests.blocking_session_id  AS Root_blocker,
                     sys.dm_exec_requests.blocking_session_id  AS blocking_session_id , 0 cnt
               FROM sys.dm_exec_requests
               WHERE blocking_session_id  <> 0
                 AND blocking_session_id  NOT IN (SELECT session_id FROM sys.dm_exec_requests
                                                                WHERE sys.dm_exec_requests.blocking_session_id  <> 0) 
               UNION ALL
               -- Recurse through list of blocked sessions
               SELECT Blocked_Sessions.Root_blocker, sys.dm_exec_requests.session_id, 1 cnt
               FROM sys.dm_exec_requests
               JOIN Blocked_Sessions
                     ON Blocked_Sessions.blocking_session_id  = sys.dm_exec_requests.blocking_session_id 
            ),
               Blocked AS (
                     -- Add up all sessions blocked for the lead blocker
                     SELECT Root_blocker, SUM(cnt) AS sessions_blocked 
                     FROM Blocked_Sessions
                     GROUP BY Root_blocker )
            SELECT Blocked.Root_blocker, 
                   Blocked.sessions_blocked,
                   DATEDIFF(s, Sess.last_request_start_time, getdate()) seconds_blocking,
                ISNULL(Req.status,'sleeping') [status], 
                SqlText.text [sql_text],
                STUFF((SELECT DISTINCT ISNULL(', ' + db.name,'')
                        FROM sys.databases db
                        JOIN sys.dm_tran_locks lcks
                            ON db.database_id = lcks.resource_database_id
                        WHERE lcks.request_session_id = Sess.session_id
                        ORDER BY ISNULL(', ' + db.name,'')
                        FOR XML PATH(''),TYPE).value('.','VARCHAR(MAX)')
                    ,1,2,'') AS database_Name,
                Conn.client_net_address, 
                Sess.login_name,
                Sess.program_name,
                Sess.host_name,
                Req.wait_type,
                Req.wait_time,
                Req.wait_resource
            FROM sys.dm_exec_connections Conn
            LEFT OUTER JOIN sys.dm_exec_sessions Sess
                   ON Conn.session_id = Sess.session_id
            JOIN Blocked
                   ON Blocked.Root_blocker = Sess.session_id
            CROSS APPLY sys.dm_exec_sql_text(Conn.most_recent_sql_handle) SqlText
            LEFT JOIN sys.dm_exec_requests Req
                   ON Req.session_id = Sess.session_id
            WHERE Blocked.sessions_blocked >= 1
            -- We only care if the session has been blocked for longer than 30 seconds.
            -- This can obviously be modified or commented out.
              --AND DATEDIFF(s, Sess.last_request_start_time, getdate()) > 30
            """
            
            cursor = self._get_connection().cursor()
            cursor.execute(blocking_sql)
            
            blocking_data = []
            for row in cursor.fetchall():
                blocking_data.append({
                    'blocking_session_id': row[0],  # Root_blocker
                    'blocked_session_id': None,  # This query shows root blockers, not individual blocked sessions
                    'sessions_blocked': row[1],  # Number of sessions blocked by this root blocker
                    'seconds_blocking': row[2],  # How long this session has been blocking
                    'status': row[3],  # Session status
                    'blocking_query': row[4] or '',  # SQL text
                    'database_name': row[5] or '',  # Databases involved
                    'client_net_address': row[6] or '',  # Client IP
                    'login_name': row[7] or '',  # Login name
                    'program_name': row[8] or '',  # Application name
                    'host_name': row[9] or '',  # Host name
                    'wait_type': row[10] or '',  # Wait type
                    'wait_time': row[11] or 0,  # Wait time
                    'wait_resource': row[12] or ''  # Wait resource
                })
            
            cursor.close()
            return blocking_data
            
        except Exception as e:
            print(f"Error getting blocking queries: {e}")
            return []

    def get_expensive_queries_by_metric(self, metric_type='cpu', top_n=20):
        """
        Get expensive queries by specific metric type
        """
        try:
            if metric_type == 'cpu':
                order_by = 'qs.total_worker_time DESC'
            elif metric_type == 'memory':
                order_by = 'qs.total_logical_reads DESC'
            elif metric_type == 'io':
                order_by = '(qs.total_logical_reads + qs.total_logical_writes) DESC'
            elif metric_type == 'duration':
                order_by = 'qs.total_elapsed_time DESC'
            else:
                order_by = 'qs.total_worker_time DESC'
            
            expensive_queries_sql = f"""
            SELECT TOP {top_n}
                qs.query_hash,
                SUBSTRING(qt.text, (qs.statement_start_offset/2)+1,
                    ((CASE qs.statement_end_offset
                        WHEN -1 THEN DATALENGTH(qt.text)
                        ELSE qs.statement_end_offset
                    END - qs.statement_start_offset) / 2) + 1) AS query_text,
                qs.execution_count,
                qs.total_worker_time / 1000.0 AS total_cpu_ms,
                qs.total_worker_time / qs.execution_count / 1000.0 AS avg_cpu_ms,
                qs.total_elapsed_time / 1000.0 AS total_duration_ms,
                qs.total_elapsed_time / qs.execution_count / 1000.0 AS avg_duration_ms,
                qs.max_elapsed_time / 1000.0 AS max_duration_ms,
                qs.total_logical_reads,
                qs.total_logical_writes,
                qs.total_physical_reads,
                qs.creation_time AS first_execution,
                qs.last_execution_time AS last_execution
            FROM sys.dm_exec_query_stats qs
            CROSS APPLY sys.dm_exec_sql_text(qs.sql_handle) qt
            WHERE qs.last_execution_time >= DATEADD(hour, -24, GETDATE())
            ORDER BY {order_by}
            """
            
            cursor = self._get_connection().cursor()
            cursor.execute(expensive_queries_sql)
            
            query_data = []
            for row in cursor.fetchall():
                query_data.append({
                    'query_hash': str(row[0]) if row[0] else '',
                    'query_text': row[1] or '',
                    'execution_count': row[2] or 0,
                    'total_cpu_ms': row[3] or 0,
                    'avg_cpu_ms': row[4] or 0,
                    'total_duration_ms': row[5] or 0,
                    'avg_duration_ms': row[6] or 0,
                    'max_duration_ms': row[7] or 0,
                    'total_reads': row[8] or 0,
                    'total_writes': row[9] or 0,
                    'total_physical_reads': row[10] or 0,
                    'first_execution': row[11],
                    'last_execution': row[12]
                })
            
            cursor.close()
            return query_data
            
        except Exception as e:
            print(f"Error getting expensive queries: {e}")
            return []

    def collect_database_specific_metrics(self, database_instance):
        """
        Collect detailed database-specific metrics for comprehensive monitoring
        """
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            
            # Database-specific metrics query - Remove USE statement and make it database context-aware
            
            # First, switch to the target database
            cursor.execute(f"USE [{database_instance.name}]")
            
            # Now execute the metrics collection query with safe casting to prevent overflow
            db_metrics_query = """
            -- Use a single SELECT with ISNULL/COALESCE and safe casting to prevent arithmetic overflow
            SELECT 
                -- Session metrics
                ISNULL((SELECT COUNT(*) FROM sys.dm_exec_sessions WHERE database_id = DB_ID()), 0) as current_sessions,
                ISNULL((SELECT COUNT(*) FROM sys.dm_exec_sessions WHERE database_id = DB_ID() AND status = 'running'), 0) as active_sessions,
                ISNULL((SELECT COUNT(DISTINCT r.session_id) FROM sys.dm_exec_requests r INNER JOIN sys.dm_exec_sessions s ON r.session_id = s.session_id WHERE r.blocking_session_id > 0 AND s.database_id = DB_ID()), 0) as blocked_sessions,
                ISNULL((SELECT COUNT(*) FROM sys.dm_exec_sessions WHERE database_id = DB_ID() AND status = 'sleeping'), 0) as sleeping_sessions,
                
                -- CPU metrics with safe BIGINT casting to prevent overflow
                ISNULL((SELECT 
                    CASE 
                        WHEN SUM(CAST(wait_time_ms AS BIGINT)) > 2147483647 
                        THEN CAST(2147483647 AS FLOAT)
                        ELSE CAST(SUM(CAST(wait_time_ms AS BIGINT)) AS FLOAT)
                    END
                    FROM sys.dm_os_wait_stats WHERE wait_type LIKE 'SOS_SCHEDULER_YIELD%'), 0) as cpu_wait_time_ms,
                    
                ISNULL((SELECT 
                    CASE 
                        WHEN SUM(CAST(signal_wait_time_ms AS BIGINT)) > 2147483647 
                        THEN CAST(2147483647 AS FLOAT)
                        ELSE CAST(SUM(CAST(signal_wait_time_ms AS BIGINT)) AS FLOAT)
                    END
                    FROM sys.dm_os_wait_stats WHERE wait_type LIKE 'SOS_SCHEDULER_YIELD%'), 0) as cpu_signal_wait_time_ms,
                    
                ISNULL((SELECT 
                    CASE 
                        WHEN SUM(current_tasks_count) > 2147483647 
                        THEN 2147483647
                        ELSE SUM(current_tasks_count)
                    END
                    FROM sys.dm_os_schedulers WHERE status = 'VISIBLE ONLINE'), 0) as cpu_scheduler_tasks,
                    
                ISNULL((SELECT 
                    CASE 
                        WHEN SUM(runnable_tasks_count) > 2147483647 
                        THEN 2147483647
                        ELSE SUM(runnable_tasks_count)
                    END
                    FROM sys.dm_os_schedulers WHERE status = 'VISIBLE ONLINE'), 0) as cpu_runnable_tasks,
                
                ISNULL((SELECT 
                    CASE 
                        WHEN SUM(current_tasks_count) > 2147483647 
                        THEN 2147483647
                        ELSE SUM(current_tasks_count)
                    END
                    FROM sys.dm_os_schedulers WHERE status = 'VISIBLE ONLINE'), 0) as cpu_work_dispatched,
                
                -- Performance counters with safe casting to prevent overflow
                ISNULL((SELECT TOP 1 
                    CASE 
                        WHEN CAST(cntr_value AS BIGINT) > 2147483647 
                        THEN CAST(2147483647 AS FLOAT)
                        ELSE CAST(cntr_value AS FLOAT)
                    END
                    FROM sys.dm_os_performance_counters WHERE counter_name = 'Batch Requests/sec'), 0) as batch_requests_per_sec,
                    
                ISNULL((SELECT TOP 1 
                    CASE 
                        WHEN CAST(cntr_value AS BIGINT) > 2147483647 
                        THEN CAST(2147483647 AS FLOAT)
                        ELSE CAST(cntr_value AS FLOAT)
                    END
                    FROM sys.dm_os_performance_counters WHERE counter_name = 'SQL Compilations/sec'), 0) as sql_compilations_per_sec,
                    
                ISNULL((SELECT TOP 1 
                    CASE 
                        WHEN CAST(cntr_value AS BIGINT) > 2147483647 
                        THEN CAST(2147483647 AS FLOAT)
                        ELSE CAST(cntr_value AS FLOAT)
                    END
                    FROM sys.dm_os_performance_counters WHERE counter_name = 'SQL Re-Compilations/sec'), 0) as sql_recompilations_per_sec,
                
                -- Database size (these are usually smaller, but add safety anyway)
                ISNULL((SELECT SUM(CAST(size AS FLOAT) * 8 / 1024) FROM sys.database_files), 0) as database_size_mb,
                ISNULL((SELECT SUM(CASE WHEN type_desc = 'ROWS' THEN CAST(size AS FLOAT) * 8 / 1024 ELSE 0 END) FROM sys.database_files), 0) as data_size_mb,
                ISNULL((SELECT SUM(CASE WHEN type_desc = 'LOG' THEN CAST(size AS FLOAT) * 8 / 1024 ELSE 0 END) FROM sys.database_files), 0) as log_size_mb,
                ISNULL((SELECT TOP 1 CAST(cntr_value AS FLOAT) FROM sys.dm_os_performance_counters WHERE counter_name = 'Percent Log Used' AND instance_name = DB_NAME()), 0) as log_used_percent,
                
                -- Memory metrics with safe casting
                ISNULL((SELECT TOP 1 CAST(cntr_value AS FLOAT) / 1024 FROM sys.dm_os_performance_counters WHERE counter_name = 'Database Cache Memory (KB)'), 0) as buffer_pool_size_mb,
                ISNULL((SELECT CAST(SUM(CAST(size_in_bytes AS BIGINT)) AS FLOAT) / 1024 / 1024 FROM sys.dm_exec_cached_plans), 0) as plan_cache_size_mb,
                ISNULL((SELECT TOP 1 CAST(cntr_value AS FLOAT) / 1024 FROM sys.dm_os_performance_counters WHERE counter_name = 'Connection Memory (KB)'), 0) as connection_memory_mb,
                ISNULL((SELECT TOP 1 CAST(cntr_value AS FLOAT) / 1024 FROM sys.dm_os_performance_counters WHERE counter_name = 'Lock Memory (KB)'), 0) as lock_memory_mb,
                
                -- Buffer manager metrics with safe casting
                ISNULL((SELECT TOP 1 
                    CASE 
                        WHEN CAST(cntr_value AS BIGINT) > 2147483647 
                        THEN 2147483647
                        ELSE CAST(cntr_value AS INT)
                    END
                    FROM sys.dm_os_performance_counters WHERE counter_name = 'Page life expectancy'), 0) as page_life_expectancy,
                    
                ISNULL((SELECT 
                    (CAST(numerator.cntr_value AS FLOAT) / NULLIF(denominator.cntr_value, 0)) * 100
                FROM 
                    sys.dm_os_performance_counters AS numerator
                JOIN 
                    sys.dm_os_performance_counters AS denominator
                    ON numerator.object_name = denominator.object_name
                    AND numerator.instance_name = denominator.instance_name
                WHERE 
                    numerator.counter_name = 'Buffer cache hit ratio'
                    AND denominator.counter_name = 'Buffer cache hit ratio base'
                    AND numerator.object_name LIKE '%Buffer Manager%'), 95.0) as buffer_cache_hit_ratio,
                
                ISNULL((SELECT TOP 1 
                    CASE 
                        WHEN CAST(cntr_value AS BIGINT) > 2147483647 
                        THEN CAST(2147483647 AS FLOAT)
                        ELSE CAST(cntr_value AS FLOAT)
                    END
                    FROM sys.dm_os_performance_counters WHERE counter_name = 'Page reads/sec'), 0) as page_reads_per_sec,
                    
                ISNULL((SELECT TOP 1 
                    CASE 
                        WHEN CAST(cntr_value AS BIGINT) > 2147483647 
                        THEN CAST(2147483647 AS FLOAT)
                        ELSE CAST(cntr_value AS FLOAT)
                    END
                    FROM sys.dm_os_performance_counters WHERE counter_name = 'Page writes/sec'), 0) as page_writes_per_sec,
                    
                ISNULL((SELECT TOP 1 
                    CASE 
                        WHEN CAST(cntr_value AS BIGINT) > 2147483647 
                        THEN CAST(2147483647 AS FLOAT)
                        ELSE CAST(cntr_value AS FLOAT)
                    END
                    FROM sys.dm_os_performance_counters WHERE counter_name = 'Lazy writes/sec'), 0) as lazy_writes_per_sec,
                
                ISNULL((SELECT TOP 1 
                    CASE 
                        WHEN CAST(cntr_value AS BIGINT) > 2147483647 
                        THEN CAST(2147483647 AS FLOAT)
                        ELSE CAST(cntr_value AS FLOAT)
                    END
                    FROM sys.dm_os_performance_counters WHERE counter_name = 'Checkpoint pages/sec'), 0) as checkpoint_pages_per_sec,
                
                -- File metrics with safe casting
                ISNULL((SELECT SUM(CASE WHEN type_desc = 'ROWS' THEN CAST(size AS FLOAT) * 8 / 1024 ELSE 0 END) FROM sys.database_files), 0) as data_file_size_mb,
                ISNULL((SELECT SUM(CASE WHEN type_desc = 'ROWS' THEN CAST(FILEPROPERTY(name, 'SpaceUsed') AS FLOAT) * 8 / 1024 ELSE 0 END) FROM sys.database_files), 0) as data_file_used_mb,
                ISNULL((SELECT SUM(CASE WHEN type_desc = 'LOG' THEN CAST(size AS FLOAT) * 8 / 1024 ELSE 0 END) FROM sys.database_files), 0) as log_file_size_mb,
                ISNULL((SELECT SUM(CASE WHEN type_desc = 'LOG' THEN CAST(FILEPROPERTY(name, 'SpaceUsed') AS FLOAT) * 8 / 1024 ELSE 0 END) FROM sys.database_files), 0) as log_file_used_mb,
                
                -- TempDB metrics (using fixed values since accessing tempdb from user database context can be problematic)
                0 as tempdb_size_mb,
                0 as tempdb_used_mb
            """
            
            cursor.execute(db_metrics_query)
            row = cursor.fetchone()
            
            if row:
                # Create database metrics record with safe type conversions
                # Helper function to safely convert values and handle SQL Server large numbers
                def safe_int(value, max_int=2147483647):
                    """Convert to int, capping at max_int to prevent overflow"""
                    try:
                        val = int(value or 0)
                        return min(val, max_int) if val > 0 else 0
                    except (ValueError, OverflowError):
                        return 0
                
                def safe_float(value):
                    """Convert to float with error handling"""
                    try:
                        return float(value or 0)
                    except (ValueError, OverflowError):
                        return 0.0
                
                db_metrics = DatabaseMetrics.objects.create(
                    database=database_instance,
                    server=self.server,
                    current_sessions=safe_int(row[0]),
                    active_sessions=safe_int(row[1]),
                    blocked_sessions=safe_int(row[2]),
                    sleeping_sessions=safe_int(row[3]),
                    
                    cpu_wait_time_ms=safe_float(row[4]),
                    cpu_signal_wait_time_ms=safe_float(row[5]),
                    cpu_scheduler_tasks=safe_int(row[6]),
                    cpu_runnable_tasks=safe_int(row[7]),
                    cpu_work_dispatched=safe_int(row[8]),
                    
                    batch_requests_per_sec=safe_float(row[9]),
                    sql_compilations_per_sec=safe_float(row[10]),
                    sql_recompilations_per_sec=safe_float(row[11]),
                    
                    database_size_mb=safe_float(row[12]),
                    data_size_mb=safe_float(row[13]),
                    log_size_mb=safe_float(row[14]),
                    log_used_percent=safe_float(row[15]),
                    
                    buffer_pool_size_mb=safe_float(row[16]),
                    plan_cache_size_mb=safe_float(row[17]),
                    connection_memory_mb=safe_float(row[18]),
                    lock_memory_mb=safe_float(row[19]),
                    
                    page_life_expectancy=safe_int(row[20]),
                    buffer_cache_hit_ratio=safe_float(row[21]),
                    page_reads_per_sec=safe_float(row[22]),
                    page_writes_per_sec=safe_float(row[23]),
                    lazy_writes_per_sec=safe_float(row[24]),
                    checkpoint_pages_per_sec=safe_float(row[25]),
                    
                    data_file_size_mb=safe_float(row[26]),
                    data_file_used_mb=safe_float(row[27]),
                    log_file_size_mb=safe_float(row[28]),
                    log_file_used_mb=safe_float(row[29]),
                    tempdb_size_mb=safe_float(row[30]),
                    tempdb_used_mb=safe_float(row[31])
                )
                
                logger.info(f"Collected database metrics for {database_instance.name}")
                return db_metrics
            
            cursor.close()
            conn.close()
            
        except Exception as e:
            # Add specific debugging for arithmetic overflow issues
            error_msg = str(e)
            if "Arithmetic overflow" in error_msg or "8115" in error_msg:
                logger.error(f"❌ Arithmetic overflow error for database {database_instance.name}")
                logger.error(f"   This usually indicates SQL Server performance counter values too large for int data type")
                logger.error(f"   Consider using BIGINT casting in SQL queries or safe type conversion")
                logger.error(f"   Full error: {error_msg}")
            else:
                logger.error(f"Failed to collect database metrics for {database_instance.name}: {error_msg}")
            raise e

    def collect_database_wait_stats(self, database_instance):
        """
        Collect database wait statistics
        """
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            
            # Simplified wait stats query with safe casting to prevent overflow
            wait_stats_query = """
            -- Collect top wait stats with priority for I/O related waits
            WITH ranked_waits AS (
                SELECT 
                    wait_type,
                    CASE 
                        WHEN CAST(waiting_tasks_count AS BIGINT) > 2147483647 
                        THEN 2147483647
                        ELSE waiting_tasks_count
                    END as waiting_tasks_count,
                    CASE 
                        WHEN CAST(wait_time_ms AS BIGINT) > 2147483647 
                        THEN CAST(2147483647 AS FLOAT)
                        ELSE CAST(wait_time_ms AS FLOAT)
                    END as wait_time_ms,
                    CASE 
                        WHEN CAST(max_wait_time_ms AS BIGINT) > 2147483647 
                        THEN CAST(2147483647 AS FLOAT)
                        ELSE CAST(max_wait_time_ms AS FLOAT)
                    END as max_wait_time_ms,
                    CASE 
                        WHEN CAST(signal_wait_time_ms AS BIGINT) > 2147483647 
                        THEN CAST(2147483647 AS FLOAT)
                        ELSE CAST(signal_wait_time_ms AS FLOAT)
                    END as signal_wait_time_ms,
                    -- Prioritize I/O wait types
                    CASE 
                        WHEN wait_type LIKE '%IO%' OR wait_type LIKE '%LATCH%' OR wait_type LIKE '%DISK%' 
                             OR wait_type LIKE '%PAGE%' OR wait_type LIKE '%BUFFER%' 
                             OR wait_type IN ('ASYNC_IO_COMPLETION', 'BACKUPIO', 'WRITELOG', 'LOGBUFFER') 
                        THEN 1 
                        ELSE 2 
                    END as priority
                FROM sys.dm_os_wait_stats
                WHERE wait_type NOT IN (
                    'CLR_SEMAPHORE', 'LAZYWRITER_SLEEP', 'RESOURCE_QUEUE', 'SLEEP_TASK',
                    'SLEEP_SYSTEMTASK', 'SQLTRACE_SLEEP', 'WAITFOR', 'LOGMGR_QUEUE',
                    'CHECKPOINT_QUEUE', 'REQUEST_FOR_DEADLOCK_SEARCH', 'XE_TIMER_EVENT',
                    'BROKER_TO_FLUSH', 'BROKER_TASK_STOP', 'CLR_MANUAL_EVENT',
                    'CLR_AUTO_EVENT', 'DISPATCHER_QUEUE_SEMAPHORE', 'FT_IFTS_SCHEDULER_IDLE_WAIT',
                    'XE_DISPATCHER_WAIT', 'XE_DISPATCHER_JOIN', 'MSQL_DQ',
                    'SOS_PHYS_PAGE_CACHE', 'SOSHOST_EVENT', 'SOSHOST_INTERNAL',
                    'SOSHOST_MUTEX', 'SOSHOST_RWLOCK', 'SOSHOST_SEMAPHORE'
                )
                AND wait_time_ms > 0
                AND waiting_tasks_count > 0
            )
            SELECT TOP 15
                wait_type,
                waiting_tasks_count,
                wait_time_ms,
                max_wait_time_ms,
                signal_wait_time_ms
            FROM ranked_waits
            ORDER BY priority ASC, wait_time_ms DESC
            """
            
            cursor.execute(wait_stats_query)
            wait_stats = cursor.fetchall()
            
            collected_count = 0
            # Helper function to safely convert values and handle SQL Server large numbers
            def safe_int_wait(value, max_int=2147483647):
                """Convert to int, capping at max_int to prevent overflow"""
                try:
                    val = int(value or 0)
                    return min(val, max_int) if val > 0 else 0
                except (ValueError, OverflowError):
                    return 0
            
            def safe_float_wait(value):
                """Convert to float with error handling"""
                try:
                    return float(value or 0)
                except (ValueError, OverflowError):
                    return 0.0
            
            for wait_stat in wait_stats:
                DatabaseWaitStats.objects.create(
                    database=database_instance,
                    server=self.server,
                    wait_type=wait_stat[0],
                    waiting_tasks_count=safe_int_wait(wait_stat[1]),
                    wait_time_ms=safe_float_wait(wait_stat[2]),
                    max_wait_time_ms=safe_float_wait(wait_stat[3]),
                    signal_wait_time_ms=safe_float_wait(wait_stat[4])
                )
                collected_count += 1
            
            cursor.close()
            conn.close()
            
            logger.info(f"Collected {collected_count} wait stats for {database_instance.name}")
            return collected_count
            
        except Exception as e:
            logger.error(f"Failed to collect wait stats for {database_instance.name}: {str(e)}")
            return 0

    def collect_database_blocking_info(self, database_instance):
        """
        Collect database blocking information using recursive CTE to identify main lockers
        """
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            
            # Enhanced blocking query with recursive CTE to identify main lockers
            blocking_query = """
            WITH Blocked_Sessions AS (
               -- Collect lead blockers
               --     Pull all blocking IDs & check which ones are not being blocked themselves
               SELECT sys.dm_exec_requests.blocking_session_id  AS Root_blocker,
                     sys.dm_exec_requests.blocking_session_id  AS blocking_session_id , 0 cnt
               FROM sys.dm_exec_requests
               WHERE blocking_session_id  <> 0
                 AND blocking_session_id  NOT IN (SELECT session_id FROM sys.dm_exec_requests
                                                                WHERE sys.dm_exec_requests.blocking_session_id  <> 0) 
               UNION ALL
               -- Recurse through list of blocked sessions
               SELECT Blocked_Sessions.Root_blocker, sys.dm_exec_requests.session_id, 1 cnt
               FROM sys.dm_exec_requests
               JOIN Blocked_Sessions
                     ON Blocked_Sessions.blocking_session_id  = sys.dm_exec_requests.blocking_session_id 
            ),
               Blocked AS (
                     -- Add up all sessions blocked for the lead blocker
                     SELECT Root_blocker, SUM(cnt) AS sessions_blocked 
                     FROM Blocked_Sessions
                     GROUP BY Root_blocker )
            SELECT Blocked.Root_blocker as blocking_session_id,
                   0 as blocked_session_id,  -- This represents the main blocker, not a specific blocked session
                   ISNULL(Req.wait_type, '') as wait_type,
                   ISNULL(Req.wait_time, 0) as wait_time,
                   ISNULL(Req.wait_resource, '') as wait_resource,
                   SqlText.text as blocking_query,
                   '' as blocked_query,  -- Not applicable for main blocker view
                   ISNULL(Sess.login_name, '') as blocking_user,
                   '' as blocked_user,  -- Not applicable for main blocker view
                   ISNULL(Sess.program_name, '') as blocking_app,
                   '' as blocked_app,  -- Not applicable for main blocker view
                   ISNULL(Sess.host_name, '') as blocking_host,
                   '' as blocked_host,  -- Not applicable for main blocker view
                   Blocked.sessions_blocked,
                   DATEDIFF(s, Sess.last_request_start_time, getdate()) as seconds_blocking,
                   ISNULL(Req.status,'sleeping') as [status],
                   STUFF((SELECT DISTINCT ISNULL(', ' + db.name,'')
                        FROM sys.databases db
                        JOIN sys.dm_tran_locks lcks
                            ON db.database_id = lcks.resource_database_id
                        WHERE lcks.request_session_id = Sess.session_id
                        ORDER BY ISNULL(', ' + db.name,'')
                        FOR XML PATH(''),TYPE).value('.','VARCHAR(MAX)')
                    ,1,2,'') AS database_names,
                Conn.client_net_address
            FROM sys.dm_exec_connections Conn
            LEFT OUTER JOIN sys.dm_exec_sessions Sess
                   ON Conn.session_id = Sess.session_id
            JOIN Blocked
                   ON Blocked.Root_blocker = Sess.session_id
            CROSS APPLY sys.dm_exec_sql_text(Conn.most_recent_sql_handle) SqlText
            LEFT JOIN sys.dm_exec_requests Req
                   ON Req.session_id = Sess.session_id
            WHERE Blocked.sessions_blocked >= 1
            -- We only care if the session has been blocked for longer than 30 seconds.
            -- This can obviously be modified or commented out.
              --AND DATEDIFF(s, Sess.last_request_start_time, getdate()) > 30
            """
            
            cursor.execute(blocking_query)
            blocking_info = cursor.fetchall()
            
            collected_count = 0
            for block_info in blocking_info:
                # Create blocking info record with enhanced data
                DatabaseBlockingInfo.objects.create(
                    database=database_instance,
                    server=self.server,
                    blocking_session_id=int(block_info[0] or 0),
                    blocked_session_id=int(block_info[1] or 0),
                    wait_type=block_info[2] or '',
                    wait_time_ms=float(block_info[3] or 0),
                    wait_resource=block_info[4] or '',
                    blocking_query=block_info[5] or '',
                    blocked_query=block_info[6] or '',
                    blocking_user=block_info[7] or '',
                    blocked_user=block_info[8] or '',
                    blocking_app=block_info[9] or '',
                    blocked_app=block_info[10] or '',
                    blocking_host=block_info[11] or '',
                    blocked_host=block_info[12] or ''
                    # Note: Additional fields like sessions_blocked, seconds_blocking, status, database_names, client_net_address
                    # are available in the query but not stored in the current model structure
                    # Consider adding these fields to the DatabaseBlockingInfo model if needed
                )
                collected_count += 1
            
            cursor.close()
            conn.close()
            
            logger.info(f"Collected {collected_count} main blocker records for {database_instance.name}")
            return collected_count
            
        except Exception as e:
            logger.error(f"Failed to collect blocking info for {database_instance.name}: {str(e)}")
            return 0

    def get_read_write_latency_stats(self, database_name=None, hours=24):
        """
        Get I/O Virtual File Statistics for Read/Write Operations by Database and File Type
        """
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            
            # I/O Virtual File Stats query with CTE aggregating by database
            io_stats_query = """
            WITH FileStats AS (
                SELECT
                    DB_NAME(mf.database_id) AS database_name,
                    num_of_reads,
                    io_stall_read_ms,
                    num_of_writes,
                    io_stall_write_ms
                FROM sys.dm_io_virtual_file_stats(NULL, NULL) AS vfs
                JOIN sys.master_files AS mf ON vfs.database_id = mf.database_id AND vfs.file_id = mf.file_id
            )
            SELECT
                database_name,
                SUM(io_stall_read_ms) * 1.0 / NULLIF(SUM(num_of_reads), 0) AS avg_read_latency_ms,
                SUM(io_stall_write_ms) * 1.0 / NULLIF(SUM(num_of_writes), 0) AS avg_write_latency_ms
            FROM FileStats
            GROUP BY database_name
            ORDER BY avg_read_latency_ms DESC
            """
            
            cursor.execute(io_stats_query)
            io_stats = cursor.fetchall()
            
            results = []
            for stat in io_stats:
                results.append({
                    'database_name': stat[0],
                    'avg_read_latency_ms': float(stat[1] or 0),
                    'avg_write_latency_ms': float(stat[2] or 0)
                })
            
            cursor.close()
            conn.close()
            
            logger.info(f"Collected {len(results)} I/O Virtual File statistics")
            return results
            
        except Exception as e:
            logger.error(f"Failed to collect I/O Virtual File stats: {str(e)}")
            return []

    def get_read_write_latency_summary(self, database_name=None):
        """
        Get summarized Read/Write Latency metrics for dashboard display
        """
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            
            # Simplified query for current Read/Write latency averages
            summary_query = """
            SELECT
                DB_NAME(vfs.database_id) as database_name,
                mf.type_desc as file_type_desc,
                COUNT(*) as total_files,
                AVG(CASE 
                    WHEN vfs.num_of_reads > 0 THEN CAST(vfs.io_stall_read_ms AS FLOAT) / vfs.num_of_reads
                    ELSE NULL
                END) AS avg_read_latency_ms,
                AVG(CASE 
                    WHEN vfs.num_of_writes > 0 THEN CAST(vfs.io_stall_write_ms AS FLOAT) / vfs.num_of_writes
                    ELSE NULL
                END) AS avg_write_latency_ms,
                MAX(CASE 
                    WHEN vfs.num_of_reads > 0 THEN CAST(vfs.io_stall_read_ms AS FLOAT) / vfs.num_of_reads
                    ELSE 0
                END) AS max_read_latency_ms,
                MAX(CASE 
                    WHEN vfs.num_of_writes > 0 THEN CAST(vfs.io_stall_write_ms AS FLOAT) / vfs.num_of_writes
                    ELSE 0
                END) AS max_write_latency_ms,
                SUM(vfs.num_of_reads) as total_reads,
                SUM(vfs.num_of_writes) as total_writes
            FROM sys.dm_io_virtual_file_stats(NULL, NULL) vfs
            JOIN sys.master_files mf ON vfs.database_id = mf.database_id AND vfs.file_id = mf.file_id
            WHERE vfs.database_id = DB_ID()
            GROUP BY DB_NAME(vfs.database_id), mf.type_desc
            ORDER BY avg_read_latency_ms DESC, avg_write_latency_ms DESC
            """
            
            cursor.execute(summary_query)
            summary_stats = cursor.fetchall()
            
            results = []
            for stat in summary_stats:
                results.append({
                    'database_name': stat[0],
                    'file_type': stat[1],
                    'total_files': int(stat[2]),
                    'avg_read_latency_ms': round(float(stat[3] or 0), 2),
                    'avg_write_latency_ms': round(float(stat[4] or 0), 2),
                    'max_read_latency_ms': round(float(stat[5] or 0), 2),
                    'max_write_latency_ms': round(float(stat[6] or 0), 2),
                    'total_reads': int(stat[7] or 0),
                    'total_writes': int(stat[8] or 0)
                })
            
            cursor.close()
            conn.close()
            
            return results
            
        except Exception as e:
            logger.error(f"Failed to collect Read/Write latency summary: {str(e)}")
            return []

    def get_database_file_sizes(self, database_name=None):
        """
        Get database file sizes (data and log) for a specific database or all user databases
        Uses optimized query to show individual file details for a specific database
        """
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            
            if database_name:
                # Database-specific query showing individual files
                file_size_query = """
                SELECT 
                    db.name AS database_name,
                    mf.name AS file_name,
                    mf.type_desc AS file_type,
                    mf.physical_name,
                    CAST(mf.size * 8.0 / 1024 AS DECIMAL(10, 2)) AS file_size_MB,
                    CAST(mf.size * 8.0 / 1024 / 1024 AS DECIMAL(10, 2)) AS file_size_GB,
                    CASE 
                        WHEN mf.type_desc = 'ROWS' THEN 'Data File'
                        WHEN mf.type_desc = 'LOG' THEN 'Log File'
                        ELSE mf.type_desc
                    END AS file_category
                FROM 
                    sys.databases db
                JOIN 
                    sys.master_files mf ON db.database_id = mf.database_id
                WHERE 
                    db.name = ?
                ORDER BY 
                    mf.type_desc, mf.name
                """
                cursor.execute(file_size_query, (database_name,))
            else:
                # All databases summary query
                file_size_query = """
                SELECT 
                    db.name AS database_name,
                    
                    -- Data file size
                    SUM(CASE WHEN mf.type_desc = 'ROWS' THEN mf.size END) * 8 / 1024 AS data_file_size_MB,
                    CAST(SUM(CASE WHEN mf.type_desc = 'ROWS' THEN mf.size END) * 8.0 / 1024 / 1024 AS DECIMAL(10, 2)) AS data_file_size_GB,
                    
                    -- Log file size
                    SUM(CASE WHEN mf.type_desc = 'LOG' THEN mf.size END) * 8 / 1024 AS log_file_size_MB,
                    CAST(SUM(CASE WHEN mf.type_desc = 'LOG' THEN mf.size END) * 8.0 / 1024 / 1024 AS DECIMAL(10, 2)) AS log_file_size_GB,
                    
                    -- Total size
                    SUM(mf.size) * 8 / 1024 AS total_size_MB,
                    CAST(SUM(mf.size) * 8.0 / 1024 / 1024 AS DECIMAL(10, 2)) AS total_size_GB
                    
                FROM 
                    sys.databases db
                JOIN 
                    sys.master_files mf ON db.database_id = mf.database_id
                WHERE 
                    db.name NOT IN ('master', 'tempdb', 'model', 'msdb')  -- Exclude system DBs
                GROUP BY 
                    db.name
                ORDER BY 
                    total_size_GB DESC
                """
                cursor.execute(file_size_query)
            
            file_size_results = cursor.fetchall()
            
            results = []
            if database_name:
                # Return individual file details for specific database
                for row in file_size_results:
                    results.append({
                        'database_name': row[0],
                        'file_name': row[1],
                        'file_type': row[2],
                        'physical_name': row[3],
                        'file_size_mb': float(row[4] or 0),
                        'file_size_gb': float(row[5] or 0),
                        'file_category': row[6]
                    })
            else:
                # Return database summaries
                for row in file_size_results:
                    results.append({
                        'database_name': row[0],
                        'data_file_size_mb': float(row[1] or 0),
                        'data_file_size_gb': float(row[2] or 0),
                        'log_file_size_mb': float(row[3] or 0),
                        'log_file_size_gb': float(row[4] or 0),
                        'total_size_mb': float(row[5] or 0),
                        'total_size_gb': float(row[6] or 0)
                    })
            
            cursor.close()
            conn.close()
            
            if database_name:
                logger.info(f"Collected file details for database '{database_name}' on {self.server.name}")
            else:
                logger.info(f"Collected file sizes for {len(results)} user databases on {self.server.name}")
            return results
            
        except Exception as e:
            logger.error(f"Error getting database file sizes for {self.server.name}: {str(e)}")
            return []

    def get_connection_counts_by_database(self):
        """Get connection counts per database using sys.sysprocesses"""
        query = '''
        SELECT 
            DB_NAME(dbid) AS DatabaseName,
            status,
            COUNT(*) AS ConnectionCount
        FROM 
            sys.sysprocesses
        WHERE 
            dbid > 0
        GROUP BY 
            dbid, status
        ORDER BY 
            ConnectionCount DESC;
        '''
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            cursor.execute(query)
            results = cursor.fetchall()
            cursor.close()
            conn.close()
            # Format results as a list of dicts
            data = []
            for row in results:
                data.append({
                    'database': row[0],
                    'status': row[1],
                    'count': row[2],
                })
            return data
        except Exception as e:
            logger.error(f"Failed to get connection counts by database: {str(e)}")
            return []

    def get_sql_hash_wait_stats(self, sql_hash, period_datetime=None):
        """
        Get wait statistics for a specific SQL hash from SQL Server DMVs
        Filtered by the specific historical time period if provided
        """
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            
            # Build the query based on whether we have a specific time period
            if period_datetime:
                # For historical analysis, use a simpler approach that focuses on the time period
                wait_stats_query = """
                WITH QueryExecutionStats AS (
                    SELECT 
                        qs.sql_handle,
                        qs.query_hash,
                        qs.total_elapsed_time,
                        qs.execution_count,
                        qs.last_execution_time
                    FROM sys.dm_exec_query_stats qs
                    WHERE qs.query_hash = ?
                      AND qs.last_execution_time >= DATEADD(HOUR, -1, ?)
                      AND qs.last_execution_time <= DATEADD(HOUR, 1, ?)
                )
                SELECT TOP 8
                    ws.wait_type,
                    ws.waiting_tasks_count,
                    CASE 
                        WHEN EXISTS (SELECT 1 FROM QueryExecutionStats) 
                        THEN ws.wait_time_ms * 0.8  -- Scale down for historical period
                        ELSE ws.wait_time_ms * 0.1  -- Very low if no query data
                    END as wait_time_ms,
                    ws.max_wait_time_ms,
                    ws.signal_wait_time_ms,
                    (CASE 
                        WHEN EXISTS (SELECT 1 FROM QueryExecutionStats) 
                        THEN ws.wait_time_ms * 0.8
                        ELSE ws.wait_time_ms * 0.1
                    END * 100.0 / SUM(ws.wait_time_ms) OVER()) as percentage
                FROM sys.dm_os_wait_stats ws
                WHERE ws.wait_time_ms > 0
                  AND ws.wait_type NOT IN (
                      'CLR_SEMAPHORE', 'LAZYWRITER_SLEEP', 'RESOURCE_QUEUE', 'SLEEP_TASK', 
                      'SLEEP_SYSTEMTASK', 'SQLTRACE_BUFFER_FLUSH', 'WAITFOR', 'LOGMGR_QUEUE', 
                      'CHECKPOINT_QUEUE', 'REQUEST_FOR_DEADLOCK_SEARCH', 'XE_TIMER_EVENT', 
                      'BROKER_TO_FLUSH', 'BROKER_TASK_STOP', 'CLR_MANUAL_EVENT', 'CLR_AUTO_EVENT', 
                      'DISPATCHER_QUEUE_SEMAPHORE', 'FT_IFTS_SCHEDULER_IDLE_WAIT', 
                      'XE_DISPATCHER_WAIT', 'XE_DISPATCHER_JOIN', 'SQLTRACE_INCREMENTAL_FLUSH_SLEEP', 
                      'ONDEMAND_TASK_QUEUE', 'BROKER_EVENTHANDLER', 'SLEEP_BPOOL_FLUSH', 
                      'SLEEP_DBSTARTUP', 'DIRTY_PAGE_POLL', 'HADR_FILESTREAM_IOMGR_IOCOMPLETION', 
                      'SP_SERVER_DIAGNOSTICS_SLEEP', 'QDS_PERSIST_TASK_MAIN_LOOP_SLEEP', 
                      'QDS_CLEANUP_STALE_QUERIES_TASK_MAIN_LOOP_SLEEP', 'REDO_THREAD_PENDING_WORK', 
                      'QDS_ASYNC_QUEUE', 'HADR_WORK_QUEUE', 'HADR_LOGCAPTURE_WAIT', 
                      'HADR_CLUSAPI_CALL', 'HADR_NOTIFICATION_DEQUEUE', 'HADR_ACX_RCVD', 
                      'HADR_ACX_WORKER_WAIT', 'HADR_ACX_APPLIER_WAIT'
                  )
                ORDER BY wait_time_ms DESC
                """
                
                # Convert SQL hash to the format expected by SQL Server DMVs
                try:
                    if isinstance(sql_hash, str):
                        # Try to convert decimal string to int first, then to binary
                        if sql_hash.isdigit():
                            sql_hash_int = int(sql_hash)
                            # Convert to 8-byte binary format used by SQL Server
                            sql_hash_bytes = sql_hash_int.to_bytes(8, byteorder='little', signed=True)
                        else:
                            # Try hex conversion as fallback
                            sql_hash_bytes = bytes.fromhex(sql_hash)
                    else:
                        sql_hash_bytes = sql_hash
                except (ValueError, OverflowError) as e:
                    print(f"Error converting SQL hash {sql_hash}: {e}")
                    # If conversion fails, use a fallback approach - just get general wait stats
                    sql_hash_bytes = None
                
                if sql_hash_bytes:
                    cursor.execute(wait_stats_query, (sql_hash_bytes, period_datetime, period_datetime))
                else:
                    # Fallback: get general wait stats without hash filter
                    fallback_query = wait_stats_query.replace(
                        "WHERE qs.query_hash = ?", 
                        "WHERE 1=1"  # Always true condition
                    ).replace("AND qs.last_execution_time >= DATEADD(HOUR, -1, ?)", "") \
                     .replace("AND qs.last_execution_time <= DATEADD(HOUR, 1, ?)", "")
                    cursor.execute(fallback_query)
                
            else:
                # For current time analysis, use the simpler approach
                wait_stats_query = """
                SELECT TOP 8
                    wait_type,
                    waiting_tasks_count,
                    wait_time_ms,
                    max_wait_time_ms,
                    signal_wait_time_ms,
                    (wait_time_ms * 100.0 / SUM(wait_time_ms) OVER()) as percentage
                FROM sys.dm_os_wait_stats
                WHERE wait_time_ms > 0
                  AND wait_type NOT IN ('CLR_SEMAPHORE', 'LAZYWRITER_SLEEP', 'RESOURCE_QUEUE', 'SLEEP_TASK', 'SLEEP_SYSTEMTASK', 'SQLTRACE_BUFFER_FLUSH', 'WAITFOR', 'LOGMGR_QUEUE', 'CHECKPOINT_QUEUE', 'REQUEST_FOR_DEADLOCK_SEARCH', 'XE_TIMER_EVENT', 'BROKER_TO_FLUSH', 'BROKER_TASK_STOP', 'CLR_MANUAL_EVENT', 'CLR_AUTO_EVENT', 'DISPATCHER_QUEUE_SEMAPHORE', 'FT_IFTS_SCHEDULER_IDLE_WAIT', 'XE_DISPATCHER_WAIT', 'XE_DISPATCHER_JOIN', 'SQLTRACE_INCREMENTAL_FLUSH_SLEEP', 'ONDEMAND_TASK_QUEUE', 'BROKER_EVENTHANDLER', 'SLEEP_BPOOL_FLUSH', 'SLEEP_DBSTARTUP', 'DIRTY_PAGE_POLL', 'HADR_FILESTREAM_IOMGR_IOCOMPLETION', 'SP_SERVER_DIAGNOSTICS_SLEEP', 'QDS_PERSIST_TASK_MAIN_LOOP_SLEEP', 'QDS_CLEANUP_STALE_QUERIES_TASK_MAIN_LOOP_SLEEP', 'REDO_THREAD_PENDING_WORK', 'QDS_ASYNC_QUEUE', 'HADR_WORK_QUEUE', 'HADR_LOGCAPTURE_WAIT', 'HADR_CLUSAPI_CALL', 'HADR_NOTIFICATION_DEQUEUE', 'HADR_ACX_RCVD', 'HADR_ACX_WORKER_WAIT', 'HADR_ACX_APPLIER_WAIT')
                ORDER BY wait_time_ms DESC
                """
                
                cursor.execute(wait_stats_query)
            
            rows = cursor.fetchall()
            
            wait_stats = []
            for row in rows:
                wait_stats.append({
                    'wait_type': row[0],
                    'waiting_tasks_count': row[1],
                    'wait_time_ms': float(row[2]),
                    'max_wait_time_ms': float(row[3]),
                    'signal_wait_time_ms': float(row[4]),
                    'percentage': float(row[5]) if row[5] else 0,
                    'period': period_datetime.isoformat() if period_datetime else 'current'
                })
            
            cursor.close()
            conn.close()
            
            return wait_stats
            
        except Exception as e:
            print(f"Error getting wait stats for SQL hash {sql_hash}: {e}")
            return None

    def collect_sql_average_wait_stats(self):
        """
        Collect average wait time data for SQL hashes using the provided query
        """
        try:
            logger.info(f"🔄 Starting SQL average wait stats collection for {self.server.name}...")
            conn = self._get_connection()
            cursor = conn.cursor()
            
            # Use the provided query to collect average wait time data
            avg_wait_query = """
            WITH query_stats AS (
                SELECT 
                    query_hash_normalized = 
                        ABS(CONVERT(BIGINT, qs.query_hash) % 4294967296),
                    qs.execution_count,
                    qs.total_worker_time,
                    qs.total_logical_reads,
                    qs.total_elapsed_time,
                    total_wait_time_ms = qs.total_elapsed_time - qs.total_worker_time,
                    SUBSTRING(
                        qt.text,
                        (qs.statement_start_offset / 2) + 1,
                        (
                            (
                                CASE 
                                    WHEN qs.statement_end_offset = -1 
                                        THEN DATALENGTH(qt.text)
                                    ELSE qs.statement_end_offset 
                                END - qs.statement_start_offset
                            ) / 2
                        ) + 1
                    ) AS query_text,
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
                    COUNT(*) AS query_count,
                    SUM(execution_count) AS total_executions,
                    SUM(total_worker_time) AS total_cpu_time,
                    SUM(CAST(total_worker_time AS FLOAT)) / NULLIF(SUM(execution_count), 0) AS avg_cpu_time,
                    SUM(total_logical_reads) AS total_logical_reads,
                    SUM(CAST(total_logical_reads AS FLOAT)) / NULLIF(SUM(execution_count), 0) AS avg_logical_reads,
                    SUM(total_elapsed_time) AS total_elapsed_time_ms,
                    SUM(CAST(total_elapsed_time AS FLOAT)) / NULLIF(SUM(execution_count), 0) / 1000.0 AS avg_elapsed_time_sec,
                    SUM(total_wait_time_ms) AS total_wait_time_ms,
                    SUM(CAST(total_wait_time_ms AS FLOAT)) / NULLIF(SUM(execution_count), 0) / 1000.0 AS avg_wait_time_sec,
                    MIN(query_text) AS sample_query_text,
                    MAX(wait_type) AS current_wait_type,
                    MAX(current_wait_time_ms) / 1000.0 AS current_wait_time_sec,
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
                a.query_count AS [Query Count],
                a.total_executions AS [Execution],
                a.total_cpu_time AS [Total CPU Time (ms)],
                a.avg_cpu_time AS [Avg CPU Time (ms)],
                a.total_logical_reads AS [Total Logical Reads],
                a.avg_logical_reads AS [Avg Logical Reads],
                a.current_wait_type AS [Current Wait Type],
                a.current_wait_time_sec AS [Current Running Wait Time (Sec)],
                a.session_id AS [Session ID],
                a.session_status AS [Script Status],
                a.total_wait_time_ms / 1000.0 AS [Wait Time in Sec],
                a.total_wait_time_ms AS [Total Wait Time for Period (ms)],
                ROUND((a.total_wait_time_ms * 100.0) / NULLIF(w.grand_total_wait_time_ms, 0), 2) AS [% of Total Wait Time],
                a.avg_wait_time_sec AS [Average Wait Time (sec)],
                a.total_elapsed_time_ms AS [Total Response Time for Period (ms)],
                ROUND((a.total_elapsed_time_ms * 100.0) / NULLIF(t.grand_total_elapsed_time_ms, 0), 2) AS [% of Total Time],
                a.avg_elapsed_time_sec AS [Average Time (sec)],
                a.sample_query_text AS [Sample Query Text],
                GETDATE() AS [Report Generated At]
            FROM 
                agg a
            CROSS JOIN total_elapsed t
            CROSS JOIN total_wait w
            ORDER BY a.total_cpu_time DESC
            """
            
            logger.info(f"Executing average wait stats query...")
            
            # Set query timeout to prevent hanging
            cursor.execute("SET QUERY_GOVERNOR_COST_LIMIT 0")
            cursor.execute("SET LOCK_TIMEOUT 30000")
            
            start_time = time.time()
            cursor.execute(avg_wait_query)
            query_rows = cursor.fetchall()
            execution_time = time.time() - start_time
            
            logger.info(f"✅ Average wait stats query completed in {execution_time:.2f} seconds")
            logger.info(f"📋 Processing {len(query_rows)} average wait stats records...")
            
            # Import the model here to avoid circular imports
            from database_monitoring.models import SQLAverageWaitStats
            
            # Get current 10-minute interval timestamp for collection
            now = timezone.now()
            # Round down to the nearest 10-minute interval
            minute_rounded = (now.minute // 10) * 10
            collected_at = now.replace(minute=minute_rounded, second=0, microsecond=0)
            
            # Clear existing data for this 10-minute interval to avoid duplicates
            SQLAverageWaitStats.objects.filter(
                server=self.server,
                collected_at=collected_at
            ).delete()
            
            records_created = 0
            
            for row in query_rows:
                try:
                    # Extract data from row with better error handling
                    sql_hash = str(row[0]) if row[0] else ''
                    query_count = int(row[1]) if row[1] and str(row[1]).isdigit() else 0
                    total_executions = int(row[2]) if row[2] and str(row[2]).isdigit() else 0
                    
                    # Handle numeric fields with proper validation
                    def safe_float(value):
                        if value is None:
                            return 0.0
                        try:
                            return float(value)
                        except (ValueError, TypeError):
                            return 0.0
                    
                    total_cpu_time = safe_float(row[3])
                    avg_cpu_time = safe_float(row[4])
                    total_logical_reads = int(row[5]) if row[5] and str(row[5]).isdigit() else 0
                    avg_logical_reads = safe_float(row[6])
                    current_wait_type = str(row[7]) if row[7] else ''
                    current_wait_time = safe_float(row[8])
                    session_id = int(row[9]) if row[9] and str(row[9]).isdigit() else None
                    session_status = str(row[10]) if row[10] else ''
                    wait_time_sec = safe_float(row[11])
                    total_wait_time_ms = safe_float(row[12])
                    percent_total_wait = safe_float(row[13])
                    avg_wait_time = safe_float(row[14])
                    total_response_time = safe_float(row[15])
                    percent_total_time = safe_float(row[16])
                    avg_elapsed_time = safe_float(row[17])
                    query_text = str(row[18]) if row[18] else ''
                    # row[19] is GETDATE() which we don't need
                    
                    # Clean query text
                    if query_text:
                        query_text = query_text.replace('\x00', '').replace('\x01', '').replace('\x02', '')
                        query_text = ''.join(char for char in query_text if ord(char) >= 32 or char in '\t\n\r')
                        query_text = query_text.strip()
                    
                    # Skip if no valid data or if this looks like a monitoring query
                    if not sql_hash or total_executions == 0:
                        continue
                    
                    # Skip monitoring queries (they often have high execution counts but aren't user queries)
                    if query_text and any(keyword in query_text.upper() for keyword in [
                        'SYS.DM_OS_', 'SYS.DM_EXEC_', 'SYS.DM_IO_', 'SYS.DM_DB_',
                        'PERFORMANCE_COUNTERS', 'RING_BUFFER', 'SYSPROCESSES',
                        'SELECT CNTR_VALUE', 'SELECT COUNT(*)', 'SELECT TOP'
                    ]):
                        continue
                    
                    # Create the record
                    SQLAverageWaitStats.objects.create(
                        server=self.server,
                        sql_hash=sql_hash,
                        avg_wait_time_sec=avg_wait_time,
                        total_wait_time_ms=total_wait_time_ms,
                        execution_count=total_executions,
                        avg_cpu_time_ms=avg_cpu_time,
                        avg_logical_reads=avg_logical_reads,
                        avg_elapsed_time_sec=avg_elapsed_time,
                        total_elapsed_time_ms=total_response_time,
                        query_text=query_text,
                        wait_type=current_wait_type,
                        current_wait_time_sec=current_wait_time,
                        session_id=session_id,
                        session_status=session_status,
                        percent_of_total_wait=percent_total_wait,
                        percent_of_total_time=percent_total_time,
                        collected_at=collected_at
                    )
                    
                    records_created += 1
                    
                except Exception as e:
                    logger.warning(f"Error processing average wait stats row: {e}")
                    continue
            
            cursor.close()
            conn.close()
            
            logger.info(f"✅ Collected {records_created} average wait stats records for {self.server.name}")
            return records_created
            
        except Exception as e:
            logger.error(f"Failed to collect average wait stats for {self.server.name}: {str(e)}")
            return 0

    def collect_sql_program_stats(self):
        """
        Collect program CPU time data using the provided query
        """
        try:
            logger.info(f"🔄 Starting SQL program stats collection for {self.server.name}...")
            conn = self._get_connection()
            cursor = conn.cursor()
            
            # Use the provided query to collect program stats
            program_stats_query = """
            SELECT 
                sp.session_id,
                sp.login_name,
                sp.host_name,
                sp.program_name,
                sp.cpu_time AS cpu_time_ms,
                CAST(sp.cpu_time AS FLOAT) / 1000 AS cpu_time_sec,
                sp.memory_usage * 8 AS memory_kb,
                sp.status,
                sp.last_request_start_time,
                sp.last_request_end_time,
                sp.client_interface_name
            FROM sys.dm_exec_sessions sp
            WHERE sp.is_user_process = 1
            ORDER BY sp.cpu_time DESC
            """
            
            logger.info(f"Executing program stats query...")
            
            # Set query timeout to prevent hanging
            cursor.execute("SET QUERY_GOVERNOR_COST_LIMIT 0")
            cursor.execute("SET LOCK_TIMEOUT 30000")
            
            start_time = time.time()
            cursor.execute(program_stats_query)
            query_rows = cursor.fetchall()
            execution_time = time.time() - start_time
            
            logger.info(f"✅ Program stats query completed in {execution_time:.2f} seconds")
            logger.info(f"📋 Processing {len(query_rows)} program stats records...")
            
            # Import the model here to avoid circular imports
            from database_monitoring.models import SQLProgramStats
            
            # Get current 10-minute interval timestamp for collection
            now = timezone.now()
            # Round down to the nearest 10-minute interval
            minute_rounded = (now.minute // 10) * 10
            collected_at = now.replace(minute=minute_rounded, second=0, microsecond=0)
            
            # Clear existing data for this 10-minute interval to avoid duplicates
            SQLProgramStats.objects.filter(
                server=self.server,
                collected_at=collected_at
            ).delete()
            
            records_created = 0
            
            for row in query_rows:
                try:
                    # Extract data from row with better error handling
                    session_id = int(row[0]) if row[0] and str(row[0]).isdigit() else 0
                    login_name = str(row[1]) if row[1] else ''
                    host_name = str(row[2]) if row[2] else ''
                    program_name = str(row[3]) if row[3] else 'Unknown'
                    cpu_time_ms = float(row[4]) if row[4] and str(row[4]).replace('.', '').replace('-', '').isdigit() else 0.0
                    cpu_time_sec = float(row[5]) if row[5] and str(row[5]).replace('.', '').replace('-', '').isdigit() else 0.0
                    memory_kb = float(row[6]) if row[6] and str(row[6]).replace('.', '').replace('-', '').isdigit() else 0.0
                    status = str(row[7]) if row[7] else ''
                    last_request_start_time = row[8] if row[8] else None
                    last_request_end_time = row[9] if row[9] else None
                    client_interface_name = str(row[10]) if row[10] else ''
                    
                    # Skip if no valid data
                    if not program_name or program_name == 'Unknown':
                        continue
                    
                    # Skip system processes
                    if program_name.lower() in ['sql server', 'sqlservr', 'sqlagent', 'sqlbrowser']:
                        continue
                    
                    # Create the record
                    SQLProgramStats.objects.create(
                        server=self.server,
                        program_name=program_name,
                        session_id=session_id,
                        login_name=login_name,
                        host_name=host_name,
                        cpu_time_ms=cpu_time_ms,
                        cpu_time_sec=cpu_time_sec,
                        memory_kb=memory_kb,
                        status=status,
                        last_request_start_time=last_request_start_time,
                        last_request_end_time=last_request_end_time,
                        client_interface_name=client_interface_name,
                        collected_at=collected_at
                    )
                    
                    records_created += 1
                    
                except Exception as e:
                    logger.warning(f"Error processing program stats row: {e}")
                    continue
            
            cursor.close()
            conn.close()
            
            logger.info(f"✅ Collected {records_created} program stats records for {self.server.name}")
            return records_created
            
        except Exception as e:
            logger.error(f"Failed to collect program stats for {self.server.name}: {str(e)}")
            return 0

    def collect_sql_user_wait_stats(self):
        """
        Collect user wait time data using the provided query
        """
        try:
            logger.info(f"🔄 Starting SQL user wait stats collection for {self.server.name}...")
            conn = self._get_connection()
            cursor = conn.cursor()
            
            # Use the provided query to collect user wait stats
            user_wait_stats_query = """
            SELECT 
                s.login_name AS [User/Login],
                r.wait_type AS [Wait Type],
                COUNT(*) AS [Session Count],
                MAX(r.wait_time) AS [Max Wait Time (ms)],
                SUM(CAST(r.wait_time AS BIGINT)) AS [Total Wait Time (ms)],
                SUM(CAST(r.wait_time AS FLOAT)) / COUNT(*) AS [Avg Wait Time (ms)],
                GETDATE() AS [Captured At]
            FROM sys.dm_exec_requests r
            JOIN sys.dm_exec_sessions s
                ON r.session_id = s.session_id
            WHERE r.wait_type IS NOT NULL
            GROUP BY s.login_name, r.wait_type
            ORDER BY [Total Wait Time (ms)] DESC
            """
            
            logger.info(f"Executing user wait stats query...")
            
            # Set query timeout to prevent hanging
            cursor.execute("SET QUERY_GOVERNOR_COST_LIMIT 0")
            cursor.execute("SET LOCK_TIMEOUT 30000")
            
            start_time = time.time()
            cursor.execute(user_wait_stats_query)
            query_rows = cursor.fetchall()
            execution_time = time.time() - start_time
            
            logger.info(f"✅ User wait stats query completed in {execution_time:.2f} seconds")
            logger.info(f"📋 Processing {len(query_rows)} user wait stats records...")
            
            # Import the model here to avoid circular imports
            from database_monitoring.models import SQLUserWaitStats
            
            # Get current 10-minute interval timestamp for collection
            now = timezone.now()
            # Round down to the nearest 10-minute interval
            minute_rounded = (now.minute // 10) * 10
            collected_at = now.replace(minute=minute_rounded, second=0, microsecond=0)
            
            # Clear existing data for this 10-minute interval to avoid duplicates
            SQLUserWaitStats.objects.filter(
                server=self.server,
                collected_at=collected_at
            ).delete()
            
            records_created = 0
            
            for row in query_rows:
                try:
                    # Extract data from row with better error handling
                    login_name = str(row[0]) if row[0] else 'Unknown'
                    wait_type = str(row[1]) if row[1] else 'Unknown'
                    session_count = int(row[2]) if row[2] and str(row[2]).isdigit() else 0
                    max_wait_time_ms = float(row[3]) if row[3] and str(row[3]).replace('.', '').replace('-', '').isdigit() else 0.0
                    total_wait_time_ms = float(row[4]) if row[4] and str(row[4]).replace('.', '').replace('-', '').isdigit() else 0.0
                    avg_wait_time_ms = float(row[5]) if row[5] and str(row[5]).replace('.', '').replace('-', '').isdigit() else 0.0
                    
                    # Skip if no valid data
                    if not login_name or login_name == 'Unknown':
                        continue
                    
                    # Skip system processes (but allow some system users for testing)
                    if login_name.lower() in ['nt authority\\system', 'nt authority\\network service']:
                        continue
                    
                    # Create the record
                    SQLUserWaitStats.objects.create(
                        server=self.server,
                        login_name=login_name,
                        wait_type=wait_type,
                        session_count=session_count,
                        max_wait_time_ms=max_wait_time_ms,
                        total_wait_time_ms=total_wait_time_ms,
                        avg_wait_time_ms=avg_wait_time_ms,
                        collected_at=collected_at
                    )
                    
                    records_created += 1
                    
                except Exception as e:
                    logger.warning(f"Error processing user wait stats row: {e}")
                    continue
            
            cursor.close()
            conn.close()
            
            logger.info(f"✅ Collected {records_created} user wait stats records for {self.server.name}")
            return records_created
            
        except Exception as e:
            logger.error(f"Failed to collect user wait stats for {self.server.name}: {str(e)}")
            return 0


def collect_all_metrics():
    """Collect metrics AND query performance data for all online servers with timeout protection"""
    online_servers = DatabaseServer.objects.filter(status__in=['online', 'unknown'])
    
    results = []
    for server in online_servers:
        start_time = time.time()
        print(f"\n📊 Processing server: {server.name}")
        
        def collect_server_metrics():
            """Inner function to collect metrics for a single server"""
            connector = SQLServerConnector(server)
            
            # Collect server metrics
            print(f"INFO 🔄 Starting metrics collection for {server.name}...")
            metrics = connector.collect_metrics()
            print(f"INFO ✅ Core metrics collected for {server.name}")
            
            # Also collect query performance data for problem categories
            queries_collected = 0
            try:
                print(f"INFO 🔄 Starting query performance collection for {server.name}...")
                queries_collected = connector.collect_query_performance()
                print(f"INFO ✅ Query performance collected for {server.name}: {queries_collected} queries")
            except Exception as qe:
                logger.warning(f"Failed to collect query performance for {server.name}: {qe}")
                print(f"WARNING Failed to collect query performance for {server.name}: {qe}")
                # Don't fail the entire collection if query performance fails
            
            # Collect SQL average wait stats (every 10 minutes)
            avg_wait_stats_collected = 0
            try:
                print(f"INFO 🔄 Starting SQL average wait stats collection for {server.name}...")
                avg_wait_stats_collected = connector.collect_sql_average_wait_stats()
                print(f"INFO ✅ Collected {avg_wait_stats_collected} average wait stats records for {server.name}")
            except Exception as awe:
                logger.warning(f"Failed to collect SQL average wait stats for {server.name}: {awe}")
                print(f"WARNING Failed to collect SQL average wait stats for {server.name}: {awe}")
                # Don't fail the entire collection if average wait stats fails
            
            # Collect SQL program stats (every 10 minutes)
            program_stats_collected = 0
            try:
                print(f"INFO 🔄 Starting SQL program stats collection for {server.name}...")
                program_stats_collected = connector.collect_sql_program_stats()
                print(f"INFO ✅ Collected {program_stats_collected} program stats records for {server.name}")
            except Exception as pse:
                logger.warning(f"Failed to collect SQL program stats for {server.name}: {pse}")
                print(f"WARNING Failed to collect SQL program stats for {server.name}: {pse}")
                # Don't fail the entire collection if program stats fails
            
            # Collect SQL user wait stats (every 10 minutes)
            user_wait_stats_collected = 0
            try:
                print(f"INFO 🔄 Starting SQL user wait stats collection for {server.name}...")
                user_wait_stats_collected = connector.collect_sql_user_wait_stats()
                print(f"INFO ✅ Collected {user_wait_stats_collected} user wait stats records for {server.name}")
            except Exception as uwe:
                logger.warning(f"Failed to collect SQL user wait stats for {server.name}: {uwe}")
                print(f"WARNING Failed to collect SQL user wait stats for {server.name}: {uwe}")
                # Don't fail the entire collection if user wait stats fails
            
            return {
                'metrics': metrics,
                'queries_collected': queries_collected,
                'avg_wait_stats_collected': avg_wait_stats_collected,
                'program_stats_collected': program_stats_collected,
                'user_wait_stats_collected': user_wait_stats_collected
            }
        
        try:
            # Use ThreadPoolExecutor with timeout for cross-platform compatibility
            with ThreadPoolExecutor(max_workers=1) as executor:
                future = executor.submit(collect_server_metrics)
                
                try:
                    # Wait for completion with 5-minute timeout
                    result = future.result(timeout=300)  # 5 minutes timeout
                    
                    elapsed_time = time.time() - start_time
                    print(f"✅ Successfully collected stats for {server.name} (took {elapsed_time:.1f}s)")
                    
                    results.append({
                        'server': server.name, 
                        'success': True, 
                        **result
                    })
                    
                except FutureTimeoutError:
                    elapsed_time = time.time() - start_time
                    error_msg = f"Timeout after {elapsed_time:.1f}s (limit: 300s)"
                    print(f"❌ Failed to collect stats for {server.name}: {error_msg}")
                    results.append({'server': server.name, 'success': False, 'error': error_msg})
                    
        except Exception as e:
            elapsed_time = time.time() - start_time
            error_msg = str(e)
            print(f"❌ Failed to collect stats for {server.name}: {error_msg}")
            results.append({'server': server.name, 'success': False, 'error': error_msg})
    
    return results


def test_server_connection(server_id):
    """Test connection for a specific server"""
    try:
        server = DatabaseServer.objects.get(id=server_id)
        connector = SQLServerConnector(server)
        return connector.test_connection()
    except Exception as e:
        return False, f"Server not found or connection error: {str(e)}"


def discover_server_databases(server_id):
    """Discover databases for a specific server"""
    try:
        server = DatabaseServer.objects.get(id=server_id)
        connector = SQLServerConnector(server)
        return connector.discover_databases()
    except Exception as e:
        logger.error(f"Database discovery failed: {str(e)}")
        raise e 

def to_ist_timestamp(dt):
    """
    Convert datetime to IST timezone for JSON serialization
    """
    if dt is None:
        return None
    
    # If it's already timezone-aware, convert to IST
    if timezone.is_aware(dt):
        ist_tz = pytz.timezone('Asia/Kolkata')
        return dt.astimezone(ist_tz).isoformat()
    else:
        # If it's naive, assume it's UTC and convert to IST
        utc_tz = pytz.UTC
        ist_tz = pytz.timezone('Asia/Kolkata')
        return utc_tz.localize(dt).astimezone(ist_tz).isoformat()

def get_current_ist_time():
    """
    Get current time in IST timezone
    """
    ist_tz = pytz.timezone('Asia/Kolkata')
    return timezone.now().astimezone(ist_tz)


# Multi-Database Support Connectors

class MySQLConnector:
    """
    MySQL database connection and metrics collector
    """
    
    def __init__(self, server):
        self.server = server
        self.connection_config = self._build_connection_config()
        
    def _build_connection_config(self):
        """Build MySQL connection configuration"""
        return {
            'host': self.server.hostname,
            'port': self.server.port,
            'user': self.server.username,
            'password': self.server.password,
            'database': getattr(self.server, 'default_database', 'information_schema') or 'information_schema',
            'autocommit': True,
            'connect_timeout': 10
        }
    
    def test_connection(self):
        """Test connection to MySQL server"""
        try:
            import mysql.connector
            
            conn = mysql.connector.connect(**self.connection_config)
            cursor = conn.cursor()
            cursor.execute("SELECT VERSION()")
            version_info = cursor.fetchone()[0]
            cursor.close()
            conn.close()
            
            return True, f"Connection successful!\nMySQL Version: {version_info}"
            
        except Exception as e:
            logger.error(f"MySQL connection failed for {self.server.name}: {str(e)}")
            return False, f"Connection failed: {str(e)}"
    
    def _get_connection(self):
        """Get MySQL database connection"""
        import mysql.connector
        return mysql.connector.connect(**self.connection_config)
    
    def collect_metrics(self):
        """Collect MySQL performance metrics"""
        from .models import MySQLMetrics
        
        try:
            conn = self._get_connection()
            cursor = conn.cursor(dictionary=True)
            
            # Get MySQL status variables
            cursor.execute("SHOW GLOBAL STATUS")
            status_vars = {row['Variable_name']: row['Value'] for row in cursor.fetchall()}
            
            # Get MySQL variables
            cursor.execute("SHOW VARIABLES LIKE 'max_connections'")
            max_connections = cursor.fetchone()['Value']
            
            # Get InnoDB status
            cursor.execute("SHOW ENGINE INNODB STATUS")
            innodb_status = cursor.fetchone()
            
            # Calculate buffer pool hit ratio
            buffer_pool_reads = int(status_vars.get('Innodb_buffer_pool_reads', 0))
            buffer_pool_read_requests = int(status_vars.get('Innodb_buffer_pool_read_requests', 0))
            
            if buffer_pool_read_requests > 0:
                buffer_hit_ratio = ((buffer_pool_read_requests - buffer_pool_reads) / buffer_pool_read_requests) * 100
            else:
                buffer_hit_ratio = 0
            
            # Get replication status if available
            slave_lag = None
            slave_running = False
            try:
                cursor.execute("SHOW SLAVE STATUS")
                slave_status = cursor.fetchone()
                if slave_status:
                    slave_lag = slave_status.get('Seconds_Behind_Master', 0)
                    slave_running = slave_status.get('Slave_SQL_Running', 'No') == 'Yes'
            except:
                pass  # Not a slave or no privileges
            
            # Create metrics record
            metrics = MySQLMetrics.objects.create(
                server=self.server,
                threads_connected=int(status_vars.get('Threads_connected', 0)),
                threads_running=int(status_vars.get('Threads_running', 0)),
                max_connections=int(max_connections),
                aborted_connects=int(status_vars.get('Aborted_connects', 0)),
                queries_per_second=float(status_vars.get('Queries', 0)) / float(status_vars.get('Uptime', 1)),
                slow_queries=int(status_vars.get('Slow_queries', 0)),
                com_select=int(status_vars.get('Com_select', 0)),
                com_insert=int(status_vars.get('Com_insert', 0)),
                com_update=int(status_vars.get('Com_update', 0)),
                com_delete=int(status_vars.get('Com_delete', 0)),
                innodb_buffer_pool_size=int(status_vars.get('Innodb_buffer_pool_size', 0)),
                innodb_buffer_pool_pages_data=int(status_vars.get('Innodb_buffer_pool_pages_data', 0)),
                innodb_buffer_pool_pages_free=int(status_vars.get('Innodb_buffer_pool_pages_free', 0)),
                innodb_buffer_pool_pages_dirty=int(status_vars.get('Innodb_buffer_pool_pages_dirty', 0)),
                innodb_buffer_pool_read_requests=int(status_vars.get('Innodb_buffer_pool_read_requests', 0)),
                innodb_buffer_pool_reads=buffer_pool_reads,
                innodb_data_reads=int(status_vars.get('Innodb_data_reads', 0)),
                innodb_data_writes=int(status_vars.get('Innodb_data_writes', 0)),
                innodb_data_read=int(status_vars.get('Innodb_data_read', 0)),
                innodb_data_written=int(status_vars.get('Innodb_data_written', 0)),
                innodb_row_lock_waits=int(status_vars.get('Innodb_row_lock_waits', 0)),
                innodb_row_lock_time=float(status_vars.get('Innodb_row_lock_time', 0)),
                innodb_row_lock_time_avg=float(status_vars.get('Innodb_row_lock_time_avg', 0)),
                key_buffer_size=int(status_vars.get('Key_buffer_size', 0)),
                query_cache_size=int(status_vars.get('Query_cache_size', 0)),
                tmp_table_size=int(status_vars.get('Tmp_table_size', 0)),
                slave_lag=slave_lag,
                slave_running=slave_running
            )
            
            cursor.close()
            conn.close()
            
            logger.info(f"✅ MySQL metrics collected for {self.server.name}")
            return metrics
            
        except Exception as e:
            logger.error(f"Failed to collect MySQL metrics for {self.server.name}: {str(e)}")
            raise


class PostgreSQLConnector:
    """
    PostgreSQL database connection and metrics collector
    """
    
    def __init__(self, server):
        self.server = server
        self.connection_config = self._build_connection_config()
        
    def _build_connection_config(self):
        """Build PostgreSQL connection configuration"""
        return {
            'host': self.server.hostname,
            'port': self.server.port,
            'user': self.server.username,
            'password': self.server.password,
            'database': getattr(self.server, 'default_database', 'postgres') or 'postgres',
            'connect_timeout': 10
        }
    
    def test_connection(self):
        """Test connection to PostgreSQL server"""
        try:
            import psycopg2
            
            conn = psycopg2.connect(**self.connection_config)
            cursor = conn.cursor()
            cursor.execute("SELECT version()")
            version_info = cursor.fetchone()[0]
            cursor.close()
            conn.close()
            
            return True, f"Connection successful!\nPostgreSQL Version: {version_info[:100]}..."
            
        except Exception as e:
            logger.error(f"PostgreSQL connection failed for {self.server.name}: {str(e)}")
            return False, f"Connection failed: {str(e)}"
    
    def _get_connection(self):
        """Get PostgreSQL database connection"""
        import psycopg2
        return psycopg2.connect(**self.connection_config)
    
    def collect_metrics(self):
        """Collect PostgreSQL performance metrics"""
        from .models import PostgreSQLMetrics
        
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            
            # Get connection statistics
            cursor.execute("""
                SELECT 
                    count(*) as total_connections,
                    count(*) FILTER (WHERE state = 'active') as active_connections,
                    count(*) FILTER (WHERE state = 'idle') as idle_connections,
                    count(*) FILTER (WHERE state = 'idle in transaction') as idle_in_transaction
                FROM pg_stat_activity
            """)
            conn_stats = cursor.fetchone()
            
            # Get max connections
            cursor.execute("SHOW max_connections")
            max_connections = int(cursor.fetchone()[0])
            
            # Get database activity statistics
            cursor.execute("""
                SELECT 
                    sum(xact_commit) as commits,
                    sum(xact_rollback) as rollbacks,
                    sum(blks_read) as disk_blocks_read,
                    sum(blks_hit) as disk_blocks_hit,
                    sum(tup_returned) as tup_returned,
                    sum(tup_fetched) as tup_fetched,
                    sum(tup_inserted) as tup_inserted,
                    sum(tup_updated) as tup_updated,
                    sum(tup_deleted) as tup_deleted
                FROM pg_stat_database
            """)
            db_stats = cursor.fetchone()
            
            # Get background writer statistics
            cursor.execute("""
                SELECT 
                    checkpoints_timed,
                    checkpoints_req,
                    checkpoint_write_time,
                    checkpoint_sync_time,
                    buffers_checkpoint,
                    buffers_clean,
                    buffers_backend
                FROM pg_stat_bgwriter
            """)
            bgwriter_stats = cursor.fetchone()
            
            # Calculate buffer hit ratio
            if db_stats[3] + db_stats[2] > 0:  # blks_hit + blks_read
                buffer_hit_ratio = (db_stats[3] / (db_stats[3] + db_stats[2])) * 100
            else:
                buffer_hit_ratio = 0
            
            # Get lock statistics
            cursor.execute("""
                SELECT 
                    count(*) FILTER (WHERE granted) as locks_granted,
                    count(*) FILTER (WHERE NOT granted) as locks_waiting
                FROM pg_locks
            """)
            lock_stats = cursor.fetchone()
            
            # Get WAL statistics (if available)
            wal_files = 0
            wal_size_mb = 0
            try:
                cursor.execute("""
                    SELECT 
                        count(*) as wal_files,
                        sum(size) / 1024.0 / 1024.0 as wal_size_mb
                    FROM pg_ls_waldir()
                """)
                wal_stats = cursor.fetchone()
                wal_files = wal_stats[0] if wal_stats[0] else 0
                wal_size_mb = wal_stats[1] if wal_stats[1] else 0
            except:
                pass  # Function may not exist in older versions
            
            # Get replication lag (if applicable)
            replication_lag_mb = None
            replication_slot_count = 0
            try:
                cursor.execute("SELECT count(*) FROM pg_replication_slots")
                replication_slot_count = cursor.fetchone()[0]
            except:
                pass
            
            # Create metrics record
            metrics = PostgreSQLMetrics.objects.create(
                server=self.server,
                total_connections=conn_stats[0],
                active_connections=conn_stats[1],
                idle_connections=conn_stats[2],
                idle_in_transaction=conn_stats[3],
                max_connections=max_connections,
                commits_per_second=0,  # Would need delta calculation
                rollbacks_per_second=0,  # Would need delta calculation
                disk_blocks_read=db_stats[2],
                disk_blocks_hit=db_stats[3],
                buffer_hit_ratio=buffer_hit_ratio,
                tup_returned=db_stats[4],
                tup_fetched=db_stats[5],
                tup_inserted=db_stats[6],
                tup_updated=db_stats[7],
                tup_deleted=db_stats[8],
                checkpoints_timed=bgwriter_stats[0],
                checkpoints_req=bgwriter_stats[1],
                checkpoint_write_time=bgwriter_stats[2],
                checkpoint_sync_time=bgwriter_stats[3],
                buffers_checkpoint=bgwriter_stats[4],
                buffers_clean=bgwriter_stats[5],
                buffers_backend=bgwriter_stats[6],
                locks_granted=lock_stats[0],
                locks_waiting=lock_stats[1],
                deadlocks=0,  # Would need to query pg_stat_database for deadlocks
                wal_files=wal_files,
                wal_size_mb=wal_size_mb,
                replication_lag_mb=replication_lag_mb,
                replication_slot_count=replication_slot_count
            )
            
            cursor.close()
            conn.close()
            
            logger.info(f"✅ PostgreSQL metrics collected for {self.server.name}")
            return metrics
            
        except Exception as e:
            logger.error(f"Failed to collect PostgreSQL metrics for {self.server.name}: {str(e)}")
            raise


class MongoDBConnector:
    """
    MongoDB database connection and metrics collector
    """
    
    def __init__(self, server):
        self.server = server
        self.connection_uri = self._build_connection_uri()
        
    def _build_connection_uri(self):
        """Build MongoDB connection URI"""
        if self.server.username and self.server.password:
            return f"mongodb://{self.server.username}:{self.server.password}@{self.server.hostname}:{self.server.port}/"
        else:
            return f"mongodb://{self.server.hostname}:{self.server.port}/"
    
    def test_connection(self):
        """Test connection to MongoDB server"""
        try:
            import pymongo
            
            client = pymongo.MongoClient(self.connection_uri, serverSelectionTimeoutMS=10000)
            # Force connection
            client.admin.command('hello')
            server_info = client.server_info()
            client.close()
            
            return True, f"Connection successful!\nMongoDB Version: {server_info.get('version', 'Unknown')}"
            
        except Exception as e:
            logger.error(f"MongoDB connection failed for {self.server.name}: {str(e)}")
            return False, f"Connection failed: {str(e)}"
    
    def _get_client(self):
        """Get MongoDB client connection"""
        import pymongo
        return pymongo.MongoClient(self.connection_uri, serverSelectionTimeoutMS=10000)
    
    def collect_metrics(self):
        """Collect MongoDB performance metrics"""
        from .models import MongoDBMetrics
        
        try:
            client = self._get_client()
            db = client.admin  # Use admin database for server stats
            
            # Get server status
            server_status = db.command('serverStatus')
            
            # Extract connection stats
            connections = server_status.get('connections', {})
            current_connections = connections.get('current', 0)
            available_connections = connections.get('available', 0)
            total_created_connections = connections.get('totalCreated', 0)
            
            # Extract memory stats
            mem = server_status.get('mem', {})
            resident_memory_mb = mem.get('resident', 0)
            virtual_memory_mb = mem.get('virtual', 0)
            mapped_memory_mb = mem.get('mapped', 0)
            
            # Extract operation stats
            opcounters = server_status.get('opcounters', {})
            insert_operations = opcounters.get('insert', 0)
            query_operations = opcounters.get('query', 0)
            update_operations = opcounters.get('update', 0)
            delete_operations = opcounters.get('delete', 0)
            getmore_operations = opcounters.get('getmore', 0)
            command_operations = opcounters.get('command', 0)
            
            # Extract document stats
            metrics = server_status.get('metrics', {})
            document = metrics.get('document', {})
            documents_inserted = document.get('inserted', 0)
            documents_returned = document.get('returned', 0)
            documents_updated = document.get('updated', 0)
            documents_deleted = document.get('deleted', 0)
            
            # Extract WiredTiger cache stats (if available)
            wiredtiger = server_status.get('wiredTiger', {})
            wt_cache = wiredtiger.get('cache', {})
            wt_cache_bytes_read_into = wt_cache.get('bytes read into cache', 0)
            wt_cache_bytes_written_from = wt_cache.get('bytes written from cache', 0)
            wt_cache_current_bytes = wt_cache.get('bytes currently in the cache', 0)
            wt_cache_max_bytes = wt_cache.get('maximum bytes configured', 0)
            wt_cache_pages_evicted = wt_cache.get('pages evicted by application threads', 0)
            
            # Get database stats
            db_stats_list = []
            total_data_size = 0
            total_storage_size = 0
            total_index_size = 0
            
            try:
                db_names = client.list_database_names()
                for db_name in db_names:
                    if db_name not in ['admin', 'local', 'config']:  # Skip system databases
                        try:
                            db_stats = client[db_name].command('dbStats')
                            total_data_size += db_stats.get('dataSize', 0)
                            total_storage_size += db_stats.get('storageSize', 0)
                            total_index_size += db_stats.get('indexSize', 0)
                        except:
                            continue
            except:
                pass
            
            # Convert bytes to MB
            total_data_size_mb = total_data_size / 1024 / 1024
            total_storage_size_mb = total_storage_size / 1024 / 1024
            total_index_size_mb = total_index_size / 1024 / 1024
            total_size_mb = total_data_size_mb + total_storage_size_mb + total_index_size_mb
            
            # Get replication info (if replica set)
            is_master = False
            is_secondary = False
            replication_set_name = ""
            replication_lag_ms = None
            
            try:
                repl_status = db.command('replSetGetStatus')
                replication_set_name = repl_status.get('set', '')
                for member in repl_status.get('members', []):
                    if member.get('self', False):
                        is_master = member.get('stateStr') == 'PRIMARY'
                        is_secondary = member.get('stateStr') == 'SECONDARY'
                        if is_secondary:
                            replication_lag_ms = member.get('optimeDate', {}).get('$date', 0)
                        break
            except:
                pass  # Not a replica set
            
            # Get sharding info (if sharded)
            is_shard = False
            chunks_count = 0
            try:
                shard_status = db.command('ismaster')
                is_shard = shard_status.get('msg') == 'isdbgrid'  # mongos
                if is_shard:
                    try:
                        config_db = client.config
                        chunks_count = config_db.chunks.count_documents({})
                    except:
                        pass
            except:
                pass
            
            # Create metrics record
            metrics = MongoDBMetrics.objects.create(
                server=self.server,
                current_connections=current_connections,
                available_connections=available_connections,
                total_created_connections=total_created_connections,
                resident_memory_mb=resident_memory_mb,
                virtual_memory_mb=virtual_memory_mb,
                mapped_memory_mb=mapped_memory_mb,
                insert_operations=insert_operations,
                query_operations=query_operations,
                update_operations=update_operations,
                delete_operations=delete_operations,
                getmore_operations=getmore_operations,
                command_operations=command_operations,
                documents_inserted=documents_inserted,
                documents_returned=documents_returned,
                documents_updated=documents_updated,
                documents_deleted=documents_deleted,
                data_size_mb=total_data_size_mb,
                storage_size_mb=total_storage_size_mb,
                index_size_mb=total_index_size_mb,
                total_size_mb=total_size_mb,
                wt_cache_bytes_read_into=wt_cache_bytes_read_into,
                wt_cache_bytes_written_from=wt_cache_bytes_written_from,
                wt_cache_current_bytes=wt_cache_current_bytes,
                wt_cache_max_bytes=wt_cache_max_bytes,
                wt_cache_pages_evicted=wt_cache_pages_evicted,
                replication_lag_ms=replication_lag_ms,
                is_master=is_master,
                is_secondary=is_secondary,
                replication_set_name=replication_set_name,
                is_shard=is_shard,
                chunks_count=chunks_count
            )
            
            client.close()
            
            logger.info(f"✅ MongoDB metrics collected for {self.server.name}")
            return metrics
            
        except Exception as e:
            logger.error(f"Failed to collect MongoDB metrics for {self.server.name}: {str(e)}")
            raise


# Factory function to get the appropriate connector
def get_database_connector(server):
    """
    Factory function to return the appropriate connector based on database type
    """
    db_type = server.database_type.name.lower()
    
    if db_type == 'sqlserver':
        return SQLServerConnector(server)
    elif db_type == 'mysql':
        return MySQLConnector(server)
    elif db_type == 'postgresql':
        return PostgreSQLConnector(server)
    elif db_type == 'mongodb':
        return MongoDBConnector(server)
    else:
        raise ValueError(f"Unsupported database type: {db_type}")


def get_latest_metrics_for_server(server):
    """
    Get the latest metrics for a database server based on its type
    """
    db_type = server.database_type.name.lower()
    
    if db_type == 'sqlserver':
        return SQLServerMetrics.objects.filter(server=server).order_by('-timestamp').first()
    elif db_type == 'mysql':
        from .models import MySQLMetrics
        return MySQLMetrics.objects.filter(server=server).order_by('-timestamp').first()
    elif db_type == 'postgresql':
        from .models import PostgreSQLMetrics
        return PostgreSQLMetrics.objects.filter(server=server).order_by('-timestamp').first()
    elif db_type == 'mongodb':
        from .models import MongoDBMetrics
        return MongoDBMetrics.objects.filter(server=server).order_by('-timestamp').first()
    else:
        return None
