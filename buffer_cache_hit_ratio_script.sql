-- ===============================================
-- SQL Server Buffer Cache Hit Ratio Monitoring
-- ===============================================
-- This script provides comprehensive Buffer Cache Hit Ratio analysis
-- Buffer Cache Hit Ratio should ideally be above 90% for good performance

-- 1. Current Buffer Cache Hit Ratio
SELECT 
    'Buffer Cache Hit Ratio' AS Metric,
    CAST(
        (CAST(cntr_value AS FLOAT) / 
         (SELECT cntr_value 
          FROM sys.dm_os_performance_counters 
          WHERE counter_name = 'Buffer cache hit ratio base'
          AND object_name LIKE '%Buffer Manager%')) * 100 
        AS DECIMAL(10,2)
    ) AS Hit_Ratio_Percent,
    CASE 
        WHEN (CAST(cntr_value AS FLOAT) / 
              (SELECT cntr_value 
               FROM sys.dm_os_performance_counters 
               WHERE counter_name = 'Buffer cache hit ratio base'
               AND object_name LIKE '%Buffer Manager%')) * 100 >= 95 THEN 'Excellent'
        WHEN (CAST(cntr_value AS FLOAT) / 
              (SELECT cntr_value 
               FROM sys.dm_os_performance_counters 
               WHERE counter_name = 'Buffer cache hit ratio base'
               AND object_name LIKE '%Buffer Manager%')) * 100 >= 90 THEN 'Good'
        WHEN (CAST(cntr_value AS FLOAT) / 
              (SELECT cntr_value 
               FROM sys.dm_os_performance_counters 
               WHERE counter_name = 'Buffer cache hit ratio base'
               AND object_name LIKE '%Buffer Manager%')) * 100 >= 80 THEN 'Fair'
        ELSE 'Poor - Needs Attention'
    END AS Performance_Status,
    GETDATE() AS Capture_Time
FROM sys.dm_os_performance_counters 
WHERE counter_name = 'Buffer cache hit ratio'
AND object_name LIKE '%Buffer Manager%';

-- 2. Buffer Pool Usage Details
SELECT 
    'Buffer Pool Size (MB)' AS Metric,
    CAST((cntr_value * 8.0) / 1024 AS DECIMAL(10,2)) AS Value_MB
FROM sys.dm_os_performance_counters
WHERE counter_name = 'Database pages'
AND object_name LIKE '%Buffer Manager%'

UNION ALL

SELECT 
    'Page Life Expectancy (seconds)' AS Metric,
    cntr_value AS Value_MB
FROM sys.dm_os_performance_counters
WHERE counter_name = 'Page life expectancy'
AND object_name LIKE '%Buffer Manager%'

UNION ALL

SELECT 
    'Free List Stalls/sec' AS Metric,
    cntr_value AS Value_MB
FROM sys.dm_os_performance_counters
WHERE counter_name = 'Free list stalls/sec'
AND object_name LIKE '%Buffer Manager%'

UNION ALL

SELECT 
    'Lazy Writes/sec' AS Metric,
    cntr_value AS Value_MB
FROM sys.dm_os_performance_counters
WHERE counter_name = 'Lazy writes/sec'
AND object_name LIKE '%Buffer Manager%'

UNION ALL

SELECT 
    'Page Reads/sec' AS Metric,
    cntr_value AS Value_MB
FROM sys.dm_os_performance_counters
WHERE counter_name = 'Page reads/sec'
AND object_name LIKE '%Buffer Manager%'

UNION ALL

SELECT 
    'Page Writes/sec' AS Metric,
    cntr_value AS Value_MB
FROM sys.dm_os_performance_counters
WHERE counter_name = 'Page writes/sec'
AND object_name LIKE '%Buffer Manager%';

-- 3. Buffer Pool Distribution by Database
SELECT 
    DB_NAME(database_id) AS Database_Name,
    COUNT(*) * 8.0 / 1024 AS Buffer_Pool_MB,
    COUNT(*) * 100.0 / (SELECT COUNT(*) FROM sys.dm_os_buffer_descriptors) AS Percent_of_Buffer,
    COUNT(*) AS Page_Count
FROM sys.dm_os_buffer_descriptors
WHERE database_id > 0
GROUP BY database_id
ORDER BY Buffer_Pool_MB DESC;

-- 4. Buffer Pool Status by Database and Object Type
SELECT 
    DB_NAME(bd.database_id) AS Database_Name,
    OBJECT_SCHEMA_NAME(p.object_id, bd.database_id) AS Schema_Name,
    OBJECT_NAME(p.object_id, bd.database_id) AS Object_Name,
    p.index_id,
    i.name AS Index_Name,
    i.type_desc AS Index_Type,
    COUNT(*) AS Page_Count,
    COUNT(*) * 8.0 / 1024 AS Size_MB,
    COUNT(*) * 100.0 / (SELECT COUNT(*) FROM sys.dm_os_buffer_descriptors WHERE database_id = bd.database_id) AS Percent_of_DB_Buffer
