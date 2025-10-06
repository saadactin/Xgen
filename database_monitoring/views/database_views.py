from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.utils import timezone
from django.db import models
from datetime import timedelta, datetime
import json
import logging
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
import hashlib
import hmac
from django.views.decorators.http import require_http_methods

from ..models import (
    DatabaseInstance, DatabaseMetrics, DatabaseWaitStats, DatabaseBlockingInfo,
    DatabaseServer, DatabaseQuery
)
from ..utils import SQLServerConnector

logger = logging.getLogger(__name__)

@login_required
def dashboard_metrics_api(request):
    """
    API endpoint for global dashboard metrics - provides database list for auto-collection
    """
    try:
        # Get all active databases that the user has access to
        databases = []
        
        if request.user.has_admin_access():
            # Admins can see all databases
            db_instances = DatabaseInstance.objects.filter(server__is_active=True)
        elif request.user.has_database_admin_access():
            # Database admins can see databases from their assigned servers
            assigned_servers = DatabaseServer.objects.filter(assigned_admins=request.user, is_active=True)
            db_instances = DatabaseInstance.objects.filter(server__in=assigned_servers)
        else:
            # Regular users have no access
            db_instances = DatabaseInstance.objects.none()
        
        for db in db_instances:
            databases.append({
                'id': db.id,
                'name': db.name,
                'server_name': db.server.name,
                'database_type': db.server.database_type,
                'is_active': db.server.is_active
            })
        
        return JsonResponse({
            'success': True,
            'databases': databases,
            'total_count': len(databases),
            'user_role': request.user.role
        })
        
    except Exception as e:
        logger.error(f"Error in dashboard_metrics_api: {str(e)}")
        return JsonResponse({
            'success': False,
            'error': 'Failed to get database list',
            'message': str(e)
        }, status=500)

@login_required
def database_detail_dashboard(request, database_id):
    """
    Detailed database monitoring dashboard with comprehensive charts
    """
    database = get_object_or_404(DatabaseInstance, id=database_id)
    server = database.server
    
    # Check permissions
    if not request.user.has_admin_access() and not request.user.has_database_admin_access():
        if request.user.role == 'database_admin' and request.user not in server.assigned_admins.all():
            return render(request, 'database_monitoring/access_denied.html')
    
    # Get time range from query params
    hours = int(request.GET.get('hours', 24))
    time_threshold = timezone.now() - timedelta(hours=hours)
    
    # Get latest database metrics
    latest_metrics = DatabaseMetrics.objects.filter(
        database=database,
        timestamp__gte=time_threshold
    ).order_by('-timestamp').first()
    
    # If no metrics found, try getting any metrics for this database
    if not latest_metrics:
        latest_metrics = DatabaseMetrics.objects.filter(
            database=database
        ).order_by('-timestamp').first()
    
    # Calculate drive usage percentages if data exists
    drive_usage_percent = 0
    if latest_metrics and latest_metrics.data_file_size_mb > 0:
        drive_usage_percent = (latest_metrics.data_file_used_mb / latest_metrics.data_file_size_mb) * 100
    
    # Get current wait stats
    current_wait_stats = DatabaseWaitStats.objects.filter(
        database=database,
        timestamp__gte=time_threshold
    ).order_by('-timestamp')[:10]
    
    # Get blocking information
    current_blocking = DatabaseBlockingInfo.objects.filter(
        database=database,
        timestamp__gte=time_threshold
    ).order_by('-timestamp')[:5]
    
    # Get database queries for this database
    database_queries = DatabaseQuery.objects.filter(
        database=database,
        last_execution__gte=time_threshold
    ).order_by('-avg_duration_ms')[:10]
    
    # Calculate summary statistics
    metrics_summary = None
    if latest_metrics:
        all_metrics = DatabaseMetrics.objects.filter(
            database=database,
            timestamp__gte=time_threshold
        )
        
        if all_metrics.exists():
            metrics_summary = {
                'avg_sessions': all_metrics.aggregate(avg=models.Avg('current_sessions'))['avg'] or 0,
                'avg_cpu_wait': all_metrics.aggregate(avg=models.Avg('cpu_wait_time_ms'))['avg'] or 0,
                'avg_buffer_hit': all_metrics.aggregate(avg=models.Avg('buffer_cache_hit_ratio'))['avg'] or 0,
                'total_data_points': all_metrics.count()
            }
    
    context = {
        'database': database,
        'server': server,
        'latest_metrics': latest_metrics,
        'drive_usage_percent': drive_usage_percent,
        'current_wait_stats': current_wait_stats,
        'current_blocking': current_blocking,
        'database_queries': database_queries,
        'metrics_summary': metrics_summary,
        'time_range_hours': hours,
        'has_data': latest_metrics is not None
    }
    
    return render(request, 'database_monitoring/database_detail.html', context)

@login_required
def database_metrics_api(request, database_id):
    """
    API endpoint for database-specific metrics data for charts
    """
    database = get_object_or_404(DatabaseInstance, id=database_id)
    
    # Check permissions
    if not request.user.has_admin_access() and not request.user.has_database_admin_access():
        if request.user.role == 'database_admin' and request.user not in database.server.assigned_admins.all():
            return JsonResponse({'error': 'Access denied'}, status=403)
    
    hours = int(request.GET.get('hours', 24))
    time_threshold = timezone.now() - timedelta(hours=hours)
    
    # Get database metrics
    metrics = DatabaseMetrics.objects.filter(
        database=database,
        timestamp__gte=time_threshold
    ).order_by('timestamp')
    
    if not metrics.exists():
        return JsonResponse({
            'has_data': False,
            'message': f'No metrics data available for {database.name}. Collect metrics first.',
            'database_name': database.name
        })
    
    # Prepare data for charts
    timestamps = [m.timestamp.isoformat() for m in metrics]
    
    # 1. Current Sessions
    sessions_data = {
        'timestamps': timestamps,
        'current_sessions': [m.current_sessions for m in metrics],
        'active_sessions': [m.active_sessions for m in metrics],
        'blocked_sessions': [m.blocked_sessions for m in metrics],
        'sleeping_sessions': [m.sleeping_sessions for m in metrics]
    }
    
    # 2. Drive Status (Data/Log files)
    drive_data = {
        'timestamps': timestamps,
        'data_file_used_percent': [
            (m.data_file_used_mb / m.data_file_size_mb * 100) if m.data_file_size_mb > 0 else 0
            for m in metrics
        ],
        'log_file_used_percent': [
            (m.log_file_used_mb / m.log_file_size_mb * 100) if m.log_file_size_mb > 0 else 0
            for m in metrics
        ],
        'data_size_mb': [m.data_file_size_mb for m in metrics],
        'log_size_mb': [m.log_file_size_mb for m in metrics],
        'tempdb_used_percent': [
            (m.tempdb_used_mb / m.tempdb_size_mb * 100) if m.tempdb_size_mb > 0 else 0
            for m in metrics
        ]
    }
    
    # 3. CPU Related Wait Stats
    cpu_wait_data = {
        'timestamps': timestamps,
        'cpu_wait_time_ms': [m.cpu_wait_time_ms for m in metrics],
        'cpu_signal_wait_time_ms': [m.cpu_signal_wait_time_ms for m in metrics],
        'cpu_scheduler_tasks': [m.cpu_scheduler_tasks for m in metrics],
        'cpu_runnable_tasks': [m.cpu_runnable_tasks for m in metrics]
    }
    
    # 4. CPU Scheduler Tasks
    scheduler_data = {
        'timestamps': timestamps,
        'scheduler_tasks': [m.cpu_scheduler_tasks for m in metrics],
        'runnable_tasks': [m.cpu_runnable_tasks for m in metrics],
        'work_dispatched': [m.cpu_work_dispatched for m in metrics]
    }
    
    # 5. CPU Batch vs Compilations
    batch_compilation_data = {
        'timestamps': timestamps,
        'batch_requests': [m.batch_requests_per_sec for m in metrics],
        'sql_compilations': [m.sql_compilations_per_sec for m in metrics],
        'sql_recompilations': [m.sql_recompilations_per_sec for m in metrics]
    }
    
    # 6. Memory Utilization
    memory_data = {
        'timestamps': timestamps,
        'buffer_pool_mb': [m.buffer_pool_size_mb for m in metrics],
        'plan_cache_mb': [m.plan_cache_size_mb for m in metrics],
        'connection_memory_mb': [m.connection_memory_mb for m in metrics],
        'lock_memory_mb': [m.lock_memory_mb for m in metrics]
    }
    
    # 7. Page Life Expectancy
    page_life_data = {
        'timestamps': timestamps,
        'page_life_expectancy': [m.page_life_expectancy for m in metrics],
        'target_ple': [300] * len(metrics)  # 300 seconds is typical minimum
    }
    
    # 8. Buffer Manager Performance
    buffer_manager_data = {
        'timestamps': timestamps,
        'buffer_cache_hit_ratio': [m.buffer_cache_hit_ratio for m in metrics],
        'page_reads_per_sec': [m.page_reads_per_sec for m in metrics],
        'page_writes_per_sec': [m.page_writes_per_sec for m in metrics],
        'lazy_writes_per_sec': [m.lazy_writes_per_sec for m in metrics],
        'checkpoint_pages_per_sec': [m.checkpoint_pages_per_sec for m in metrics]
    }
    
    # Get wait stats for the time period
    wait_stats = DatabaseWaitStats.objects.filter(
        database=database,
        timestamp__gte=time_threshold
    ).values('wait_type').annotate(
        total_wait=models.Sum('wait_time_ms'),
        total_tasks=models.Sum('waiting_tasks_count')
    ).order_by('-total_wait')[:10]
    
    # Get blocking information
    blocking_info = DatabaseBlockingInfo.objects.filter(
        database=database,
        timestamp__gte=time_threshold
    ).order_by('-timestamp')[:10]
    
    blocking_data = []
    for block in blocking_info:
        # Enhanced blocking data with main locker information
        blocking_data.append({
            'timestamp': block.timestamp.isoformat(),
            'blocking_session': block.blocking_session_id,
            'blocked_session': block.blocked_session_id if block.blocked_session_id > 0 else None,
            'is_main_locker': block.blocked_session_id == 0,  # Main locker if blocked_session_id is 0
            'wait_type': block.wait_type,
            'wait_time_ms': block.wait_time_ms,
            'blocking_user': block.blocking_user,
            'blocked_user': block.blocked_user,
            'blocking_app': block.blocking_app,
            'blocked_app': block.blocked_app,
            'blocking_host': block.blocking_host,
            'blocked_host': block.blocked_host,
            'blocking_query': block.blocking_query[:150] + '...' if len(block.blocking_query) > 150 else block.blocking_query,
            'blocked_query': block.blocked_query[:150] + '...' if len(block.blocked_query) > 150 else block.blocked_query,
            'wait_resource': block.wait_resource
        })
    
    return JsonResponse({
        'has_data': True,
        'database_name': database.name,
        'server_name': database.server.name,
        'sessions_data': sessions_data,
        'drive_data': drive_data,
        'cpu_wait_data': cpu_wait_data,
        'scheduler_data': scheduler_data,
        'batch_compilation_data': batch_compilation_data,
        'memory_data': memory_data,
        'page_life_data': page_life_data,
        'buffer_manager_data': buffer_manager_data,
        'wait_stats': list(wait_stats),
        'blocking_data': blocking_data,
        'time_range_hours': hours
    })

