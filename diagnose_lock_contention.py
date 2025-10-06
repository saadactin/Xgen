#!/usr/bin/env python3
"""
Lock Contention Diagnostic Script
Analyzes SQL Server lock contention and provides root cause analysis
"""
import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from database_monitoring.models import DatabaseServer, SQLServerMetrics
from database_monitoring.utils import SQLServerConnector
from datetime import datetime, timedelta
from django.utils import timezone

def diagnose_lock_contention():
    print("🔒 SQL Server Lock Contention Diagnostic")
    print("=" * 60)
    
    # Get a server
    try:
        server = DatabaseServer.objects.first()
        if not server:
            print("❌ No servers found in database")
            return
        print(f"🖥️  Analyzing server: {server.name} (ID: {server.id})")
        print(f"   Host: {server.hostname}:{server.port}")
    except Exception as e:
        print(f"❌ Error getting server: {e}")
        return
    
    # Get recent metrics
    try:
        recent_metrics = SQLServerMetrics.objects.filter(
            server=server,
            timestamp__gte=timezone.now() - timedelta(hours=1)
        ).order_by('-timestamp')
        
        if not recent_metrics.exists():
            print("⚠️  No recent metrics found")
            return
            
        latest_metric = recent_metrics.first()
        print(f"\n📊 Latest Metrics ({latest_metric.timestamp}):")
        print(f"   Lock Waits/sec: {latest_metric.lock_waits_per_sec}")
        print(f"   Buffer Cache Hit: {latest_metric.buffer_cache_hit_ratio}%")
        print(f"   CPU Usage: {latest_metric.cpu_usage_percent}%")
        print(f"   Memory Usage: {(latest_metric.memory_usage_mb / latest_metric.total_memory_mb * 100):.1f}%")
        print(f"   User Connections: {latest_metric.user_connections}")
        
        # Analyze lock contention severity
        analyze_lock_severity(latest_metric.lock_waits_per_sec)
        
        # Get live lock analysis from SQL Server
        print(f"\n🔍 Performing Live Lock Analysis...")
        connector = SQLServerConnector(server)
        live_lock_analysis = get_live_lock_analysis(connector)
        
        # Root cause analysis
        print(f"\n🎯 ROOT CAUSE ANALYSIS:")
        perform_root_cause_analysis(latest_metric, live_lock_analysis)
        
        # Recommendations
        print(f"\n💡 RECOMMENDATIONS:")
        provide_lock_recommendations(latest_metric, live_lock_analysis)
        
    except Exception as e:
        print(f"❌ Error during analysis: {e}")
        import traceback
        print(f"   Traceback: {traceback.format_exc()}")

def analyze_lock_severity(lock_waits_per_sec):
    """Analyze the severity of lock contention"""
    print(f"\n🚨 Lock Contention Severity Analysis:")
    
    if lock_waits_per_sec >= 100:
        severity = "🔴 CRITICAL"
        impact = "Severe performance degradation, immediate action required"
    elif lock_waits_per_sec >= 50:
        severity = "🟠 HIGH"
        impact = "Significant performance impact, action needed soon"
    elif lock_waits_per_sec >= 20:
        severity = "🟡 MEDIUM"
        impact = "Moderate performance impact, monitor closely"
    elif lock_waits_per_sec >= 5:
        severity = "🟢 LOW"
        impact = "Minor performance impact, normal for busy systems"
    else:
        severity = "✅ NORMAL"
        impact = "No significant lock contention detected"
    
    print(f"   Severity: {severity}")
    print(f"   Lock Waits/sec: {lock_waits_per_sec}")
    print(f"   Impact: {impact}")
    
    # Reference benchmarks
    print(f"\n📏 Reference Benchmarks:")
    print(f"   Excellent: < 5 waits/sec")
    print(f"   Good: 5-20 waits/sec")
    print(f"   Concerning: 20-50 waits/sec")
    print(f"   Critical: > 50 waits/sec")
    print(f"   YOUR VALUE: {lock_waits_per_sec} waits/sec")

