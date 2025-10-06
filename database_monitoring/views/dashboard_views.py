from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.db.models import Count, Avg, Max, Q, Sum, F
from django.utils import timezone
from datetime import timedelta
import json
import logging
from ..models import (
    DatabaseServer, DatabaseInstance, SQLServerMetrics, 
    DatabaseAlert, DatabaseBackupStatus, DatabaseType, DatabaseQuery,
    DiskSpaceMetrics, DatabaseWaitStats, MySQLMetrics, PostgreSQLMetrics,
    MongoDBMetrics
)
from monitoring.models import User

logger = logging.getLogger(__name__)

@login_required
def database_dashboard(request):
    """
    Main database monitoring dashboard with new structure
    """
    if not request.user.has_database_admin_access():
        messages.error(request, 'Access denied. Database Administrator privileges required.')
        return redirect('dashboard')
    
    # Get user's servers
    if request.user.role == 'database_admin':
        servers = DatabaseServer.objects.filter(assigned_admins=request.user, is_active=True)
    else:
        servers = DatabaseServer.objects.filter(is_active=True)
    
    # Time threshold for recent data (last 24 hours)
    time_threshold = timezone.now() - timedelta(hours=24)
    
    # Section 1: Wait Time Analysis
    wait_time_data = get_wait_time_analysis(servers, time_threshold)
    
    # Section 2: Status Summary
    status_summary = get_status_summary(servers, time_threshold)
    
    # Section 3: Registered Instances
    registered_instances = get_registered_instances(servers, time_threshold)
    
    context = {
        'wait_time_data': wait_time_data,
        'status_summary': status_summary,
        'registered_instances': registered_instances,
        'total_servers': servers.count(),
        'online_servers': servers.filter(status='online').count(),
        'offline_servers': servers.filter(status='offline').count(),
    }
    
    return render(request, 'database_monitoring/dashboard.html', context)

def get_wait_time_analysis(servers, time_threshold):
    """
    Get instances with highest wait time and greatest upward trends
    """
    # Get wait stats for all servers
    wait_stats = DatabaseWaitStats.objects.filter(
        database__server__in=servers,
        timestamp__gte=time_threshold
    ).select_related('database', 'database__server')
    
    # Group by database and calculate total wait time
    database_wait_times = {}
    for stat in wait_stats:
        db_key = f"{stat.database.server.name}_{stat.database.name}"
        if db_key not in database_wait_times:
            database_wait_times[db_key] = {
                'server_name': stat.database.server.name,
                'database_name': stat.database.name,
                'total_wait_time': 0,
                'wait_count': 0,
                'avg_wait_time': 0
            }
        database_wait_times[db_key]['total_wait_time'] += stat.wait_time_ms or 0
        database_wait_times[db_key]['wait_count'] += stat.wait_count or 0
    
    # Calculate averages
    for db_data in database_wait_times.values():
        if db_data['wait_count'] > 0:
            db_data['avg_wait_time'] = db_data['total_wait_time'] / db_data['wait_count']
    
    # Sort by total wait time (highest first)
    highest_wait_instances = sorted(
        database_wait_times.values(),
        key=lambda x: x['total_wait_time'],
        reverse=True
    )[:10]
    
    # For trending analysis, we'll use a simple approach based on recent vs older data
    # In a real implementation, you'd want to compare time periods
    trending_up_instances = highest_wait_instances[:5]  # Top 5 for now
    
    return {
        'highest_wait_instances': highest_wait_instances,
        'trending_up_instances': trending_up_instances
    }

def get_latest_metrics_for_server(server):
    """
    Get the latest metrics for a server based on its database type
    """
    db_type = server.database_type.name.lower()
    
    if db_type == 'sqlserver':
        return SQLServerMetrics.objects.filter(server=server).order_by('-timestamp').first()
    elif db_type == 'mysql':
        return MySQLMetrics.objects.filter(server=server).order_by('-timestamp').first()
    elif db_type == 'postgresql':
        return PostgreSQLMetrics.objects.filter(server=server).order_by('-timestamp').first()
    elif db_type == 'mongodb':
        return MongoDBMetrics.objects.filter(server=server).order_by('-timestamp').first()
    else:
        return None