def database_metrics_api_background(request, database_id):
    """
    Background API endpoint for database-specific metrics data for charts
    No authentication required - used for auto-refresh functionality
    """
    try:
        database = DatabaseInstance.objects.get(id=database_id)
        
        hours = int(request.GET.get('hours', 24))
        time_threshold = timezone.now() - timedelta(hours=hours)
        
        # Get database metrics
        metrics = DatabaseMetrics.objects.filter(
            database=database,
            timestamp__gte=time_threshold
        ).order_by('timestamp')
        
        if not metrics.exists():
            return JsonResponse({
                'has_data': False,
                'message': f'No metrics data available for {database.name}. Collect metrics first.',
                'database_name': database.name
            })
        
        # Prepare data for charts
        timestamps = [m.timestamp.isoformat() for m in metrics]
        
        # 1. Current Sessions
        sessions_data = {
            'timestamps': timestamps,
            'current_sessions': [m.current_sessions for m in metrics],
            'active_sessions': [m.active_sessions for m in metrics],
            'blocked_sessions': [m.blocked_sessions for m in metrics],
            'sleeping_sessions': [m.sleeping_sessions for m in metrics]
        }
        
        # 2. Drive Status (Data/Log files)
        drive_data = {
            'timestamps': timestamps,
            'data_file_used_percent': [
                (m.data_file_used_mb / m.data_file_size_mb * 100) if m.data_file_size_mb > 0 else 0
                for m in metrics
            ],
            'log_file_used_percent': [
                (m.log_file_used_mb / m.log_file_size_mb * 100) if m.log_file_size_mb > 0 else 0
                for m in metrics
            ],
            'data_size_mb': [m.data_file_size_mb for m in metrics],
            'log_size_mb': [m.log_file_size_mb for m in metrics],
            'tempdb_used_percent': [
                (m.tempdb_used_mb / m.tempdb_size_mb * 100) if m.tempdb_size_mb > 0 else 0
                for m in metrics
            ]
        }
        
        # 3. CPU Related Wait Stats
        cpu_wait_data = {
            'timestamps': timestamps,
            'cpu_wait_time_ms': [m.cpu_wait_time_ms for m in metrics],
            'cpu_signal_wait_time_ms': [m.cpu_signal_wait_time_ms for m in metrics],
            'cpu_scheduler_tasks': [m.cpu_scheduler_tasks for m in metrics],
            'cpu_runnable_tasks': [m.cpu_runnable_tasks for m in metrics]
        }
        
        # 4. CPU Scheduler Tasks
        scheduler_data = {
            'timestamps': timestamps,
            'scheduler_tasks': [m.cpu_scheduler_tasks for m in metrics],
            'runnable_tasks': [m.cpu_runnable_tasks for m in metrics],
            'work_dispatched': [m.cpu_work_dispatched for m in metrics]
        }
        
        # 5. CPU Batch vs Compilations
        batch_compilation_data = {
            'timestamps': timestamps,
            'batch_requests': [m.batch_requests_per_sec for m in metrics],
            'sql_compilations': [m.sql_compilations_per_sec for m in metrics],
            'sql_recompilations': [m.sql_recompilations_per_sec for m in metrics]
        }
        
        # 6. Memory Utilization
        memory_data = {
            'timestamps': timestamps,
            'buffer_pool_mb': [m.buffer_pool_size_mb for m in metrics],
            'plan_cache_mb': [m.plan_cache_size_mb for m in metrics],
            'connection_memory_mb': [m.connection_memory_mb for m in metrics],
            'lock_memory_mb': [m.lock_memory_mb for m in metrics]
        }
        
        # 7. Page Life Expectancy
        page_life_data = {
            'timestamps': timestamps,
            'page_life_expectancy': [m.page_life_expectancy for m in metrics],
            'target_ple': [300] * len(metrics)  # 300 seconds is typical minimum
        }
        
        # 8. Buffer Manager Performance
        buffer_manager_data = {
            'timestamps': timestamps,
            'buffer_cache_hit_ratio': [m.buffer_cache_hit_ratio for m in metrics],
            'page_reads_per_sec': [m.page_reads_per_sec for m in metrics],
            'page_writes_per_sec': [m.page_writes_per_sec for m in metrics],
            'lazy_writes_per_sec': [m.lazy_writes_per_sec for m in metrics],
            'checkpoint_pages_per_sec': [m.checkpoint_pages_per_sec for m in metrics]
        }
        
        # Get wait stats for the time period
        wait_stats = DatabaseWaitStats.objects.filter(
            database=database,
            timestamp__gte=time_threshold
        ).values('wait_type').annotate(
            total_wait=models.Sum('wait_time_ms'),
            total_tasks=models.Sum('waiting_tasks_count')
        ).order_by('-total_wait')[:10]
        
        # Get blocking information
        blocking_info = DatabaseBlockingInfo.objects.filter(
            database=database,
            timestamp__gte=time_threshold
        ).order_by('-timestamp')[:10]
        
        blocking_data = []
        for block in blocking_info:
            # Enhanced blocking data with main locker information
            blocking_data.append({
                'timestamp': block.timestamp.isoformat(),
                'blocking_session': block.blocking_session_id,
                'blocked_session': block.blocked_session_id if block.blocked_session_id > 0 else None,
                'is_main_locker': block.blocked_session_id == 0,  # Main locker if blocked_session_id is 0
                'wait_type': block.wait_type,
                'wait_time_ms': block.wait_time_ms,
                'blocking_user': block.blocking_user,
                'blocked_user': block.blocked_user,
                'blocking_app': block.blocking_app,
                'blocked_app': block.blocked_app,
                'blocking_host': block.blocking_host,
                'blocked_host': block.blocked_host,
                'blocking_query': block.blocking_query[:150] + '...' if len(block.blocking_query) > 150 else block.blocking_query,
                'blocked_query': block.blocked_query[:150] + '...' if len(block.blocked_query) > 150 else block.blocked_query,
                'wait_resource': block.wait_resource
            })
        
        return JsonResponse({
            'has_data': True,
            'database_name': database.name,
            'server_name': database.server.name,
            'sessions_data': sessions_data,
            'drive_data': drive_data,
            'cpu_wait_data': cpu_wait_data,
            'scheduler_data': scheduler_data,
            'batch_compilation_data': batch_compilation_data,
            'memory_data': memory_data,
            'page_life_data': page_life_data,
            'buffer_manager_data': buffer_manager_data,
            'wait_stats': list(wait_stats),
            'blocking_data': blocking_data,
            'time_range_hours': hours,
            'collection_type': 'background'
        })
        
    except DatabaseInstance.DoesNotExist:
        return JsonResponse({
            'has_data': False,
            'message': f'Database not found: {database_id}',
            'error_type': 'NotFound'
        })
        
    except Exception as e:
        logger.error(f"Background metrics API failed for database {database_id}: {str(e)}")
        return JsonResponse({
            'has_data': False,
            'message': f'Failed to load metrics: {str(e)}',
            'error_type': type(e).__name__
        })