def get_live_lock_analysis(connector):
    """Get live lock analysis from SQL Server"""
    analysis = {
        'blocking_sessions': [],
        'most_blocked_objects': [],
        'lock_types': [],
        'wait_types': [],
        'deadlocks': 0
    }
    
    try:
        conn = connector._get_connection()
        cursor = conn.cursor()
        
        # 1. Get blocking sessions
        blocking_query = """
        SELECT 
            blocking_session_id,
            session_id,
            wait_type,
            wait_time,
            wait_resource,
            OBJECT_NAME(resource_associated_entity_id) as object_name,
            resource_type,
            resource_description
        FROM sys.dm_exec_requests r
        LEFT JOIN sys.dm_tran_locks l ON r.session_id = l.request_session_id
        WHERE blocking_session_id > 0
        ORDER BY wait_time DESC
        """
        
        cursor.execute(blocking_query)
        blocking_results = cursor.fetchall()
        
        for row in blocking_results:
            analysis['blocking_sessions'].append({
                'blocking_spid': row[0],
                'blocked_spid': row[1],
                'wait_type': row[2],
                'wait_time_ms': row[3],
                'wait_resource': row[4],
                'object_name': row[5] or 'Unknown',
                'resource_type': row[6],
                'resource_description': row[7]
            })
        
        # 2. Get lock types distribution
        lock_types_query = """
        SELECT 
            resource_type,
            request_mode,
            COUNT(*) as lock_count
        FROM sys.dm_tran_locks
        WHERE resource_type <> 'DATABASE'
        GROUP BY resource_type, request_mode
        ORDER BY lock_count DESC
        """
        
        cursor.execute(lock_types_query)
        lock_types_results = cursor.fetchall()
        
        for row in lock_types_results:
            analysis['lock_types'].append({
                'resource_type': row[0],
                'request_mode': row[1],
                'lock_count': row[2]
            })
        
        # 3. Get wait statistics
        wait_stats_query = """
        SELECT TOP 10
            wait_type,
            waiting_tasks_count,
            wait_time_ms,
            max_wait_time_ms,
            signal_wait_time_ms
        FROM sys.dm_os_wait_stats
        WHERE wait_type LIKE '%LOCK%' OR wait_type LIKE '%LATCH%'
        AND wait_time_ms > 0
        ORDER BY wait_time_ms DESC
        """
        
        cursor.execute(wait_stats_query)
        wait_stats_results = cursor.fetchall()
        
        for row in wait_stats_results:
            analysis['wait_types'].append({
                'wait_type': row[0],
                'waiting_tasks': row[1],
                'total_wait_ms': row[2],
                'max_wait_ms': row[3],
                'signal_wait_ms': row[4]
            })
        
        cursor.close()
        conn.close()
        
    except Exception as e:
        print(f"⚠️  Could not get live lock analysis: {e}")
    
    return analysis

def perform_root_cause_analysis(metrics, lock_analysis):
    """Perform comprehensive root cause analysis"""
    
    causes = []
    
    # 1. Analyze blocking patterns
    if lock_analysis['blocking_sessions']:
        blocking_count = len(lock_analysis['blocking_sessions'])
        causes.append(f"🔒 Active blocking detected: {blocking_count} sessions currently blocked")
        
        # Identify most problematic blockers
        blockers = {}
        for session in lock_analysis['blocking_sessions']:
            blocker_id = session['blocking_spid']
            blockers[blocker_id] = blockers.get(blocker_id, 0) + 1
        
        if blockers:
            worst_blocker = max(blockers, key=blockers.get)
            causes.append(f"   Primary blocker: Session {worst_blocker} blocking {blockers[worst_blocker]} sessions")
    
    # 2. Analyze lock types
    if lock_analysis['lock_types']:
        total_locks = sum(lt['lock_count'] for lt in lock_analysis['lock_types'])
        causes.append(f"🔐 Total active locks: {total_locks}")
        
        # Most common lock types
        top_lock_types = sorted(lock_analysis['lock_types'], key=lambda x: x['lock_count'], reverse=True)[:3]
        for lock_type in top_lock_types:
            causes.append(f"   {lock_type['resource_type']} {lock_type['request_mode']}: {lock_type['lock_count']} locks")
    
    # 3. System resource analysis
    cpu_usage = metrics.cpu_usage_percent
    memory_usage = (metrics.memory_usage_mb / metrics.total_memory_mb * 100) if metrics.total_memory_mb > 0 else 0
    buffer_cache = min(100, max(0, metrics.buffer_cache_hit_ratio))  # Fix invalid values
    
    if cpu_usage > 80:
        causes.append(f"🔥 High CPU usage ({cpu_usage:.1f}%) may be causing lock escalation")
    
    if memory_usage > 85:
        causes.append(f"💾 High memory pressure ({memory_usage:.1f}%) may increase lock contention")
    
    if buffer_cache < 90:
        causes.append(f"📊 Low buffer cache hit ratio ({buffer_cache:.1f}%) indicates I/O pressure")
    
    # 4. Connection analysis
    if metrics.user_connections > 50:
        causes.append(f"👥 High connection count ({metrics.user_connections}) increases lock competition")
    
    # Print root causes
    if causes:
        for i, cause in enumerate(causes, 1):
            print(f"   {i}. {cause}")
    else:
        print("   ✅ No obvious root causes detected in current metrics")
    
    # 5. Most likely scenarios
    print(f"\n🎯 Most Likely Scenarios:")
    
    if lock_analysis['blocking_sessions']:
        print("   1. 🔒 Blocking Chain: Long-running transactions holding locks")
        print("   2. 📝 Poor Transaction Design: Transactions not properly optimized")
        print("   3. 🔄 Lock Escalation: Row locks escalating to table locks")
    else:
        print("   1. ⚡ Lock Competition: High concurrent access to same resources") 
        print("   2. 🐌 Slow Queries: Long-running queries holding locks too long")
        print("   3. 🏃 Missing Indexes: Full table scans causing excessive locking")