FROM sys.dm_os_buffer_descriptors bd
    INNER JOIN sys.allocation_units au ON bd.allocation_unit_id = au.allocation_unit_id
    INNER JOIN sys.partitions p ON au.container_id = p.hobt_id
    LEFT JOIN sys.indexes i ON p.object_id = i.object_id AND p.index_id = i.index_id
WHERE bd.database_id = DB_ID()  -- Current database only
    AND p.object_id > 100  -- Exclude system objects
GROUP BY bd.database_id, p.object_id, p.index_id, i.name, i.type_desc
HAVING COUNT(*) > 10  -- Only show objects with more than 10 pages in buffer
ORDER BY Page_Count DESC;

-- 5. Memory Pressure Indicators
SELECT 
    'Memory Grants Pending' AS Metric,
    cntr_value AS Current_Value,
    CASE 
        WHEN cntr_value = 0 THEN 'Good'
        WHEN cntr_value <= 5 THEN 'Monitor'
        ELSE 'Memory Pressure - Investigate'
    END AS Status
FROM sys.dm_os_performance_counters
WHERE counter_name = 'Memory Grants Pending'
AND object_name LIKE '%Memory Manager%'

UNION ALL

SELECT 
    'Target Server Memory (MB)' AS Metric,
    cntr_value / 1024 AS Current_Value,
    'Target Memory' AS Status
FROM sys.dm_os_performance_counters
WHERE counter_name = 'Target Server Memory (KB)'
AND object_name LIKE '%Memory Manager%'

UNION ALL

SELECT 
    'Total Server Memory (MB)' AS Metric,
    cntr_value / 1024 AS Current_Value,
    'Current Memory' AS Status
FROM sys.dm_os_performance_counters
WHERE counter_name = 'Total Server Memory (KB)'
AND object_name LIKE '%Memory Manager%';

-- 6. Historical Buffer Cache Performance (if Query Store is enabled)
SELECT 
    CAST(runtime_stats_interval_id AS VARCHAR(10)) + ' - ' + 
    FORMAT(start_time, 'yyyy-MM-dd HH:mm') + ' to ' + 
    FORMAT(end_time, 'HH:mm') AS Time_Interval,
    
    -- Calculate approximate buffer hit ratio based on logical vs physical reads
    CASE 
        WHEN SUM(rs.avg_physical_io_reads) > 0 THEN
            CAST((1 - (SUM(rs.avg_physical_io_reads) / NULLIF(SUM(rs.avg_logical_io_reads), 0))) * 100 AS DECIMAL(5,2))
        ELSE 99.99
    END AS Estimated_Buffer_Hit_Ratio,
    
    SUM(rs.avg_logical_io_reads) AS Avg_Logical_Reads,
    SUM(rs.avg_physical_io_reads) AS Avg_Physical_Reads,
    COUNT(DISTINCT rs.query_id) AS Query_Count
    
FROM sys.query_store_runtime_stats rs
    INNER JOIN sys.query_store_runtime_stats_interval rsi 
        ON rs.runtime_stats_interval_id = rsi.runtime_stats_interval_id
WHERE rsi.start_time >= DATEADD(hour, -24, GETDATE())  -- Last 24 hours
GROUP BY rs.runtime_stats_interval_id, rsi.start_time, rsi.end_time
ORDER BY rsi.start_time DESC;

-- 7. Top Queries Causing Buffer Pool Pressure
WITH BufferConsumers AS (
    SELECT TOP 20
        t.text AS Query_Text,
        qs.execution_count,
        qs.total_logical_reads,
        qs.total_physical_reads,
        qs.avg_logical_reads,
        qs.avg_physical_reads,
        CASE 
            WHEN qs.total_logical_reads > 0 THEN
                CAST((1 - (CAST(qs.total_physical_reads AS FLOAT) / qs.total_logical_reads)) * 100 AS DECIMAL(5,2))
            ELSE 99.99
        END AS Query_Buffer_Hit_Ratio,
        qs.creation_time,
        qs.last_execution_time
    FROM sys.dm_exec_query_stats qs
        CROSS APPLY sys.dm_exec_sql_text(qs.sql_handle) t
    WHERE qs.total_logical_reads > 1000  -- Only queries with significant I/O
    ORDER BY qs.total_physical_reads DESC
)
SELECT 
    LEFT(Query_Text, 100) + '...' AS Query_Preview,
    execution_count,
    total_logical_reads,
    total_physical_reads,
    avg_logical_reads,
    avg_physical_reads,
    Query_Buffer_Hit_Ratio,
    CASE 
        WHEN Query_Buffer_Hit_Ratio >= 95 THEN 'Good'
        WHEN Query_Buffer_Hit_Ratio >= 90 THEN 'Fair'
        ELSE 'Poor - Review Query'
    END AS Query_Performance,
    last_execution_time