@login_required
def collect_database_metrics(request, database_id):
    """
    Collect comprehensive metrics for a specific database
    """
    if request.method != 'POST':
        return JsonResponse({'error': 'Method not allowed'}, status=405)
    
    database = get_object_or_404(DatabaseInstance, id=database_id)
    server = database.server
    
    # Check permissions - More permissive for database admins
    if not request.user.has_admin_access():
        if not request.user.has_database_admin_access():
            return JsonResponse({'error': 'Access denied - requires database admin or higher'}, status=403)
        
        # For database admins, check assignment (but allow if no specific assignment)
        if hasattr(request.user, 'assigned_servers') and server.assigned_admins.exists():
            if request.user not in server.assigned_admins.all():
                return JsonResponse({'error': 'Access denied - not assigned to this server'}, status=403)
    
    try:
        connector = SQLServerConnector(server)
        
        # Test connection first
        test_conn = connector._get_connection()
        test_conn.close()
        
        # Collect all database-specific metrics
        db_metrics = connector.collect_database_specific_metrics(database)
        wait_stats_count = connector.collect_database_wait_stats(database)
        blocking_count = connector.collect_database_blocking_info(database)
        
        # For AJAX requests, return a shorter message
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest' or 'application/json' in request.headers.get('Accept', ''):
            message = f"Database metrics collected for {database.name}"
        else:
            message = f"""✅ Database metrics collected successfully!

📊 Metrics Collected:
• Database-specific metrics: ✓
• Wait statistics: {wait_stats_count} records
• Blocking information: {blocking_count} records

🔄 Charts available:
• Current Sessions
• Drive Status  
• CPU Wait Stats
• CPU Scheduler Tasks
• Batch vs Compilations
• Memory Utilization
• Page Life Expectancy
• Buffer Manager Performance
• Blocking Analysis

Database: {database.name}
Server: {server.name}"""
        
        return JsonResponse({
            'success': True,
            'message': message,
            'metrics_collected': True,
            'wait_stats_count': wait_stats_count,
            'blocking_count': blocking_count,
            'timestamp': datetime.now().isoformat()
        })
        
    except Exception as e:
        logger.error(f"Failed to collect database metrics for {database.name}: {str(e)}")
        return JsonResponse({
            'success': False,
            'message': f'Failed to collect metrics: {str(e)}',
            'error_type': type(e).__name__
        })

@csrf_exempt
@require_http_methods(["POST"])
def collect_database_metrics_background(request, database_id):
    """
    Background database metrics collection - no authentication required
    This endpoint is designed for automated/background collection systems
    """
    logger.info(f"🔄 Background collection called for database {database_id}")
    logger.info(f"🔄 Request method: {request.method}")
    logger.info(f"🔄 Request headers: {dict(request.headers)}")
    
    if request.method != 'POST':
        logger.warning(f"❌ Invalid method {request.method} for background collection")
        return JsonResponse({'error': 'Method not allowed'}, status=405)
    
    try:
        database = DatabaseInstance.objects.get(id=database_id)
        server = database.server
        
        # Verify the server is enabled for monitoring
        if server.status not in ['online', 'maintenance']:
            return JsonResponse({
                'success': False,
                'message': f'Server {server.name} is not available for monitoring (status: {server.status})'
            })
        
        connector = SQLServerConnector(server)
        
        # Test connection first
        try:
            test_conn = connector._get_connection()
            test_conn.close()
        except Exception as conn_error:
            return JsonResponse({
                'success': False,
                'message': f'Database connection failed: {str(conn_error)}',
                'error_type': 'ConnectionError'
            })
        
        # Collect all database-specific metrics
        db_metrics = connector.collect_database_specific_metrics(database)
        wait_stats_count = connector.collect_database_wait_stats(database)
        blocking_count = connector.collect_database_blocking_info(database)
        
        return JsonResponse({
            'success': True,
            'message': f'Background metrics collected for {database.name}',
            'metrics_collected': True,
            'wait_stats_count': wait_stats_count,
            'blocking_count': blocking_count,
            'timestamp': datetime.now().isoformat(),
            'database_name': database.name,
            'server_name': server.name,
            'collection_type': 'background'
        })
        
    except DatabaseInstance.DoesNotExist:
        return JsonResponse({
            'success': False,
            'message': f'Database not found: {database_id}',
            'error_type': 'NotFound'
        })
        
    except Exception as e:
        logger.error(f"Background collection failed for database {database_id}: {str(e)}")
        return JsonResponse({
            'success': False,
            'message': f'Failed to collect metrics: {str(e)}',
            'error_type': type(e).__name__
        })

@login_required 
def disk_io_usage_api(request, database_id):
    """
    API endpoint for Disk I/O Usage by Database
    """
    database = get_object_or_404(DatabaseInstance, id=database_id)
    
    # Check permissions
    if not request.user.has_admin_access() and not request.user.has_database_admin_access():
        if request.user.role == 'database_admin' and request.user not in database.server.assigned_admins.all():
            return JsonResponse({'error': 'Access denied'}, status=403)
    
    try:
        connector = SQLServerConnector(database.server)
        connection = connector._get_connection()
        cursor = connection.cursor()
        
        # Execute the disk I/O usage query (this queries server-wide data, so no USE needed)
        sql_query = """
        SELECT 
            DB_NAME(vfs.database_id) AS DatabaseName,
            SUM(vfs.num_of_reads) AS TotalReads,
            SUM(vfs.num_of_writes) AS TotalWrites,
            SUM(vfs.num_of_bytes_read / 1024.0 / 1024.0) AS MB_Read,
            SUM(vfs.num_of_bytes_written / 1024.0 / 1024.0) AS MB_Written,
            CASE 
                WHEN SUM(vfs.num_of_reads) > 0 
                THEN SUM(vfs.io_stall_read_ms) / SUM(vfs.num_of_reads)
                ELSE NULL
            END AS Avg_Read_Latency_ms,
            CASE 
                WHEN SUM(vfs.num_of_writes) > 0 
                THEN SUM(vfs.io_stall_write_ms) / SUM(vfs.num_of_writes)
                ELSE NULL
            END AS Avg_Write_Latency_ms
        FROM sys.dm_io_virtual_file_stats(NULL, NULL) AS vfs
        WHERE vfs.database_id > 4  -- Exclude system databases
        GROUP BY vfs.database_id
        HAVING SUM(vfs.num_of_reads) > 0 OR SUM(vfs.num_of_writes) > 0
        ORDER BY SUM(vfs.num_of_bytes_read + vfs.num_of_bytes_written) DESC
        """
        
        cursor.execute(sql_query)
        
        columns = [col[0] for col in cursor.description]
        data = []
        
        for row in cursor.fetchall():
            row_dict = dict(zip(columns, row))
            # Convert None values to 0 for better chart display
            for key, value in row_dict.items():
                if value is None:
                    row_dict[key] = 0
                elif isinstance(value, float):
                    row_dict[key] = round(value, 2)
            data.append(row_dict)
        
        cursor.close()
        connection.close()
        
        return JsonResponse({
            'success': True,
            'disk_io_data': data if data else [],
            'total_databases': len(data) if data else 0,
            'timestamp': datetime.now().isoformat()
        })
        
    except Exception as e:
        logger.error(f"Failed to get disk I/O data for database {database.name}: {str(e)}")
        return JsonResponse({
            'success': False,
            'error': str(e),
            'error_type': type(e).__name__,
            'disk_io_data': []
        })