def get_server_connection_info(server, latest_metric):
    """
    Get normalized connection information for any database type
    """
    db_type = server.database_type.name.lower()
    
    if not latest_metric:
        return {'current': 0, 'max': 0, 'percentage': 0}
    
    if db_type == 'sqlserver':
        return {
            'current': getattr(latest_metric, 'user_connections', 0),
            'max': getattr(latest_metric, 'max_connections', 0),
            'percentage': (getattr(latest_metric, 'user_connections', 0) / max(getattr(latest_metric, 'max_connections', 1), 1)) * 100
        }
    elif db_type == 'mysql':
        return {
            'current': getattr(latest_metric, 'threads_connected', 0),
            'max': getattr(latest_metric, 'max_connections', 0),
            'percentage': (getattr(latest_metric, 'threads_connected', 0) / max(getattr(latest_metric, 'max_connections', 1), 1)) * 100
        }
    elif db_type == 'postgresql':
        return {
            'current': getattr(latest_metric, 'active_connections', 0),
            'max': getattr(latest_metric, 'max_connections', 0),
            'percentage': (getattr(latest_metric, 'active_connections', 0) / max(getattr(latest_metric, 'max_connections', 1), 1)) * 100
        }
    elif db_type == 'mongodb':
        return {
            'current': getattr(latest_metric, 'current_connections', 0),
            'max': getattr(latest_metric, 'current_connections', 0) + getattr(latest_metric, 'available_connections', 0),
            'percentage': 0  # MongoDB doesn't have a fixed max connections in the same way
        }
    else:
        return {'current': 0, 'max': 0, 'percentage': 0}

def get_server_cpu_usage(server, latest_metric):
    """
    Get normalized CPU usage for any database type
    """
    db_type = server.database_type.name.lower()
    
    if not latest_metric:
        return 0
    
    if db_type == 'sqlserver':
        return getattr(latest_metric, 'cpu_usage_percent', 0)
    elif db_type in ['mysql', 'postgresql', 'mongodb']:
        # These databases don't directly track system CPU usage
        # Return 0 or implement system-level CPU monitoring if needed
        return 0
    else:
        return 0

def get_server_memory_usage(server, latest_metric):
    """
    Get normalized memory usage for any database type
    """
    db_type = server.database_type.name.lower()
    
    if not latest_metric:
        return {'usage_mb': 0, 'percentage': 0}
    
    if db_type == 'sqlserver':
        return {
            'usage_mb': getattr(latest_metric, 'memory_usage_mb', 0),
            'percentage': getattr(latest_metric, 'memory_percentage_used', 0)
        }
    elif db_type == 'mysql':
        # MySQL doesn't track system memory in our metrics
        return {'usage_mb': 0, 'percentage': 0}
    elif db_type == 'postgresql':
        # PostgreSQL doesn't track system memory in our metrics
        return {'usage_mb': 0, 'percentage': 0}
    elif db_type == 'mongodb':
        return {
            'usage_mb': getattr(latest_metric, 'resident_memory_mb', 0),
            'percentage': 0  # We don't track total system memory for MongoDB
        }
    else:
        return {'usage_mb': 0, 'percentage': 0}

