-- ===============================================
-- ActMon Buffer Cache Hit Ratio Monitoring Script
-- ===============================================
-- This is the actual script used in the ActMon application
-- Located in database_monitoring/utils.py - collect_metrics()

-- Raw Buffer Cache Hit Ratio Value (not percentage)
SELECT object_name, counter_name, cntr_value
FROM sys.dm_os_performance_counters
WHERE [object_name] LIKE '%Buffer Manager%'
AND [counter_name] = 'Buffer cache hit ratio';

-- ===============================================
-- Additional Buffer Cache Analysis Queries
-- (Used in various parts of ActMon)
-- ===============================================

-- 1. Buffer Manager Performance Details
SELECT 
    'Buffer Cache Hit Ratio' AS Metric,
    CASE 
        WHEN cntr_value >= 100 THEN CAST(cntr_value AS FLOAT) / 1000.0
        ELSE CAST(cntr_value AS FLOAT)
    END AS Value,
    '%' AS Unit
FROM sys.dm_os_performance_counters 
WHERE counter_name = 'Buffer cache hit ratio'

UNION ALL

SELECT 
    'Page Life Expectancy' AS Metric,
    cntr_value AS Value,
    'seconds' AS Unit
FROM sys.dm_os_performance_counters 
WHERE counter_name = 'Page life expectancy'

UNION ALL

SELECT 
    'Database Pages' AS Metric,
    cntr_value AS Value,
    'pages' AS Unit
FROM sys.dm_os_performance_counters 
WHERE counter_name = 'Database pages'

UNION ALL

SELECT 
    'Free List Stalls/sec' AS Metric,
    cntr_value AS Value,
    'per second' AS Unit
FROM sys.dm_os_performance_counters 
WHERE counter_name = 'Free list stalls/sec'

UNION ALL

SELECT 
    'Lazy Writes/sec' AS Metric,
    cntr_value AS Value,
    'per second' AS Unit
FROM sys.dm_os_performance_counters 
WHERE counter_name = 'Lazy writes/sec';

-- 2. Buffer Cache Analysis with Status
WITH BufferCacheStatus AS (
    SELECT 
        CASE 
            WHEN cntr_value >= 100 THEN CAST(cntr_value AS FLOAT) / 1000.0
            ELSE CAST(cntr_value AS FLOAT)
        END AS hit_ratio
    FROM sys.dm_os_performance_counters 
    WHERE counter_name = 'Buffer cache hit ratio'
)
SELECT 
    hit_ratio AS Buffer_Cache_Hit_Ratio,
    CASE 
        WHEN hit_ratio >= 95 THEN 'Excellent'
        WHEN hit_ratio >= 90 THEN 'Good'
        WHEN hit_ratio >= 80 THEN 'Fair'
        ELSE 'Poor - Needs Attention'
    END AS Performance_Status,
    CASE 
        WHEN hit_ratio < 90 THEN 'Consider adding memory or optimizing queries'
        ELSE 'System is performing well'
    END AS Recommendations
FROM BufferCacheStatus;

-- 3. Memory Pressure Indicators (Used in ActMon ML Analysis)
SELECT 
    'Total Server Memory (MB)' AS Metric,
    cntr_value / 1024 AS Value_MB
FROM sys.dm_os_performance_counters 
WHERE counter_name = 'Total Server Memory (KB)'

UNION ALL

SELECT 
    'Target Server Memory (MB)' AS Metric,
    cntr_value / 1024 AS Value_MB
FROM sys.dm_os_performance_counters 
WHERE counter_name = 'Target Server Memory (KB)'

UNION ALL

SELECT 
    'Available Physical Memory (MB)' AS Metric,
    available_physical_memory_kb / 1024 AS Value_MB
FROM sys.dm_os_sys_memory;

-- 4. ActMon Performance Classification
-- (This logic is used in the ML models and anomaly detection)
WITH MetricsClassification AS (
    SELECT 
        CASE 
            WHEN cntr_value >= 100 THEN CAST(cntr_value AS FLOAT) / 1000.0
            ELSE CAST(cntr_value AS FLOAT)
        END AS buffer_hit_ratio
    FROM sys.dm_os_performance_counters 
    WHERE counter_name = 'Buffer cache hit ratio'
)
SELECT 
    buffer_hit_ratio,
    CASE 
        WHEN buffer_hit_ratio > 95 THEN 1.0     -- Excellent (ML score)
        WHEN buffer_hit_ratio > 90 THEN 0.8     -- Good
        WHEN buffer_hit_ratio > 80 THEN 0.6     -- Fair
        ELSE 0.3                                 -- Poor
    END AS cache_efficiency_score,
    (100 - buffer_hit_ratio) * 0.1 AS cache_miss_penalty
FROM MetricsClassification;

PRINT '==============================================='
PRINT 'ActMon Buffer Cache Hit Ratio Analysis'
PRINT '==============================================='
PRINT 'This script shows the actual queries used in ActMon'
PRINT 'Key Features:'
PRINT '- Handles different SQL Server versions (value normalization)'
PRINT '- Integrated with ML anomaly detection'
PRINT '- Used for real-time monitoring dashboard'
PRINT '- Part of historical trend analysis'
PRINT 'Target: Buffer Cache Hit Ratio > 90%' 