def provide_lock_recommendations(metrics, lock_analysis):
    """Provide specific recommendations based on analysis"""
    
    recommendations = []
    
    # Immediate actions
    print("🚨 IMMEDIATE ACTIONS:")
    
    if lock_analysis['blocking_sessions']:
        print("   1. 🛑 Identify and terminate long-running blocking sessions:")
        for session in lock_analysis['blocking_sessions'][:3]:  # Top 3
            print(f"      - KILL {session['blocking_spid']} (blocking {session['blocked_spid']})")
        print("   2. 📋 Review transaction logs to understand what these sessions were doing")
    else:
        print("   1. ✅ No immediate blocking sessions to terminate")
    
    # Short-term fixes
    print(f"\n⚡ SHORT-TERM FIXES:")
    print("   1. 🔍 Run this query to identify problematic queries:")
    print("      SELECT TOP 10 * FROM sys.dm_exec_requests WHERE blocking_session_id > 0")
    print("   2. 📊 Monitor lock waits in real-time:")
    print("      SELECT * FROM sys.dm_os_waiting_tasks WHERE wait_type LIKE '%LOCK%'")
    print("   3. 🔧 Check for missing indexes on frequently accessed tables")
    
    # Long-term optimizations
    print(f"\n🏗️  LONG-TERM OPTIMIZATIONS:")
    
    if metrics.buffer_cache_hit_ratio > 100:  # Invalid value detected
        print("   1. 🐛 FIX BUFFER CACHE MONITORING: Invalid buffer cache value detected")
        print("      - Update SQL Server performance counter collection")
        print("      - Restart metrics collection service")
    
    print("   2. 🎯 Query Optimization:")
    print("      - Implement proper indexing strategy")
    print("      - Optimize transaction scope and duration")
    print("      - Use appropriate isolation levels")
    
    print("   3. 🔧 Database Configuration:")
    print("      - Enable lock_timeout to prevent indefinite waits")
    print("      - Consider READ_COMMITTED_SNAPSHOT for reduced blocking")
    print("      - Implement proper deadlock handling")
    
    print("   4. 📈 Monitoring Setup:")
    print("      - Set up alerts for lock waits > 50/sec")
    print("      - Monitor deadlock graphs")
    print("      - Track top wait events")
    
    # Specific SQL commands
    print(f"\n💻 DIAGNOSTIC COMMANDS:")
    print("   -- Find current blocking:")
    print("   EXEC sp_who2 'active'")
    print("   -- Get detailed lock information:")
    print("   SELECT * FROM sys.dm_tran_locks WHERE request_session_id = <session_id>")
    print("   -- Check for deadlocks:")
    print("   SELECT * FROM sys.dm_exec_query_stats ORDER BY total_worker_time DESC")

if __name__ == "__main__":
    diagnose_lock_contention() 