@login_required
def query_store_wait_stats_api(request, database_id):
    """
    API endpoint for Query Store Wait Statistics
    """
    database = get_object_or_404(DatabaseInstance, id=database_id)
    
    # Check permissions
    if not request.user.has_admin_access() and not request.user.has_database_admin_access():
        if request.user.role == 'database_admin' and request.user not in database.server.assigned_admins.all():
            return JsonResponse({'error': 'Access denied'}, status=403)
    
    try:
        connector = SQLServerConnector(database.server)
        connection = connector._get_connection()
        cursor = connection.cursor()
        
        # Execute the Query Store wait statistics query with explicit database reference
        sql_query = f"""
        SELECT TOP 100
            q.query_id,
            SUBSTRING(qt.query_sql_text, 1, 500) AS query_sql_text,
            p.plan_id,
            ws.wait_category_desc,
            SUM(ws.total_query_wait_time_ms) AS total_wait_ms
        FROM [{database.name}].sys.query_store_query q
        JOIN [{database.name}].sys.query_store_query_text qt ON q.query_text_id = qt.query_text_id
        JOIN [{database.name}].sys.query_store_plan p ON q.query_id = p.query_id
        JOIN [{database.name}].sys.query_store_wait_stats ws ON p.plan_id = ws.plan_id
        WHERE ws.total_query_wait_time_ms > 0
        GROUP BY q.query_id, qt.query_sql_text, p.plan_id, ws.wait_category_desc
        ORDER BY SUM(ws.total_query_wait_time_ms) DESC
        """
        
        cursor.execute(sql_query)
        
        columns = [col[0] for col in cursor.description] if cursor.description else []
        data = []
        
        try:
            rows = cursor.fetchall()
            if rows and len(rows) > 0:
                for row in rows:
                    if row and columns:  # Additional safety check for both row and columns
                        try:
                            row_dict = dict(zip(columns, row))
                            # Truncate long SQL text for better display (additional safety)
                            if 'query_sql_text' in row_dict and row_dict['query_sql_text']:
                                if len(str(row_dict['query_sql_text'])) > 500:
                                    row_dict['query_sql_text'] = str(row_dict['query_sql_text'])[:500] + '...'
                            data.append(row_dict)
                        except Exception as row_error:
                            logger.warning(f"Error processing query store row: {row_error}")
                            continue
        except Exception as fetch_error:
            logger.warning(f"Error fetching query store data: {fetch_error}")
            data = []
        
        cursor.close()
        connection.close()
        
        return JsonResponse({
            'success': True,
            'wait_stats_data': data if data else [],
            'total_queries': len(data) if data else 0,
            'timestamp': datetime.now().isoformat()
        })
        
    except Exception as e:
        logger.error(f"Failed to get query store wait stats for database {database.name}: {str(e)}")
        return JsonResponse({
            'success': False,
            'error': str(e),
            'error_type': type(e).__name__,
            'message': 'Query Store may not be enabled on this database or there may be no data available.',
            'wait_stats_data': []
        })

@login_required
def wait_stats_with_category_api(request, database_id):
    """
    API endpoint for Wait Statistics with Category (grouped by category and query)
    """
    database = get_object_or_404(DatabaseInstance, id=database_id)
    
    # Check permissions
    if not request.user.has_admin_access() and not request.user.has_database_admin_access():
        if request.user.role == 'database_admin' and request.user not in database.server.assigned_admins.all():
            return JsonResponse({'error': 'Access denied'}, status=403)
    
    try:
        connector = SQLServerConnector(database.server)
        connection = connector._get_connection()
        cursor = connection.cursor()
        
        # Execute the Wait Statistics with Category query
        sql_query = f"""
        SELECT TOP 1000 wait_category_desc AS wait_category_desc, query_id AS query_id, max(total_wait_ms) AS [MAX(total_wait_ms)] 
        FROM (SELECT 
            q.query_id,
            qt.query_sql_text,
            p.plan_id,
            ws.wait_category_desc,
            SUM(ws.total_query_wait_time_ms) AS total_wait_ms
        FROM [{database.name}].sys.query_store_query q
        JOIN [{database.name}].sys.query_store_query_text qt ON q.query_text_id = qt.query_text_id
        JOIN [{database.name}].sys.query_store_plan p ON q.query_id = p.query_id
        JOIN [{database.name}].sys.query_store_wait_stats ws ON p.plan_id = ws.plan_id
        GROUP BY q.query_id, qt.query_sql_text, p.plan_id, ws.wait_category_desc
        ) AS virtual_table 
        WHERE (wait_category_desc NOT IN (N'Unknown')) 
        GROUP BY wait_category_desc, query_id 
        ORDER BY [MAX(total_wait_ms)] DESC
        """
        
        cursor.execute(sql_query)
        
        columns = [col[0] for col in cursor.description] if cursor.description else []
        data = []
        
        try:
            rows = cursor.fetchall()
            if rows and len(rows) > 0:
                for row in rows:
                    if row and columns:  # Additional safety check for both row and columns
                        try:
                            row_dict = dict(zip(columns, row))
                            data.append(row_dict)
                        except Exception as row_error:
                            logger.warning(f"Error processing wait stats with category row: {row_error}")
                            continue
        except Exception as fetch_error:
            logger.warning(f"Error fetching wait stats with category data: {fetch_error}")
            data = []
        
        cursor.close()
        connection.close()
        
        # Process data for chart display
        # Group by wait category and aggregate
        category_stats = {}
        query_details = []
        
        if data:
            for item in data:
                category = item['wait_category_desc']
                max_wait = item['MAX(total_wait_ms)']
                query_id = item['query_id']
                
                # Aggregate by category
                if category not in category_stats:
                    category_stats[category] = {
                        'category': category,
                        'total_wait_ms': 0,
                        'query_count': 0,
                        'max_wait_ms': 0
                    }
                
                category_stats[category]['total_wait_ms'] += max_wait
                category_stats[category]['query_count'] += 1
                category_stats[category]['max_wait_ms'] = max(category_stats[category]['max_wait_ms'], max_wait)
                
                # Store query details for table
                query_details.append({
                    'wait_category_desc': category,
                    'query_id': query_id,
                    'max_total_wait_ms': max_wait
                })
        
        # Convert to lists for chart
        categories = list(category_stats.keys())
        total_waits = [category_stats[cat]['total_wait_ms'] for cat in categories]
        query_counts = [category_stats[cat]['query_count'] for cat in categories]
        
        return JsonResponse({
            'success': True,
            'wait_stats_data': list(category_stats.values()),
            'query_details': query_details[:20],  # Top 20 for table display
            'chart_data': {
                'categories': categories,
                'total_waits': total_waits,
                'query_counts': query_counts
            },
            'total_categories': len(categories),
            'total_queries': len(query_details),
            'timestamp': datetime.now().isoformat()
        })
        
    except Exception as e:
        logger.error(f"Failed to get wait stats with category for database {database.name}: {str(e)}")
        return JsonResponse({
            'success': False,
            'error': str(e),
            'error_type': type(e).__name__,
            'message': 'Query Store may not be enabled on this database or there may be no data available.',
            'wait_stats_data': [],
            'query_details': [],
            'chart_data': {'categories': [], 'total_waits': [], 'query_counts': []}
        })