def get_status_summary(servers, time_threshold):
    """
    Get status summary counts for different categories (updated for multi-database support)
    """
    # Get latest metrics for each server based on database type
    latest_metrics = {}
    for server in servers:
        metric = get_latest_metrics_for_server(server)
        if metric:
            latest_metrics[server.id] = metric
    
    # Count instances with issues
    monitoring_count = servers.count()
    wait_time_issues = 0
    tuning_issues = 0
    cpu_issues = 0
    memory_issues = 0
    disk_issues = 0
    session_issues = 0
    
    for server in servers:
        metric = latest_metrics.get(server.id)
        if metric:
            # CPU issues (above 80%) - mainly for SQL Server
            cpu_usage = get_server_cpu_usage(server, metric)
            if cpu_usage and cpu_usage > 80:
                cpu_issues += 1
            
            # Memory issues (above 65%)
            memory_info = get_server_memory_usage(server, metric)
            if memory_info['percentage'] and memory_info['percentage'] > 65:
                memory_issues += 1
            
            # Session issues (above 80% of max connections)
            connection_info = get_server_connection_info(server, metric)
            if connection_info['percentage'] > 80:
                session_issues += 1
    
    # Check for disk space issues
    disk_metrics = DiskSpaceMetrics.objects.filter(
        server__in=servers,
        timestamp__gte=time_threshold
    ).values('server').distinct()
    
    servers_with_disk_issues = set()
    for disk_metric in disk_metrics:
        latest_disk = DiskSpaceMetrics.objects.filter(
            server_id=disk_metric['server']
        ).order_by('-timestamp').first()
        if latest_disk and latest_disk.used_percent > 85:
            servers_with_disk_issues.add(disk_metric['server'])
    
    disk_issues = len(servers_with_disk_issues)
    
    # Check for wait time issues (simplified)
    wait_time_issues = len([s for s in servers if s.status == 'offline'])
    
    # Tuning issues (database-type specific)
    for server in servers:
        metric = latest_metrics.get(server.id)
        if metric:
            db_type = server.database_type.name.lower()
            
            # Check for tuning issues based on database type
            has_tuning_issue = False
            
            if db_type == 'sqlserver' and hasattr(metric, 'buffer_cache_hit_ratio'):
                if metric.buffer_cache_hit_ratio and metric.buffer_cache_hit_ratio < 90:
                    has_tuning_issue = True
            elif db_type == 'mysql' and hasattr(metric, 'slow_queries'):
                if metric.slow_queries and metric.slow_queries > 0:
                    has_tuning_issue = True
            elif db_type == 'postgresql' and hasattr(metric, 'buffer_hit_ratio'):
                if metric.buffer_hit_ratio and metric.buffer_hit_ratio < 90:
                    has_tuning_issue = True
            elif db_type == 'mongodb' and hasattr(metric, 'index_hit_ratio'):
                if metric.index_hit_ratio and metric.index_hit_ratio < 95:
                    has_tuning_issue = True
            
            if has_tuning_issue:
                tuning_issues += 1
    
    return {
        'monitoring': monitoring_count,
        'wait_time': wait_time_issues,
        'tuning': tuning_issues,
        'cpu': cpu_issues,
        'memory': memory_issues,
        'disk': disk_issues,
        'session': session_issues
    }