FROM BufferConsumers
ORDER BY total_physical_reads DESC;

-- 8. Buffer Pool Clean/Dirty Page Analysis
SELECT 
    'Total Pages in Buffer Pool' AS Metric,
    COUNT(*) AS Page_Count,
    COUNT(*) * 8.0 / 1024 AS Size_MB
FROM sys.dm_os_buffer_descriptors

UNION ALL

SELECT 
    'Clean Pages' AS Metric,
    COUNT(*) AS Page_Count,
    COUNT(*) * 8.0 / 1024 AS Size_MB
FROM sys.dm_os_buffer_descriptors
WHERE is_modified = 0

UNION ALL

SELECT 
    'Dirty Pages' AS Metric,
    COUNT(*) AS Page_Count,
    COUNT(*) * 8.0 / 1024 AS Size_MB
FROM sys.dm_os_buffer_descriptors
WHERE is_modified = 1;

-- 9. Recommendations Based on Buffer Cache Hit Ratio
WITH BufferCacheRatio AS (
    SELECT 
        CAST(
            (CAST(cntr_value AS FLOAT) / 
             (SELECT cntr_value 
              FROM sys.dm_os_performance_counters 
              WHERE counter_name = 'Buffer cache hit ratio base'
              AND object_name LIKE '%Buffer Manager%')) * 100 
            AS DECIMAL(10,2)
        ) AS Hit_Ratio
    FROM sys.dm_os_performance_counters 
    WHERE counter_name = 'Buffer cache hit ratio'
    AND object_name LIKE '%Buffer Manager%'
)
SELECT 
    Hit_Ratio AS Current_Buffer_Cache_Hit_Ratio,
    CASE 
        WHEN Hit_Ratio >= 95 THEN 'Excellent performance. Buffer pool is well-sized.'
        WHEN Hit_Ratio >= 90 THEN 'Good performance. Monitor for trends.'
        WHEN Hit_Ratio >= 80 THEN 'Fair performance. Consider adding memory or optimizing queries.'
        WHEN Hit_Ratio >= 70 THEN 'Poor performance. Immediate attention needed - add memory and optimize queries.'
        ELSE 'Critical performance issue. Urgent memory upgrade and query optimization required.'
    END AS Recommendations,
    CASE 
        WHEN Hit_Ratio < 90 THEN 'Check: 1) Available memory, 2) Query efficiency, 3) Index usage, 4) Memory configuration'
        ELSE 'System is performing well from buffer cache perspective'
    END AS Action_Items
FROM BufferCacheRatio;

-- 10. Buffer Pool Wait Statistics
SELECT 
    wait_type,
    waiting_tasks_count,
    wait_time_ms,
    max_wait_time_ms,
    signal_wait_time_ms,
    wait_time_ms - signal_wait_time_ms AS resource_wait_time_ms,
    CAST(wait_time_ms * 100.0 / SUM(wait_time_ms) OVER() AS DECIMAL(5,2)) AS pct_total_waits
FROM sys.dm_os_wait_stats
WHERE wait_type IN (
    'PAGEIOLATCH_SH',    -- Page I/O latch waits (shared)
    'PAGEIOLATCH_EX',    -- Page I/O latch waits (exclusive)
    'PAGEIOLATCH_UP',    -- Page I/O latch waits (update)
    'WRITELOG',          -- Log write waits
    'LOGMGR_QUEUE',      -- Log manager waits
    'ASYNC_IO_COMPLETION', -- Async I/O completion waits
    'IO_COMPLETION',     -- I/O completion waits
    'RESOURCE_SEMAPHORE' -- Memory grant waits
)
AND wait_time_ms > 0
ORDER BY wait_time_ms DESC;

PRINT '==============================================='
PRINT 'Buffer Cache Hit Ratio Analysis Complete'
PRINT '==============================================='
PRINT 'Key Metrics to Monitor:'
PRINT '- Buffer Cache Hit Ratio should be > 90%'
PRINT '- Page Life Expectancy should be > 300 seconds'
PRINT '- Free List Stalls should be minimal'
PRINT '- Memory Grants Pending should be 0'
PRINT 'If ratios are low, consider:'
PRINT '1. Adding more memory to the server'
PRINT '2. Optimizing poorly performing queries'
PRINT '3. Adding missing indexes'
PRINT '4. Reviewing SQL Server memory configuration' 