@login_required
def index_fragmentation_api(request, database_id):
    """
    API endpoint for Table Index Fragmentation
    """
    database = get_object_or_404(DatabaseInstance, id=database_id)
    
    # Check permissions
    if not request.user.has_admin_access() and not request.user.has_database_admin_access():
        if request.user.role == 'database_admin' and request.user not in database.server.assigned_admins.all():
            return JsonResponse({'error': 'Access denied'}, status=403)
    
    try:
        connector = SQLServerConnector(database.server)
        connection = connector._get_connection()
        cursor = connection.cursor()
        
        # Execute the fragmentation query with explicit database reference
        sql_query = f"""
        SELECT TOP 50
            '{database.name}' AS DatabaseName,
            OBJECT_NAME(ips.object_id, DB_ID('{database.name}')) AS TableName,
            ISNULL(i.name, 'HEAP') AS IndexName,
            i.index_id,
            ips.index_type_desc,
            ROUND(ips.avg_fragmentation_in_percent, 2) AS avg_fragmentation_in_percent,
            ips.page_count
        FROM 
            sys.dm_db_index_physical_stats(DB_ID('{database.name}'), NULL, NULL, NULL, 'LIMITED') AS ips
        INNER JOIN 
            [{database.name}].sys.indexes AS i 
            ON ips.object_id = i.object_id AND ips.index_id = i.index_id
        WHERE 
            ips.database_id = DB_ID('{database.name}')
            AND ips.page_count > 100  -- Only include indexes with substantial pages
            AND ips.avg_fragmentation_in_percent > 5  -- Only show indexes with some fragmentation
            AND OBJECTPROPERTY(ips.object_id, 'IsUserTable') = 1  -- Only user tables
        ORDER BY ips.avg_fragmentation_in_percent DESC
        """
        
        cursor.execute(sql_query)
        
        columns = [col[0] for col in cursor.description] if cursor.description else []
        data = []
        
        try:
            rows = cursor.fetchall()
            if rows and len(rows) > 0:
                for row in rows:
                    if row and columns:  # Additional safety check for both row and columns
                        try:
                            row_dict = dict(zip(columns, row))
                            # Convert None values to 0 for better chart display
                            for key, value in row_dict.items():
                                if value is None:
                                    row_dict[key] = 0
                                elif isinstance(value, float):
                                    row_dict[key] = round(value, 2)
                            data.append(row_dict)
                        except Exception as row_error:
                            logger.warning(f"Error processing index fragmentation row: {row_error}")
                            continue
        except Exception as fetch_error:
            logger.warning(f"Error fetching index fragmentation data: {fetch_error}")
            data = []
        
        cursor.close()
        connection.close()
        
        return JsonResponse({
            'success': True,
            'fragmentation_data': data if data else [],
            'total_indexes': len(data) if data else 0,
            'timestamp': datetime.now().isoformat()
        })
        
    except Exception as e:
        logger.error(f"Failed to get index fragmentation data for database {database.name}: {str(e)}")
        return JsonResponse({
            'success': False,
            'error': str(e),
            'error_type': type(e).__name__,
            'fragmentation_data': []
        })

@login_required
def disk_space_api(request, database_id):
    """
    API endpoint for OS Disk Space Distribution
    """
    database = get_object_or_404(DatabaseInstance, id=database_id)
    
    # Check permissions
    if not request.user.has_admin_access() and not request.user.has_database_admin_access():
        if request.user.role == 'database_admin' and request.user not in database.server.assigned_admins.all():
            return JsonResponse({'error': 'Access denied'}, status=403)
    
    try:
        connector = SQLServerConnector(database.server)
        connection = connector._get_connection()
        cursor = connection.cursor()
        
        # Query for disk space information with explicit database reference
        sql_query = f"""
        SELECT 
            vs.volume_mount_point AS Drive,
            vs.logical_volume_name AS VolumeName,
            CONVERT(DECIMAL(18,2), vs.total_bytes/1073741824.0) AS TotalGB,
            CONVERT(DECIMAL(18,2), vs.available_bytes/1073741824.0) AS FreeGB,
            CONVERT(DECIMAL(18,2), (vs.total_bytes - vs.available_bytes)/1073741824.0) AS UsedGB,
            CONVERT(DECIMAL(5,2), ((vs.total_bytes - vs.available_bytes) * 100.0) / vs.total_bytes) AS UsedPercent
        FROM sys.master_files AS f  
        CROSS APPLY sys.dm_os_volume_stats(f.database_id, f.file_id) AS vs
        WHERE f.database_id = DB_ID('{database.name}')
        GROUP BY vs.volume_mount_point, vs.logical_volume_name, vs.total_bytes, vs.available_bytes
        ORDER BY vs.volume_mount_point
        """
        
        cursor.execute(sql_query)
        
        columns = [col[0] for col in cursor.description]
        data = []
        
        for row in cursor.fetchall():
            row_dict = dict(zip(columns, row))
            # Convert None values to 0 for better chart display
            for key, value in row_dict.items():
                if value is None:
                    row_dict[key] = 0
                elif isinstance(value, float):
                    row_dict[key] = round(value, 2)
            data.append(row_dict)
        
        cursor.close()
        connection.close()
        
        return JsonResponse({
            'success': True,
            'disk_space_data': data if data else [],
            'total_drives': len(data) if data else 0,
            'timestamp': datetime.now().isoformat()
        })
        
    except Exception as e:
        logger.error(f"Failed to get disk space data for database {database.name}: {str(e)}")
        return JsonResponse({
            'success': False,
            'error': str(e),
            'error_type': type(e).__name__,
            'disk_space_data': []
        })

@login_required
def deadlock_monitoring_api(request, database_id):
    """
    API endpoint for Deadlock Monitoring
    """
    database = get_object_or_404(DatabaseInstance, id=database_id)
    
    # Check permissions
    if not request.user.has_admin_access() and not request.user.has_database_admin_access():
        if request.user.role == 'database_admin' and request.user not in database.server.assigned_admins.all():
            return JsonResponse({'error': 'Access denied'}, status=403)
    
    try:
        connector = SQLServerConnector(database.server)
        connection = connector._get_connection()
        cursor = connection.cursor()
        
        # Query for deadlock information with explicit database reference
        sql_query = f"""
        SELECT TOP 100
            LogID,
            CaptureTime,
            DatabaseName,
            VictorSPID,
            SUBSTRING(VictorSqlText, 1, 200) AS VictorSqlText,
            VictorProgramName,
            VictorClientApp,
            VictorHostName,
            VictorLoginName,
            VictorWaitTimeMs,
            VictimSPID,
            SUBSTRING(VictimSqlText, 1, 200) AS VictimSqlText,
            VictimProgramName,
            VictimClientApp,
            VictimHostName,
            VictimLoginName,
            VictimWaitTimeMs
        FROM [{database.name}].dbo.DeadlockLog
        WHERE DatabaseName = '{database.name}' OR DatabaseName IS NULL
        ORDER BY CaptureTime DESC
        """
        
        cursor.execute(sql_query)
        
        columns = [col[0] for col in cursor.description] if cursor.description else []
        data = []
        
        try:
            rows = cursor.fetchall()
            if rows and len(rows) > 0:
                for row in rows:
                    if row and columns:
                        try:
                            row_dict = dict(zip(columns, row))
                            # Convert datetime to string for JSON serialization
                            if 'CaptureTime' in row_dict and row_dict['CaptureTime']:
                                row_dict['CaptureTime'] = row_dict['CaptureTime'].isoformat() if hasattr(row_dict['CaptureTime'], 'isoformat') else str(row_dict['CaptureTime'])
                            
                            # Ensure SQL text is truncated and safe
                            for sql_field in ['VictorSqlText', 'VictimSqlText']:
                                if sql_field in row_dict and row_dict[sql_field]:
                                    sql_text = str(row_dict[sql_field])
                                    if len(sql_text) > 200:
                                        row_dict[sql_field] = sql_text[:200] + '...'
                            
                            # Convert None values to empty strings for better display
                            for key, value in row_dict.items():
                                if value is None:
                                    row_dict[key] = ''
                                elif isinstance(value, (int, float)) and key.endswith('WaitTimeMs'):
                                    row_dict[key] = round(value, 2) if isinstance(value, float) else value
                            
                            data.append(row_dict)
                        except Exception as row_error:
                            logger.warning(f"Error processing deadlock row: {row_error}")
                            continue
        except Exception as fetch_error:
            logger.warning(f"Error fetching deadlock data: {fetch_error}")
            data = []
        
        cursor.close()
        connection.close()
        
        # Calculate summary statistics
        total_deadlocks = len(data)
        recent_deadlocks = len([d for d in data if 'CaptureTime' in d and d['CaptureTime']])
        
        # Group by time periods for trend analysis
        deadlock_trends = {}
        for deadlock in data:
            if 'CaptureTime' in deadlock and deadlock['CaptureTime']:
                try:
                    # Extract date for grouping
                    capture_time = deadlock['CaptureTime']
                    if isinstance(capture_time, str):
                        date_key = capture_time[:10]  # YYYY-MM-DD
                    else:
                        date_key = str(capture_time)[:10]
                    
                    if date_key not in deadlock_trends:
                        deadlock_trends[date_key] = 0
                    deadlock_trends[date_key] += 1
                except:
                    continue
        
        return JsonResponse({
            'success': True,
            'deadlock_data': data if data else [],
            'total_deadlocks': total_deadlocks,
            'recent_deadlocks': recent_deadlocks,
            'deadlock_trends': deadlock_trends,
            'timestamp': datetime.now().isoformat()
        })
        
    except Exception as e:
        logger.error(f"Failed to get deadlock data for database {database.name}: {str(e)}")
        return JsonResponse({
            'success': False,
            'error': str(e),
            'error_type': type(e).__name__,
            'message': 'DeadlockLog table may not exist or there may be no deadlock data available.',
            'deadlock_data': []
        })

