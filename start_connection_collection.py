#!/usr/bin/env python3
"""
Python script to start continuous connection data collection every 10 minutes
"""

import os
import sys
import django
import time
import schedule
from datetime import datetime, timedelta
import pytz

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from django.core.management import call_command
from database_monitoring.models import DatabaseServer

def collect_monitoring_data():
    """Collect connection data, CPU metrics, memory metrics, and disk monitoring for all active servers"""
    ist_tz = pytz.timezone('Asia/Kolkata')
    current_time = datetime.now(ist_tz).strftime('%Y-%m-%d %H:%M:%S IST')
    
    print(f"\n🔄 [{current_time}] Starting monitoring data collection...")
    
    try:
        # Collect connection data
        print(f"  📊 Collecting connection data...")
        call_command('collect_connection_data')
        print(f"  ✅ Connection data collection completed")
        
        # Collect CPU, memory, and system metrics
        print(f"  🖥️  Collecting CPU, memory, and system metrics...")
        call_command('collect_sqlserver_metrics')
        print(f"  ✅ CPU, memory, and system metrics collection completed")
        
        # Collect disk monitoring data
        print(f"  💾 Collecting disk monitoring data...")
        call_command('collect_drive_io_stats')
        print(f"  ✅ Disk monitoring data collection completed")
        
        # Collect SQL performance data
        print(f"  🔍 Collecting SQL performance data...")
        
        # Collect program stats
        try:
            call_command('collect_sql_program_stats', '--once')
            print(f"    ✅ Program stats collected")
        except Exception as e:
            print(f"    ❌ Program stats failed: {e}")
        
        # Collect average wait stats (this is the key data for Average Wait Time Distribution chart)
        try:
            call_command('collect_sql_average_wait_stats', '--once')
            print(f"    ✅ Average wait stats collected (for Average Wait Time Distribution chart)")
        except Exception as e:
            print(f"    ❌ Average wait stats failed: {e}")
        
        # Collect user wait stats
        try:
            call_command('collect_sql_user_wait_stats', '--once')
            print(f"    ✅ User wait stats collected")
        except Exception as e:
            print(f"    ❌ User wait stats failed: {e}")
        
        print(f"  ✅ SQL performance data collection completed")
        
        # Collect detailed SQL hash data with comprehensive metrics (LIVE DATA ONLY)
        print(f"  📊 Collecting detailed SQL hash data (LIVE DATA ONLY)...")
        print(f"    🔍 Capturing live SQL hash data with full query text")
        print(f"    📈 Storing detailed metrics for performance analysis")
        print(f"    💾 Building PostgreSQL-compatible data structure")
        try:
            # Use the simple collection script for each server to avoid timeouts
            from database_monitoring.models import DatabaseServer
            servers = DatabaseServer.objects.filter(is_active=True)
            
            total_records = 0
            for server in servers:
                try:
                    # Import and run the simple collection function
                    from collect_sql_hash_simple import collect_sql_hash_simple
                    collect_sql_hash_simple(server.hostname)
                    total_records += 1
                except Exception as e:
                    print(f"    ⚠️  Failed to collect data for {server.name}: {e}")
            
            print(f"  ✅ Detailed SQL hash data collection completed for {total_records} servers")
            
            # Show quick stats about collected detailed SQL hashes
            try:
                from database_monitoring.models import SQLHashDetailedData
                from django.db.models import Count
                recent_detailed_hashes = SQLHashDetailedData.objects.filter(
                    collected_at__gte=datetime.now(pytz.UTC) - timedelta(minutes=1)
                ).aggregate(
                    server_count=Count('server', distinct=True),
                    hash_count=Count('sql_hash', distinct=True),
                    total_records=Count('id')
                )
                if recent_detailed_hashes['total_records'] > 0:
                    print(f"    📊 Collected {recent_detailed_hashes['hash_count']} detailed SQL hashes from {recent_detailed_hashes['server_count']} servers")
                else:
                    print(f"    ℹ️  No live SQL activity found in the last minute")
            except:
                pass
                
        except Exception as e:
            print(f"  ❌ Detailed SQL hash data collection failed: {e}")
        
        print(f"✅ [{current_time}] All monitoring data collection completed successfully")
        
        # Show summary of collected data
        show_monitoring_data_summary()
        
    except Exception as e:
        print(f"❌ [{current_time}] Error collecting monitoring data: {e}")