def get_registered_instances(servers, time_threshold):
    """
    Get detailed information for registered instances
    """
    instances_data = []
    
    for server in servers:
        # Get latest metrics based on database type
        latest_metric = get_latest_metrics_for_server(server)
        
        # Get latest disk metrics
        latest_disk = DiskSpaceMetrics.objects.filter(server=server).order_by('-timestamp').first()
        
        # Get active alerts
        active_alerts = DatabaseAlert.objects.filter(
            server=server,
            status='active'
        ).order_by('-created_at')[:3]
        
        # Determine status indicators
        monitor_status = 'on' if server.status == 'online' else 'off'
        
        # CPU status (normalized across database types)
        cpu_status = 'normal'
        cpu_usage = get_server_cpu_usage(server, latest_metric)
        if cpu_usage:
            if cpu_usage > 90:
                cpu_status = 'critical'
            elif cpu_usage > 80:
                cpu_status = 'warning'
        
        # Memory status (normalized across database types)
        memory_status = 'normal'
        memory_info = get_server_memory_usage(server, latest_metric)
        if memory_info['percentage']:
            if memory_info['percentage'] > 80:
                memory_status = 'critical'
            elif memory_info['percentage'] > 65:
                memory_status = 'warning'
        
        # Disk status
        disk_status = 'normal'
        if latest_disk and latest_disk.used_percent:
            if latest_disk.used_percent > 95:
                disk_status = 'critical'
            elif latest_disk.used_percent > 85:
                disk_status = 'warning'
        
        # Session status (normalized across database types)
        session_status = 'normal'
        connection_info = get_server_connection_info(server, latest_metric)
        if connection_info['percentage']:
            if connection_info['percentage'] > 90:
                session_status = 'critical'
            elif connection_info['percentage'] > 80:
                session_status = 'warning'
        
        # Tuning advisory (database-type specific)
        tuning_advisory = 'None'
        db_type = server.database_type.name.lower()
        
        if latest_metric:
            if db_type == 'sqlserver' and hasattr(latest_metric, 'buffer_cache_hit_ratio'):
                if latest_metric.buffer_cache_hit_ratio < 90:
                    tuning_advisory = 'Buffer Cache Optimization'
            elif db_type == 'mysql' and hasattr(latest_metric, 'slow_queries'):
                if latest_metric.slow_queries > 0:
                    tuning_advisory = 'Query Optimization (Slow Queries)'
            elif db_type == 'postgresql' and hasattr(latest_metric, 'buffer_hit_ratio'):
                if latest_metric.buffer_hit_ratio < 90:
                    tuning_advisory = 'Buffer Pool Optimization'
            elif db_type == 'mongodb' and hasattr(latest_metric, 'index_hit_ratio'):
                if latest_metric.index_hit_ratio < 95:
                    tuning_advisory = 'Index Optimization'
            
            # General advisories based on normalized metrics
            if cpu_usage and cpu_usage > 80:
                tuning_advisory = 'CPU Optimization'
            elif memory_info['percentage'] and memory_info['percentage'] > 65:
                tuning_advisory = 'Memory Optimization'
        
        # Alert type
        alert_type = 'None'
        if active_alerts:
            critical_alerts = [a for a in active_alerts if a.severity == 'critical']
            high_alerts = [a for a in active_alerts if a.severity == 'high']
            if critical_alerts:
                alert_type = 'Critical'
            elif high_alerts:
                alert_type = 'High'
            else:
                alert_type = 'Medium'
        
        instances_data.append({
            'server': server,
            'monitor': monitor_status,
            'database_name': server.name,
            'tuning': tuning_advisory,
            'cpu': cpu_status,
            'memory': memory_status,
            'disk': disk_status,
            'session': session_status,
            'alert_type': alert_type,
            'latest_metric': latest_metric,
            'latest_disk': latest_disk,
            'active_alerts': active_alerts
        })
    
    return instances_data

def get_dashboard_problem_categories(servers, time_threshold):
    """
    Get problem categories summary for dashboard with safe integer handling
    """
    # Get all queries across all servers in last 24 hours
    all_queries = DatabaseQuery.objects.filter(
        server__in=servers,
        last_execution__gte=time_threshold
    )
    
    if not all_queries.exists():
        return None
    
    # Helper function to cap large values safely
    def safe_cap_value(value, max_val=2000000000):  # Cap at 2 billion to be safe
        """Cap values to prevent template integer overflow"""
        if value is None:
            return 0
        return min(int(value), max_val) if value > 0 else 0
    
    # Get top problems by category
    cpu_hogs = all_queries.order_by('-total_cpu_ms')[:3]
    
    # For I/O intensive, we need to manually calculate total_io to avoid F() overflow
    io_queries = []
    for query in all_queries.order_by('-total_reads')[:10]:  # Get more candidates
        total_reads = safe_cap_value(query.total_reads)
        total_writes = safe_cap_value(query.total_writes)
        total_io = total_reads + total_writes
        
        # Create a new attribute for template use
        query.safe_total_reads = total_reads
        query.safe_total_writes = total_writes
        query.safe_total_io = total_io
        
        io_queries.append((query, total_io))
    
    # Sort by total I/O and take top 3
    io_queries.sort(key=lambda x: x[1], reverse=True)
    io_intensive = [item[0] for item in io_queries[:3]]
    
    frequent_queries = all_queries.order_by('-execution_count')[:3]
    long_running = all_queries.order_by('-max_duration_ms')[:3]
    
    # Calculate totals for summary with safe aggregation
    totals_raw = all_queries.aggregate(
        total_cpu=Sum('total_cpu_ms'),
        total_reads=Sum('total_reads'),
        total_writes=Sum('total_writes'),
        total_executions=Sum('execution_count'),
        total_queries=Count('id')
    )
    
    # Apply safe capping to totals
    totals = {
        'total_cpu': safe_cap_value(totals_raw.get('total_cpu')),
        'total_reads': safe_cap_value(totals_raw.get('total_reads')),
        'total_writes': safe_cap_value(totals_raw.get('total_writes')),
        'total_executions': safe_cap_value(totals_raw.get('total_executions')),
        'total_queries': totals_raw.get('total_queries', 0)
    }
    
    return {
        'cpu_hogs': cpu_hogs,
        'io_intensive': io_intensive,
        'frequent_queries': frequent_queries,
        'long_running': long_running,
        'totals': totals,
        'has_data': all_queries.count() > 0
    }