@login_required
def database_file_sizes_api(request, database_id):
    """Get database file sizes (data and log) for Drive Status chart"""
    try:
        database = DatabaseInstance.objects.get(id=database_id)
        server = database.server
        
        # Check permissions
        if not request.user.has_admin_access() and not request.user.has_database_admin_access():
            return JsonResponse({'error': 'Permission denied'}, status=403)
        
        # For database admins, check if they're assigned to this server
        if request.user.has_database_admin_access() and not request.user.has_admin_access():
            if request.user not in server.assigned_admins.all():
                return JsonResponse({'error': 'Permission denied'}, status=403)
        
        try:
            connector = SQLServerConnector(server)
            file_sizes = connector.get_database_file_sizes(database.name)
            
            return JsonResponse({
                'success': True,
                'file_sizes': file_sizes,
                'database_name': database.name,
                'total_files': len(file_sizes)
            })
            
        except Exception as e:
            return JsonResponse({
                'success': False,
                'error': f'Failed to collect database file sizes: {str(e)}'
            })
        
    except DatabaseInstance.DoesNotExist:
        return JsonResponse({'success': False, 'error': 'Database not found'}, status=404)
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=500)

def database_file_sizes_api_background(request, database_id):
    """Get database file sizes without authentication - for background calls"""
    try:
        database = DatabaseInstance.objects.get(id=database_id)
        server = database.server
        
        try:
            connector = SQLServerConnector(server)
            file_sizes = connector.get_database_file_sizes(database.name)
            
            return JsonResponse({
                'success': True,
                'file_sizes': file_sizes,
                'database_name': database.name,
                'total_files': len(file_sizes)
            })
            
        except Exception as e:
            return JsonResponse({
                'success': False,
                'error': f'Failed to collect database file sizes: {str(e)}'
            })
        
    except DatabaseInstance.DoesNotExist:
        return JsonResponse({'success': False, 'error': 'Database not found'}, status=404)
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=500)

@login_required
def database_growth_history_api(request, server_id):
    """
    API endpoint for database growth history over the last 6 months
    """
    server = get_object_or_404(DatabaseServer, id=server_id)
    
    # Check permissions
    if not request.user.has_admin_access() and not request.user.has_database_admin_access():
        if request.user.role == 'database_admin' and request.user not in server.assigned_admins.all():
            return JsonResponse({'error': 'Access denied'}, status=403)
    
    try:
        # Create SQLServerConnector instance
        connector = SQLServerConnector(server)
        
        # Database growth query for the last 6 months
        growth_query = """
        DECLARE @endDate datetime, @months smallint;
        SET @endDate = GetDate();  -- Include in the statistic all backups from today
        SET @months = 6;           -- back to the last 6 months.

        ;WITH HIST AS
           (SELECT BS.database_name AS DatabaseName
                  ,YEAR(BS.backup_start_date) * 100
                   + MONTH(BS.backup_start_date) AS YearMonth
                  ,CONVERT(numeric(10, 1), MIN(BF.file_size / 1048576.0)) AS MinSizeMB
                  ,CONVERT(numeric(10, 1), MAX(BF.file_size / 1048576.0)) AS MaxSizeMB
                  ,CONVERT(numeric(10, 1), AVG(BF.file_size / 1048576.0)) AS AvgSizeMB
            FROM msdb.dbo.backupset as BS
                 INNER JOIN
                 msdb.dbo.backupfile AS BF
                     ON BS.backup_set_id = BF.backup_set_id
            WHERE NOT BS.database_name IN
                      ('master', 'msdb', 'model', 'tempdb','ReportServer','reportservertempdb')
                  AND BF.file_type = 'D'
                  AND BS.backup_start_date BETWEEN DATEADD(mm, - @months, @endDate) AND @endDate
            GROUP BY BS.database_name
                    ,YEAR(BS.backup_start_date)
                    ,MONTH(BS.backup_start_date))
        SELECT MAIN.DatabaseName
              ,MAIN.YearMonth
              ,MAIN.MinSizeMB
              ,MAIN.MaxSizeMB
              ,MAIN.AvgSizeMB
              ,MAIN.AvgSizeMB  
               - (SELECT TOP 1 SUB.AvgSizeMB
                  FROM HIST AS SUB
                  WHERE SUB.DatabaseName = MAIN.DatabaseName
                        AND SUB.YearMonth < MAIN.YearMonth
                  ORDER BY SUB.YearMonth DESC) AS GrowthMB
        FROM HIST AS MAIN
        ORDER BY MAIN.DatabaseName
                ,MAIN.YearMonth;
        """
        
        conn = connector._get_connection()
        cursor = conn.cursor()
        cursor.execute(growth_query)
        
        growth_data = []
        for row in cursor.fetchall():
            growth_data.append({
                'database_name': row[0],
                'year_month': row[1],
                'min_size_mb': float(row[2]) if row[2] else 0,
                'max_size_mb': float(row[3]) if row[3] else 0,
                'avg_size_mb': float(row[4]) if row[4] else 0,
                'growth_mb': float(row[5]) if row[5] else 0
            })
        
        cursor.close()
        conn.close()
        
        return JsonResponse({
            'success': True,
            'data': growth_data,
            'server_name': server.name,
            'timestamp': timezone.now().isoformat()
        })
        
    except Exception as e:
        logger.error(f"Error collecting database growth history for server {server_id}: {str(e)}")
        return JsonResponse({
            'success': False,
            'error': str(e),
            'message': 'Failed to collect database growth history'
        }, status=500)