def show_monitoring_data_summary():
    """Show a summary of the latest monitoring data"""
    try:
        from database_monitoring.models import SConnectedDevices, SConnectedUsers, SSystemSession, SQLServerMetricHistory, SQLDriveIOStats, SQLServerMetrics
        
        # Get the latest data for each server
        servers = DatabaseServer.objects.filter(status='online')
        
        for server in servers:
            # Connection data
            latest_devices = SConnectedDevices.objects.filter(server=server).order_by('-timestamp').first()
            latest_users = SConnectedUsers.objects.filter(server=server).order_by('-timestamp').first()
            latest_sessions = SSystemSession.objects.filter(server=server).order_by('-timestamp').first()
            
            # CPU and memory metrics
            latest_metrics = SQLServerMetricHistory.objects.filter(server=server).order_by('-timestamp').first()
            latest_memory_metrics = SQLServerMetrics.objects.filter(server=server).order_by('-timestamp').first()
            
            # Disk monitoring data
            latest_disk_stats = SQLDriveIOStats.objects.filter(server=server).order_by('-collected_at').first()
            
            if latest_devices and latest_users and latest_sessions:
                ist_tz = pytz.timezone('Asia/Kolkata')
                timestamp = latest_devices.timestamp.astimezone(ist_tz).strftime('%H:%M:%S IST')
                
                # Connection summary
                connection_summary = f"{latest_devices.connected_devices} devices, {latest_users.connected_users} users, {latest_sessions.system_sessions} sessions"
                
                # CPU summary
                cpu_summary = ""
                if latest_metrics and latest_metrics.metrics:
                    cpu_util = latest_metrics.metrics.get('instance_cpu_utilization', 0)
                    cpu_summary = f", CPU: {cpu_util:.1f}%"
                
                # Memory summary
                memory_summary = ""
                if latest_memory_metrics:
                    memory_usage = latest_memory_metrics.memory_usage_mb
                    memory_percent = latest_memory_metrics.memory_percentage_used
                    buffer_hit_ratio = latest_memory_metrics.buffer_cache_hit_ratio
                    buffer_cache_size = latest_memory_metrics.buffer_cache_size_mb
                    
                    # Build memory summary parts
                    memory_parts = []
                    if memory_usage > 0:
                        memory_parts.append(f"Memory: {memory_usage:.0f}MB ({memory_percent:.1f}%)")
                    if buffer_hit_ratio is not None:
                        memory_parts.append(f"Buffer Hit: {buffer_hit_ratio:.1f}%")
                    if buffer_cache_size is not None and buffer_cache_size > 0:
                        memory_parts.append(f"Buffer Cache: {buffer_cache_size:.1f}MB")
                    if memory_percent is not None and memory_percent > 0:
                        memory_parts.append(f"O/S Memory: {memory_percent:.1f}%")
                    
                    if memory_parts:
                        memory_summary = ", " + ", ".join(memory_parts)
                
                # Disk summary
                disk_summary = ""
                if latest_disk_stats:
                    disk_summary = f", Disk I/O: {latest_disk_stats.num_of_reads} reads, {latest_disk_stats.num_of_writes} writes, {latest_disk_stats.read_latency_ms:.1f}ms read, {latest_disk_stats.write_latency_ms:.1f}ms write latency"
                
                # I/O Wait summary
                io_wait_summary = ""
                if latest_metrics and latest_metrics.metrics:
                    avg_io_wait = latest_metrics.metrics.get('avg_io_wait_sec_per_file', 0)
                    avg_read_io_wait = latest_metrics.metrics.get('avg_read_io_wait_sec', 0)
                    avg_write_io_wait = latest_metrics.metrics.get('avg_write_io_wait_sec', 0)
                    if avg_io_wait > 0:
                        io_wait_summary = f", I/O Wait: {avg_io_wait:.1f}s total, {avg_read_io_wait:.1f}s read, {avg_write_io_wait:.1f}s write"
                
                # Average Wait Time summary
                avg_wait_summary = ""
                try:
                    from database_monitoring.models import SQLAverageWaitStats
                    latest_avg_wait = SQLAverageWaitStats.objects.filter(server=server).order_by('-collected_at').first()
                    if latest_avg_wait:
                        avg_wait_time = latest_avg_wait.avg_wait_time_sec
                        if avg_wait_time and avg_wait_time > 0:
                            avg_wait_summary = f", Avg Wait: {avg_wait_time:.3f}s"
                except Exception as e:
                    # Silently ignore if we can't get average wait data
                    pass
                
                # SQL Hash summary (LIVE DATA ONLY)
                sql_hash_summary = ""
                try:
                    from database_monitoring.models import SQLHashDetailedData
                    from django.db.models import Count, Sum
                    from datetime import timedelta
                    from django.utils import timezone
                    
                    # Get SQL hash data from last 10 minutes (LIVE DATA ONLY)
                    recent_time = timezone.now() - timedelta(minutes=10)
                    hash_stats = SQLHashDetailedData.objects.filter(
                        server=server,
                        collected_at__gte=recent_time
                    ).aggregate(
                        unique_hashes=Count('sql_hash', distinct=True),
                        total_wait_ms=Sum('total_wait_time_ms'),
                        total_executions=Sum('execution_count')
                    )
                    
                    if hash_stats['unique_hashes'] and hash_stats['unique_hashes'] > 0:
                        sql_hash_summary = f", Live SQL Hashes: {hash_stats['unique_hashes']} unique"
                        if hash_stats['total_executions']:
                            sql_hash_summary += f" ({hash_stats['total_executions']} executions)"
                        if hash_stats['total_wait_ms'] and hash_stats['total_wait_ms'] > 0:
                            sql_hash_summary += f", Total Wait: {hash_stats['total_wait_ms']/1000:.1f}s"
                except Exception as e:
                    # Silently ignore if we can't get SQL hash data
                    pass
                
                print(f"  📊 {server.name}: {connection_summary}{cpu_summary}{memory_summary}{disk_summary}{io_wait_summary}{avg_wait_summary}{sql_hash_summary} ({timestamp})")
        
    except Exception as e:
        print(f"  ⚠️  Could not show monitoring data summary: {e}")

