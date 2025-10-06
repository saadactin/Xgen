-- =====================================================
-- Top SQL Statements by Total Wait Time Script
-- =====================================================
-- This script generates the data shown in the ActMon dashboard
-- "Top SQL Statements by Total Wait Time" chart

-- Core query to collect SQL statement statistics with wait time analysis
WITH query_stats AS (
    SELECT 
        -- Normalize query hash to positive integer for consistent identification
        query_hash_normalized = 
            CASE 
                WHEN (CONVERT(BIGINT, qs.query_hash) % 4294967296) < 0 
                    THEN (CONVERT(BIGINT, qs.query_hash) % 4294967296) + 4294967296 
                ELSE (CONVERT(BIGINT, qs.query_hash) % 4294967296)
            END,
        qs.execution_count,
        qs.total_worker_time,
        qs.total_logical_reads,
        qs.total_elapsed_time,
        
        -- Extract the actual query text from the SQL handle
        SUBSTRING(qt.text, (qs.statement_start_offset/2)+1,
            ((CASE qs.statement_end_offset  
                WHEN -1 THEN DATALENGTH(qt.text)
                ELSE qs.statement_end_offset END
            - qs.statement_start_offset)/2)+1) AS query_text,
            
        -- Get current wait information if query is actively running
        r.wait_type,
        r.wait_time AS current_wait_time_ms
    FROM 
        sys.dm_exec_query_stats qs
    CROSS APPLY 
        sys.dm_exec_sql_text(qs.sql_handle) AS qt
    LEFT JOIN 
        sys.dm_exec_requests r 
        ON qs.plan_handle = r.plan_handle
)

-- Aggregate statistics by SQL hash
, agg AS (
    SELECT 
        query_hash_normalized AS sql_hash,
        COUNT(*) AS query_count,
        SUM(execution_count) AS total_executions,
        SUM(total_worker_time) AS total_cpu_time,
        SUM(total_worker_time * 1.0) / NULLIF(SUM(execution_count), 0) AS avg_cpu_time,
        SUM(total_logical_reads) AS total_logical_reads,
        SUM(total_logical_reads * 1.0) / NULLIF(SUM(execution_count), 0) AS avg_logical_reads,
        SUM(total_elapsed_time) AS total_elapsed_time_ms,
        
        -- Calculate average elapsed time in seconds (this is the main metric for the chart)
        SUM(total_elapsed_time * 1.0) / NULLIF(SUM(execution_count), 0) / 1000.0 AS avg_elapsed_time_sec,
        
        MIN(query_text) AS sample_query_text,
        MAX(wait_type) AS current_wait_type,
        MAX(current_wait_time_ms) / 1000.0 AS current_wait_time_sec
    FROM query_stats
    GROUP BY query_hash_normalized
)

-- Calculate total elapsed time for percentage calculations
, total_elapsed AS (
    SELECT SUM(total_elapsed_time_ms) AS grand_total_elapsed_time_ms FROM agg
)

-- Final result set
SELECT 
    a.sql_hash AS [SQL Hash],
    a.avg_elapsed_time_sec AS [Average Elapsed Time (sec)],
    a.total_executions AS [Execution Count],
    a.sample_query_text AS [Query Text],
    a.current_wait_type AS [Current Wait Type],
    a.current_wait_time_sec AS [Current Wait Time (sec)],
    a.total_elapsed_time_ms AS [Total Elapsed Time (ms)],
    
    -- Calculate percentage of total database elapsed time
    ROUND((a.total_elapsed_time_ms * 100.0) / NULLIF(t.grand_total_elapsed_time_ms, 0), 2) AS [% of Total Time],
    
    -- Additional performance metrics
    a.avg_cpu_time AS [Average CPU Time (ms)],
    a.avg_logical_reads AS [Average Logical Reads],
    a.query_count AS [Query Plan Count],
    
    GETDATE() AS [Report Generated At]
FROM 
    agg a
CROSS JOIN 
    total_elapsed t
ORDER BY 
    a.total_cpu_time DESC;

-- =====================================================
-- Enhanced Query with Comprehensive Wait Time Analysis
-- =====================================================
-- This version includes more detailed wait time statistics
-- and session information (used by ActMon for advanced analytics)