@login_required
def stale_stats_api(request, database_id):
    """
    API endpoint for Database Stale Statistics
    """
    database = get_object_or_404(DatabaseInstance, id=database_id)
    
    # Check permissions
    if not request.user.has_admin_access() and not request.user.has_database_admin_access():
        if request.user.role == 'database_admin' and request.user not in database.server.assigned_admins.all():
            return JsonResponse({'error': 'Access denied'}, status=403)
    
    try:
        connector = SQLServerConnector(database.server)
        connection = connector._get_connection()
        cursor = connection.cursor()
        
        # Set database context and use the improved SQL query for stale statistics
        cursor.execute(f"USE [{database.name}]")
        
        sql_query = """
        WITH StaleStats AS (
            SELECT 
                s.name AS SchemaName,
                o.name AS TableName,
                stats.name AS StatisticsName,
                stats_stats.last_updated AS LastUpdated,
                stats_stats.rows AS TotalRows,
                stats_stats.modification_counter AS RowsModifiedSinceUpdate,
                CAST(100.0 * stats_stats.modification_counter / NULLIF(stats_stats.rows, 0) AS DECIMAL(10,2)) AS ModificationPercent,
                'Stale' AS Status,
                ROW_NUMBER() OVER (
                    PARTITION BY o.object_id 
                    ORDER BY 
                        (100.0 * stats_stats.modification_counter / NULLIF(stats_stats.rows, 0)) DESC
                ) AS rn
            FROM sys.stats AS stats
            JOIN sys.objects AS o ON stats.object_id = o.object_id
            JOIN sys.schemas AS s ON o.schema_id = s.schema_id
            OUTER APPLY sys.dm_db_stats_properties(stats.object_id, stats.stats_id) AS stats_stats
            WHERE o.type = 'U'
              AND stats_stats.rows IS NOT NULL
              AND stats_stats.rows > 2000
              AND stats_stats.modification_counter > 500
              AND (100.0 * stats_stats.modification_counter / NULLIF(stats_stats.rows, 0)) > 20
        )
        SELECT 
            DB_NAME() AS DatabaseName,
            SchemaName,
            TableName,
            StatisticsName,
            LastUpdated,
            TotalRows,
            RowsModifiedSinceUpdate,
            ModificationPercent,
            Status
        FROM StaleStats
        WHERE rn = 1
        ORDER BY ModificationPercent DESC;
        """
        
        cursor.execute(sql_query)
        
        columns = [col[0] for col in cursor.description] if cursor.description else []
        raw_data = []
        chart_data = []
        
        for row in cursor.fetchall():
            if row and columns:
                row_dict = dict(zip(columns, row))
                # Convert None values to 0 for better chart display
                for key, value in row_dict.items():
                    if value is None:
                        row_dict[key] = 0
                    elif isinstance(value, float):
                        row_dict[key] = round(value, 2)
                    elif hasattr(value, 'isoformat'):  # datetime objects
                        row_dict[key] = value.isoformat() if value else None
                
                raw_data.append(row_dict)
                
                # Prepare chart data (table name and modification percentage)
                chart_data.append({
                    'table_name': f"{row_dict.get('SchemaName', '')}.{row_dict.get('TableName', '')}",
                    'modification_percent': row_dict.get('ModificationPercent', 0),
                    'total_rows': row_dict.get('TotalRows', 0),
                    'rows_modified': row_dict.get('RowsModifiedSinceUpdate', 0),
                    'last_updated': row_dict.get('LastUpdated')
                })
        
        cursor.close()
        connection.close()
        
        # Calculate summary statistics
        total_tables = len(raw_data)
        avg_modification_percent = round(sum(item.get('ModificationPercent', 0) for item in raw_data) / max(total_tables, 1), 2) if total_tables > 0 else 0
        max_modification_percent = max((item.get('ModificationPercent', 0) for item in raw_data), default=0)
        total_rows_affected = sum(item.get('TotalRows', 0) for item in raw_data)
        
        return JsonResponse({
            'success': True,
            'stale_stats_data': raw_data[:50],  # Limit to top 50 for detailed view
            'chart_data': chart_data[:20],  # Top 20 for chart display
            'summary': {
                'total_tables': total_tables,
                'avg_modification_percent': avg_modification_percent,
                'max_modification_percent': max_modification_percent,
                'total_rows_affected': total_rows_affected
            },
            'timestamp': datetime.now().isoformat()
        })
        
    except Exception as e:
        logger.error(f"Failed to get stale stats data for database {database.name}: {str(e)}")
        return JsonResponse({
            'success': False,
            'error': str(e),
            'error_type': type(e).__name__,
            'stale_stats_data': [],
            'chart_data': [],
            'summary': {
                'total_tables': 0,
                'avg_modification_percent': 0,
                'max_modification_percent': 0,
                'total_rows_affected': 0
            }
        })

@login_required
def execution_trend_api(request, database_id):
    """
    API endpoint for Execution Trend analysis using Query Store data
    """
    database = get_object_or_404(DatabaseInstance, id=database_id)
    
    # Check permissions
    if not request.user.has_admin_access() and not request.user.has_database_admin_access():
        if request.user.role == 'database_admin' and request.user not in database.server.assigned_admins.all():
            return JsonResponse({'error': 'Access denied'}, status=403)
    
    try:
        connector = SQLServerConnector(database.server)
        connection = connector._get_connection()
        cursor = connection.cursor()
        
        # Use the provided SQL query for execution trends
        sql_query = f"""
        SELECT TOP 1000 
            DATEADD(DAY, DATEDIFF(DAY, 0, exec_date), 0) AS exec_date, 
            total_duration_sec AS total_duration_sec, 
            max(total_executions) AS [MAX(total_executions)] 
        FROM (
            SELECT 
                CONVERT(date, rsi.start_time) AS exec_date,
                SUM(rs.count_executions) AS total_executions,
                SUM(rs.avg_duration * rs.count_executions) / 1000000.0 AS total_duration_sec,
                SUM(rs.avg_cpu_time * rs.count_executions) / 1000.0 AS total_cpu_ms
            FROM [{database.name}].sys.query_store_runtime_stats rs
            JOIN [{database.name}].sys.query_store_runtime_stats_interval rsi ON rs.runtime_stats_interval_id = rsi.runtime_stats_interval_id
            GROUP BY CONVERT(date, rsi.start_time)
        ) AS virtual_table 
        GROUP BY DATEADD(DAY, DATEDIFF(DAY, 0, exec_date), 0), total_duration_sec 
        ORDER BY [MAX(total_executions)] DESC;
        """
        
        cursor.execute(sql_query)
        
        columns = [col[0] for col in cursor.description] if cursor.description else []
        data = []
        
        for row in cursor.fetchall():
            if row and columns:
                row_dict = dict(zip(columns, row))
                # Convert None values to 0 for better chart display
                for key, value in row_dict.items():
                    if value is None:
                        row_dict[key] = 0
                    elif isinstance(value, float):
                        row_dict[key] = round(value, 2)
                    elif hasattr(value, 'isoformat'):  # datetime objects
                        row_dict[key] = value.isoformat()
                data.append(row_dict)
        
        cursor.close()
        connection.close()
        
        return JsonResponse({
            'success': True,
            'execution_trend_data': data if data else [],
            'total_records': len(data) if data else 0,
            'timestamp': datetime.now().isoformat()
        })
        
    except Exception as e:
        logger.error(f"Failed to get execution trend data for database {database.name}: {str(e)}")
        return JsonResponse({
            'success': False,
            'error': str(e),
            'error_type': type(e).__name__,
            'execution_trend_data': []
        })

@login_required
def parameter_sniffing_api(request, database_id):
    """
    API endpoint for Parameter Sniffing Queries analysis using Query Store data
    """
    database = get_object_or_404(DatabaseInstance, id=database_id)
    
    # Check permissions
    if not request.user.has_admin_access() and not request.user.has_database_admin_access():
        if request.user.role == 'database_admin' and request.user not in database.server.assigned_admins.all():
            return JsonResponse({'error': 'Access denied'}, status=403)
    
    try:
        connector = SQLServerConnector(database.server)
        connection = connector._get_connection()
        cursor = connection.cursor()
        
        # Use the provided SQL query for parameter sniffing analysis
        sql_query = f"""
        SELECT TOP 1000 
            DATEADD(HOUR, DATEDIFF(HOUR, 0, last_execution_time), 0) AS last_execution_time, 
            query_id AS query_id, 
            AVG(avg_duration) AS [AVG(avg_duration)] 
        FROM (
            SELECT 
                q.query_id,
                qt.query_sql_text,
                p.plan_id,
                rs.avg_duration,
                rs.avg_cpu_time,
                rs.last_execution_time
            FROM [{database.name}].sys.query_store_query q
            JOIN [{database.name}].sys.query_store_query_text qt ON q.query_text_id = qt.query_text_id
            JOIN [{database.name}].sys.query_store_plan p ON p.query_id = q.query_id
            JOIN [{database.name}].sys.query_store_runtime_stats rs ON rs.plan_id = p.plan_id
            WHERE q.query_id IN (
                SELECT query_id
                FROM [{database.name}].sys.query_store_plan
                GROUP BY query_id
                HAVING COUNT(*) > 1
            )
        ) AS virtual_table 
        WHERE avg_duration > 0 
        GROUP BY DATEADD(HOUR, DATEDIFF(HOUR, 0, last_execution_time), 0), query_id 
        ORDER BY [AVG(avg_duration)] DESC;
        """
        
        cursor.execute(sql_query)
        
        columns = [col[0] for col in cursor.description] if cursor.description else []
        data = []
        
        for row in cursor.fetchall():
            if row and columns:
                row_dict = dict(zip(columns, row))
                # Convert None values to 0 for better chart display
                for key, value in row_dict.items():
                    if value is None:
                        row_dict[key] = 0
                    elif isinstance(value, float):
                        row_dict[key] = round(value, 2)
                    elif hasattr(value, 'isoformat'):  # datetime objects
                        row_dict[key] = value.isoformat()
                data.append(row_dict)
        
        cursor.close()
        connection.close()
        
        return JsonResponse({
            'success': True,
            'parameter_sniffing_data': data if data else [],
            'total_records': len(data) if data else 0,
            'timestamp': datetime.now().isoformat()
        })
        
    except Exception as e:
        logger.error(f"Failed to get parameter sniffing data for database {database.name}: {str(e)}")
        return JsonResponse({
            'success': False,
            'error': str(e),
            'error_type': type(e).__name__,
            'parameter_sniffing_data': []
        })