@login_required
def server_list(request):
    """
    List all database servers with filtering and search
    """
    if not request.user.has_database_admin_access():
        messages.error(request, 'Access denied. Database Administrator privileges required.')
        return redirect('dashboard')
    
    # Get servers based on user role
    if request.user.role == 'database_admin':
        servers = DatabaseServer.objects.filter(assigned_admins=request.user, is_active=True)
    else:
        servers = DatabaseServer.objects.filter(is_active=True)
    
    # Apply filters
    status_filter = request.GET.get('status')
    environment_filter = request.GET.get('environment')
    db_type_filter = request.GET.get('db_type')
    search_query = request.GET.get('search')
    issue_filter = request.GET.get('filter')  # For issue-based filtering
    
    if status_filter:
        servers = servers.filter(status=status_filter)
    
    if environment_filter:
        servers = servers.filter(environment=environment_filter)
    
    if db_type_filter:
        servers = servers.filter(database_type_id=db_type_filter)
    
    if search_query:
        servers = servers.filter(
            Q(name__icontains=search_query) |
            Q(hostname__icontains=search_query) |
            Q(description__icontains=search_query)
        )
    
    # Apply issue-based filters (memory_issues, cpu_issues, etc.)
    if issue_filter:
        from django.utils import timezone
        from datetime import timedelta
        time_threshold = timezone.now() - timedelta(hours=24)
        
        servers_with_issues = []
        
        for server in servers:
            metric = SQLServerMetrics.objects.filter(server=server).order_by('-timestamp').first()
            has_issue = False
            
            if metric:
                if issue_filter == 'memory_issues' and metric.memory_percentage_used and metric.memory_percentage_used > 65:
                    has_issue = True
                elif issue_filter == 'cpu_issues' and metric.cpu_usage_percent and metric.cpu_usage_percent > 80:
                    has_issue = True
                elif issue_filter == 'session_issues' and metric.user_connections and metric.max_connections:
                    session_percent = (metric.user_connections / metric.max_connections) * 100
                    if session_percent > 80:
                        has_issue = True
                elif issue_filter == 'tuning_issues' and metric.buffer_cache_hit_ratio and metric.buffer_cache_hit_ratio < 90:
                    has_issue = True
                elif issue_filter == 'disk_issues':
                    # Check disk space metrics
                    latest_disk = DiskSpaceMetrics.objects.filter(server=server).order_by('-timestamp').first()
                    if latest_disk and latest_disk.used_percent > 85:
                        has_issue = True
                elif issue_filter == 'wait_time_issues' and server.status == 'offline':
                    has_issue = True
            
            if has_issue:
                servers_with_issues.append(server.id)
        
        servers = servers.filter(id__in=servers_with_issues)
    
    # Add related data
    servers = servers.select_related('database_type').prefetch_related('databases')
    
    # Get filter options
    database_types = DatabaseType.objects.filter(is_active=True)
    
    context = {
        'servers': servers,
        'database_types': database_types,
        'status_choices': DatabaseServer.SERVER_STATUS_CHOICES,
        'environment_choices': [
            ('production', 'Production'),
            ('staging', 'Staging'),
            ('development', 'Development'),
            ('testing', 'Testing'),
        ],
        'current_filters': {
            'status': status_filter,
            'environment': environment_filter,
            'db_type': db_type_filter,
            'search': search_query,
        }
    }
    
    return render(request, 'database_monitoring/server_list.html', context)