WITH query_stats AS (
    SELECT 
        query_hash_normalized = 
            ABS(CONVERT(BIGINT, qs.query_hash) % 4294967296),
        qs.execution_count,
        qs.total_worker_time,
        qs.total_logical_reads,
        qs.total_elapsed_time,
        
        -- Calculate wait time (elapsed - CPU time)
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
        
        -- Enhanced wait and session information
        r.wait_type,
        r.wait_time AS current_wait_time_ms,
        r.session_id,
        r.status
    FROM sys.dm_exec_query_stats qs
    CROSS APPLY sys.dm_exec_sql_text(qs.sql_handle) AS qt
    LEFT JOIN sys.dm_exec_requests r 
        ON qs.plan_handle = r.plan_handle
),

-- Comprehensive aggregation with wait time analysis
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
        
        -- Wait time calculations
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

-- Calculate totals for percentage calculations
total_wait AS (
    SELECT SUM(total_wait_time_ms) AS grand_total_wait_time_ms FROM agg
),
total_elapsed AS (
    SELECT SUM(total_elapsed_time_ms) AS grand_total_elapsed_time_ms FROM agg
)

-- Final comprehensive result set
SELECT 
    a.sql_hash AS [SQL Hash],
    a.query_count AS [Query Count],
    a.total_executions AS [Execution Count],
    a.total_cpu_time AS [Total CPU Time (ms)],
    a.avg_cpu_time AS [Avg CPU Time (ms)],
    a.total_logical_reads AS [Total Logical Reads],
    a.avg_logical_reads AS [Avg Logical Reads],
    a.current_wait_type AS [Current Wait Type],
    a.current_wait_time_sec AS [Current Running Wait Time (Sec)],
    a.session_id AS [Session ID],
    a.session_status AS [Session Status],
    
    -- Wait time metrics (primary chart data)
    a.total_wait_time_ms / 1000.0 AS [Wait Time in Sec],
    a.total_wait_time_ms AS [Total Wait Time for Period (ms)],
    ROUND((a.total_wait_time_ms * 100.0) / NULLIF(w.grand_total_wait_time_ms, 0), 2) AS [% of Total Wait Time],
    a.avg_wait_time_sec AS [Average Wait Time (sec)],
    
    -- Elapsed time metrics
    a.total_elapsed_time_ms AS [Total Response Time for Period (ms)],
    ROUND((a.total_elapsed_time_ms * 100.0) / NULLIF(t.grand_total_elapsed_time_ms, 0), 2) AS [% of Total Time],
    a.avg_elapsed_time_sec AS [Average Time (sec)],
    
    a.sample_query_text AS [Sample Query Text],
    GETDATE() AS [Report Generated At]
FROM 
    agg a
CROSS JOIN total_elapsed t
CROSS JOIN total_wait w
ORDER BY a.total_wait_time_ms DESC  -- Order by total wait time (main chart metric)

-- =====================================================
-- Usage Instructions:
-- =====================================================
-- 1. Run this script against your SQL Server database
-- 2. The first query shows basic SQL performance by CPU time
-- 3. The second query shows comprehensive wait time analysis
-- 4. Results are ordered by performance impact
-- 5. Use [Average Time (sec)] for the chart Y-axis values
-- 6. Use [SQL Hash] for grouping and identification
-- 7. [% of Total Wait Time] shows relative impact

-- =====================================================
-- Chart Data Preparation:
-- =====================================================
-- For the ActMon chart specifically:
-- - X-axis: Time periods (10-minute intervals)
-- - Y-axis: avg_elapsed_time_sec values
-- - Series: Top 10 SQL hashes by total wait time
-- - Tooltip: All the detailed metrics shown above
-- - Click: Drill down to specific SQL hash analysis

-- =====================================================
-- Performance Considerations:
-- =====================================================
-- - This query reads from DMVs (Dynamic Management Views)
-- - Performance impact is minimal on production systems
-- - Data is collected every 10 minutes by ActMon agents
-- - Results are stored in SQLStatementStats table
-- - Historical data enables trending and analysis 