def main():
    print("🚀 Starting Continuous Monitoring Data Collection")
    print("=" * 60)
    print("📅 Schedule: Every 10 minutes")
    print("🌍 Timezone: IST (Asia/Kolkata)")
    print("📊 Data: Connection Data + CPU & Memory & System Metrics + Disk I/O (Read/Write Latency) + I/O Wait Metrics + SQL Performance")
    print("🧠 Memory Metrics: Buffer Cache Hit Ratio, Memory Usage, Page Life Expectancy, SQL Compilations, Plan Cache Size")
    print("🔍 SQL Performance: Program Stats, Average Wait Stats (for Average Wait Time Distribution chart), User Wait Stats")
    print("⏱️  Average Wait Time: Collects detailed wait time data for SQL queries every 10 minutes")
    print("🔐 SQL Hash Monitoring: Collects LIVE SQL hash data with wait times, active sessions, and performance metrics")
    print("📊 Detailed SQL Hash Data: Collects LIVE SQL hash data with full query text and detailed metrics")
    print("📈 Live Data Only: Only current/recent SQL activity is captured and stored")
    print("=" * 60)
    print("Press Ctrl+C to stop")
    print()
    
    # Schedule the job to run every 10 minutes
    schedule.every(10).minutes.do(collect_monitoring_data)
    
    # Run once immediately
    collect_monitoring_data()
    
    try:
        while True:
            schedule.run_pending()
            time.sleep(60)  # Check every minute
    except KeyboardInterrupt:
        print("\n🛑 Stopping continuous monitoring data collection...")
        print("✅ Monitoring data collection stopped")

if __name__ == "__main__":
    main() 