@login_required
def get_dashboard_metrics_api(request):
    """
    API endpoint for real-time dashboard metrics
    """
    if not request.user.has_database_admin_access():
        return JsonResponse({'error': 'Access denied'}, status=403)
    
    # Get user's servers
    if request.user.role == 'database_admin':
        servers = DatabaseServer.objects.filter(assigned_admins=request.user, is_active=True)
    else:
        servers = DatabaseServer.objects.filter(is_active=True)
    
    # Get latest metrics for each server
    server_metrics = []
    for server in servers:
        latest_metric = SQLServerMetrics.objects.filter(server=server).order_by('-timestamp').first()
        if latest_metric:
            server_metrics.append({
                'server_id': str(server.id),
                'server_name': server.name,
                'status': server.status,
                'cpu_usage': latest_metric.cpu_usage_percent,
                'memory_usage_percent': (latest_metric.memory_usage_mb / latest_metric.total_memory_mb) * 100,
                'connections': latest_metric.user_connections,
                'max_connections': latest_metric.max_connections,
                'buffer_cache_hit_ratio': latest_metric.buffer_cache_hit_ratio,
                'last_updated': latest_metric.timestamp.isoformat(),
            })
    
    # Get alert counts
    alert_counts = {
        'critical': DatabaseAlert.objects.filter(server__in=servers, status='active', severity='critical').count(),
        'high': DatabaseAlert.objects.filter(server__in=servers, status='active', severity='high').count(),
        'medium': DatabaseAlert.objects.filter(server__in=servers, status='active', severity='medium').count(),
        'low': DatabaseAlert.objects.filter(server__in=servers, status='active', severity='low').count(),
    }
    
    return JsonResponse({
        'server_metrics': server_metrics,
        'alert_counts': alert_counts,
        'total_servers': servers.count(),
        'online_servers': servers.filter(status='online').count(),
    })

@login_required
def dashboard_metrics_api(request):
    """
    API endpoint for dashboard real-time metrics
    """
    if not request.user.has_database_admin_access():
        return JsonResponse({'error': 'Access denied'}, status=403)
    
    # Get servers based on user role
    if request.user.role == 'database_admin':
        servers = DatabaseServer.objects.filter(assigned_admins=request.user, is_active=True)
    else:
        servers = DatabaseServer.objects.filter(is_active=True)
    
    total_servers = servers.count()
    online_servers = servers.filter(status='online').count()
    critical_alerts = DatabaseAlert.objects.filter(
        server__in=servers,
        status='active',
        severity='critical'
    ).count()
    
    return JsonResponse({
        'total_servers': total_servers,
        'online_servers': online_servers,
        'offline_servers': total_servers - online_servers,
        'critical_alerts': critical_alerts,
        'timestamp': timezone.now().isoformat()
    })

@login_required
def collect_all_metrics_api(request):
    """
    API endpoint to collect metrics from all online servers
    """
    if request.method != 'POST':
        return JsonResponse({'error': 'Method not allowed'}, status=405)
    
    if not request.user.has_database_admin_access():
        return JsonResponse({'error': 'Access denied'}, status=403)
    
    try:
        from database_monitoring.utils import collect_all_metrics
        
        # Get servers based on user role
        if request.user.role == 'database_admin':
            servers = DatabaseServer.objects.filter(assigned_admins=request.user, is_active=True, status__in=['online', 'unknown'])
        else:
            servers = DatabaseServer.objects.filter(is_active=True, status__in=['online', 'unknown'])
        
        if not servers.exists():
            return JsonResponse({
                'success': False,
                'message': 'No online servers found to collect metrics from'
            })
        
        # Collect metrics for all servers
        results = collect_all_metrics()
        
        success_count = sum(1 for r in results if r['success'])
        total_count = len(results)
        total_queries = sum(r.get('queries_collected', 0) for r in results if r['success'])
        
        message = f"📊 Metrics collected from {success_count}/{total_count} servers"
        if total_queries > 0:
            message += f"\n🔍 {total_queries} query performance records collected"
        
        return JsonResponse({
            'success': True,
            'message': message,
            'servers_processed': total_count,
            'servers_successful': success_count,
            'queries_collected': total_queries,
            'timestamp': timezone.now().isoformat()
        })
        
    except Exception as e:
        logger.error(f"Failed to collect metrics for all servers: {str(e)}")
        return JsonResponse({
            'success': False,
            'message': f'Failed to collect metrics: {str(e)}'
        })