@login_required
def plan_change_api(request, database_id):
    """
    API endpoint for Query Performance History - Plan Change analysis using Query Store data
    """
    database = get_object_or_404(DatabaseInstance, id=database_id)
    
    # Check permissions
    if not request.user.has_admin_access() and not request.user.has_database_admin_access():
        if request.user.role == 'database_admin' and request.user not in database.server.assigned_admins.all():
            return JsonResponse({'error': 'Access denied'}, status=403)
    
    try:
        connector = SQLServerConnector(database.server)
        connection = connector._get_connection()
        cursor = connection.cursor()
        
        # Use the provided SQL query for plan change analysis
        sql_query = f"""
        WITH RankedPlans AS (
            SELECT 
                q.query_id,
                qt.query_sql_text,
                p.plan_id,
                p.last_execution_time,
                ROW_NUMBER() OVER (PARTITION BY q.query_id ORDER BY p.last_execution_time DESC) AS plan_rank
            FROM [{database.name}].sys.query_store_query q
            JOIN [{database.name}].sys.query_store_query_text qt ON q.query_text_id = qt.query_text_id
            JOIN [{database.name}].sys.query_store_plan p ON q.query_id = p.query_id
            WHERE p.last_execution_time IS NOT NULL
        ),
        AggregatedStats AS (
            SELECT 
                rp.query_id,
                rp.query_sql_text,
                rp.plan_id,
                rp.plan_rank,
                SUM(rs.count_executions) AS executions,
                SUM(rs.avg_duration * rs.count_executions) / 1000000.0 AS total_duration_sec,
                SUM(rs.avg_cpu_time * rs.count_executions) / 1000.0 AS total_cpu_ms,
                SUM(rs.avg_logical_io_reads * rs.count_executions) AS total_logical_reads
            FROM RankedPlans rp
            JOIN [{database.name}].sys.query_store_runtime_stats rs ON rs.plan_id = rp.plan_id
            GROUP BY rp.query_id, rp.query_sql_text, rp.plan_id, rp.plan_rank
        ),
        PlanCompare AS (
            SELECT 
                curr.query_id,
                curr.query_sql_text,
                curr.plan_id AS current_plan_id,
                prev.plan_id AS previous_plan_id,
                curr.executions AS current_execs,
                prev.executions AS previous_execs,
                curr.total_duration_sec AS current_duration_sec,
                prev.total_duration_sec AS previous_duration_sec,
                (curr.total_duration_sec - prev.total_duration_sec) AS duration_diff_sec,
                curr.total_cpu_ms AS current_cpu_ms,
                prev.total_cpu_ms AS previous_cpu_ms,
                (curr.total_cpu_ms - prev.total_cpu_ms) AS cpu_diff_ms,
                curr.total_logical_reads AS current_reads,
                prev.total_logical_reads AS previous_reads,
                (curr.total_logical_reads - prev.total_logical_reads) AS reads_diff
            FROM AggregatedStats curr
            JOIN AggregatedStats prev 
                ON curr.query_id = prev.query_id AND curr.plan_rank = 1 AND prev.plan_rank = 2
        ),
        __cte AS (
            SELECT *
            FROM PlanCompare
        )
        SELECT TOP 1000 
            query_id AS query_id, 
            max(current_duration_sec) AS [MAX(current_duration_sec)], 
            max(previous_duration_sec) AS [MAX(previous_duration_sec)] 
        FROM __cte 
        GROUP BY query_id 
        ORDER BY [MAX(current_duration_sec)] DESC;
        """
        
        cursor.execute(sql_query)
        
        columns = [col[0] for col in cursor.description] if cursor.description else []
        data = []
        
        for row in cursor.fetchall():
            if row and columns:
                row_dict = dict(zip(columns, row))
                # Convert None values to 0 for better chart display
                for key, value in row_dict.items():
                    if value is None:
                        row_dict[key] = 0
                    elif isinstance(value, float):
                        row_dict[key] = round(value, 6)  # Higher precision for duration data
                data.append(row_dict)
        
        cursor.close()
        connection.close()
        
        return JsonResponse({
            'success': True,
            'plan_change_data': data if data else [],
            'total_records': len(data) if data else 0,
            'timestamp': datetime.now().isoformat()
        })
        
    except Exception as e:
        logger.error(f"Failed to get plan change data for database {database.name}: {str(e)}")
        return JsonResponse({
            'success': False,
            'error': str(e),
            'error_type': type(e).__name__,
            'plan_change_data': []
        })

@login_required
def trivial_plan_api(request, database_id):
    """
    API endpoint for Trivial Plan analysis using Query Store data
    """
    database = get_object_or_404(DatabaseInstance, id=database_id)
    
    # Check permissions
    if not request.user.has_admin_access() and not request.user.has_database_admin_access():
        if request.user.role == 'database_admin' and request.user not in database.server.assigned_admins.all():
            return JsonResponse({'error': 'Access denied'}, status=403)
    
    try:
        connector = SQLServerConnector(database.server)
        connection = connector._get_connection()
        cursor = connection.cursor()
        
        # Use the provided SQL query for trivial plan analysis
        sql_query = f"""
        SELECT TOP 1000 
            query_id AS query_id, 
            query_sql_text AS query_sql_text, 
            max(plan_id) AS [MAX(plan_id)] 
        FROM (
            SELECT 
                q.query_id,
                qt.query_sql_text,
                p.plan_id,
                p.engine_version,
                p.is_trivial_plan
            FROM [{database.name}].sys.query_store_query q
            JOIN [{database.name}].sys.query_store_query_text qt ON q.query_text_id = qt.query_text_id
            JOIN [{database.name}].sys.query_store_plan p ON q.query_id = p.query_id
            WHERE p.is_trivial_plan = 1
        ) AS virtual_table 
        GROUP BY query_id, query_sql_text 
        ORDER BY [MAX(plan_id)] DESC;
        """
        
        cursor.execute(sql_query)
        
        columns = [col[0] for col in cursor.description] if cursor.description else []
        data = []
        
        for row in cursor.fetchall():
            if row and columns:
                row_dict = dict(zip(columns, row))
                # Convert None values to appropriate defaults
                for key, value in row_dict.items():
                    if value is None:
                        row_dict[key] = 0 if 'plan_id' in key.lower() else ""
                    elif isinstance(value, float):
                        row_dict[key] = round(value, 2)
                data.append(row_dict)
        
        cursor.close()
        connection.close()
        
        return JsonResponse({
            'success': True,
            'trivial_plan_data': data if data else [],
            'total_records': len(data) if data else 0,
            'timestamp': datetime.now().isoformat()
        })
        
    except Exception as e:
        logger.error(f"Failed to get trivial plan data for database {database.name}: {str(e)}")
        return JsonResponse({
            'success': False,
            'error': str(e),
            'error_type': type(e).__name__,
            'trivial_plan_data': []
        }) 