@login_required
def disk_space_historical(request, server_id):
    """
    Historical disk space analysis for a specific server
    """
    if not request.user.has_database_admin_access():
        messages.error(request, 'Access denied. Database Administrator privileges required.')
        return redirect('dashboard')
    
    try:
        # Get server
        if request.user.role == 'database_admin':
            server = DatabaseServer.objects.get(id=server_id, assigned_admins=request.user, is_active=True)
        else:
            server = DatabaseServer.objects.get(id=server_id, is_active=True)
    except DatabaseServer.DoesNotExist:
        messages.error(request, 'Server not found or access denied.')
        return redirect('database_monitoring:server_list')
    except Exception as e:
        logger.error(f"Error accessing disk space historical for server {server_id}: {e}")
        messages.error(request, 'An error occurred while accessing the server.')
        return redirect('database_monitoring:server_list')
    
    # Time range selection
    time_ranges = [
        ('1h', 'Last Hour', 1),
        ('6h', 'Last 6 Hours', 6),
        ('24h', 'Last 24 Hours', 24),
        ('7d', 'Last 7 Days', 168),
        ('30d', 'Last 30 Days', 720),
        ('90d', 'Last 90 Days', 2160)
    ]
    
    selected_range = request.GET.get('range', '24h')
    hours = next((hours for _, _, hours in time_ranges if _ == selected_range), 24)
    time_threshold = timezone.now() - timedelta(hours=hours)
    
    # Get disk space metrics for the time period with error handling
    try:
        disk_metrics = DiskSpaceMetrics.objects.filter(
            server=server,
            timestamp__gte=time_threshold
        ).order_by('timestamp')
        
        # Get unique drives with validation
        drives = []
        for drive in disk_metrics.values_list('drive_letter', flat=True).distinct():
            if drive and isinstance(drive, str) and len(drive.strip()) > 0:
                drives.append(drive.strip())
        
        # Prepare data for charts with proper sanitization
        chart_data = {}
        for drive in drives:
            try:
                drive_metrics = disk_metrics.filter(drive_letter=drive).order_by('timestamp')
                
                # Sanitize drive name to ensure it's a valid string
                safe_drive = str(drive).strip() if drive else 'Unknown'
                
                # Validate and sanitize data
                timestamps = []
                used_percent = []
                free_percent = []
                used_gb = []
                available_gb = []
                total_gb = []
                
                for m in drive_metrics:
                    try:
                        # Validate timestamp
                        if m.timestamp:
                            timestamps.append(m.timestamp.isoformat())
                        
                        # Validate numeric fields
                        used_percent.append(float(m.used_percent) if m.used_percent is not None and m.used_percent >= 0 else 0.0)
                        free_percent.append(float(m.free_percent) if m.free_percent is not None and m.free_percent >= 0 else 0.0)
                        used_gb.append(float(m.used_space_gb) if m.used_space_gb is not None and m.used_space_gb >= 0 else 0.0)
                        available_gb.append(float(m.available_space_gb) if m.available_space_gb is not None and m.available_space_gb >= 0 else 0.0)
                        total_gb.append(float(m.total_space_gb) if m.total_space_gb is not None and m.total_space_gb >= 0 else 0.0)
                    except (ValueError, TypeError) as e:
                        logger.warning(f"Invalid data in disk metrics for drive {drive}: {e}")
                        continue
                
                if timestamps:  # Only add if we have valid data
                    chart_data[safe_drive] = {
                        'timestamps': timestamps,
                        'used_percent': used_percent,
                        'free_percent': free_percent,
                        'used_gb': used_gb,
                        'available_gb': available_gb,
                        'total_gb': total_gb,
                    }
                    
            except Exception as e:
                logger.error(f"Error processing drive {drive}: {e}")
                continue
                
    except Exception as e:
        logger.error(f"Error retrieving disk metrics: {e}")
        disk_metrics = DiskSpaceMetrics.objects.none()
        drives = []
        chart_data = {}
    
    # Get summary statistics with error handling
    latest_metrics = {}
    for drive in drives:
        try:
            latest = disk_metrics.filter(drive_letter=drive).order_by('-timestamp').first()
            if latest:
                latest_metrics[drive] = {
                    'total_gb': float(latest.total_space_gb) if latest.total_space_gb is not None else 0.0,
                    'used_gb': float(latest.used_space_gb) if latest.used_space_gb is not None else 0.0,
                    'available_gb': float(latest.available_space_gb) if latest.available_space_gb is not None else 0.0,
                    'used_percent': float(latest.used_percent) if latest.used_percent is not None else 0.0,
                    'free_percent': float(latest.free_percent) if latest.free_percent is not None else 0.0,
                    'file_system': str(latest.file_system_type) if latest.file_system_type else 'Unknown',
                    'is_system_drive': bool(latest.is_system_drive),
                    'is_database_drive': bool(latest.is_database_drive),
                    'last_updated': latest.timestamp
                }
        except Exception as e:
            logger.error(f"Error processing latest metrics for drive {drive}: {e}")
            continue
    
    # Safely serialize chart data with error handling
    try:
        chart_data_json = json.dumps(chart_data, ensure_ascii=False, default=str)
    except (TypeError, ValueError) as e:
        logger.error(f"Failed to serialize chart data: {e}")
        chart_data_json = json.dumps({})
    
    context = {
        'server': server,
        'time_ranges': time_ranges,
        'selected_range': selected_range,
        'time_threshold': time_threshold,
        'chart_data': chart_data_json,
        'latest_metrics': latest_metrics,
        'drives': list(drives),
        'total_data_points': disk_metrics.count()
    }
    
    try:
        return render(request, 'database_monitoring/disk_space_historical.html', context)
    except Exception as e:
        logger.error(f"Error rendering disk space historical template: {e}")
        messages.error(request, 'An error occurred while displaying the historical data.')
        return redirect('database_monitoring:sqlserver_detail', server_id=server.id)

@login_required
def disk_space_historical_api(request, server_id):
    """
    API endpoint for disk space historical data
    """
    if not request.user.has_database_admin_access():
        return JsonResponse({'error': 'Access denied'}, status=403)
    
    try:
        # Get server
        if request.user.role == 'database_admin':
            server = DatabaseServer.objects.get(id=server_id, assigned_admins=request.user, is_active=True)
        else:
            server = DatabaseServer.objects.get(id=server_id, is_active=True)
    except DatabaseServer.DoesNotExist:
        return JsonResponse({'error': 'Server not found'}, status=404)
    
    # Time range
    range_param = request.GET.get('range', '24h')
    hours_map = {'1h': 1, '6h': 6, '24h': 24, '7d': 168, '30d': 720, '90d': 2160}
    hours = hours_map.get(range_param, 24)
    time_threshold = timezone.now() - timedelta(hours=hours)
    
    # Get disk space metrics
    disk_metrics = DiskSpaceMetrics.objects.filter(
        server=server,
        timestamp__gte=time_threshold
    ).order_by('timestamp')
    
    # Group by drive
    drives_data = {}
    for drive in disk_metrics.values_list('drive_letter', flat=True).distinct():
        drive_metrics = disk_metrics.filter(drive_letter=drive).order_by('timestamp')
        
        drives_data[drive] = {
            'timestamps': [m.timestamp.isoformat() for m in drive_metrics],
            'used_percent': [m.used_percent for m in drive_metrics],
            'free_percent': [m.free_percent for m in drive_metrics],
            'used_gb': [m.used_space_gb for m in drive_metrics],
            'available_gb': [m.available_space_gb for m in drive_metrics],
            'total_gb': [m.total_space_gb for m in drive_metrics],
        }
    
    return JsonResponse({
        'drives': drives_data,
        'total_data_points': disk_metrics.count(),
        'time_range': range_param
    }) 