import logging
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.db.models import Avg, Max, Min, Count, Q
from django.utils import timezone
from datetime import timedelta, datetime
from ..models import DatabaseServer, SQLServerMetrics, DatabaseAlert, DatabaseQuery
from ..utils import to_ist_timestamp, get_current_ist_time
import json

logger = logging.getLogger(__name__)

@login_required
def historical_dashboard(request):
    """
    Historical dashboard view with single server selection
    """
    if not request.user.has_database_admin_access():
        return redirect('database_monitoring:dashboard')
    
    # Get user's servers
    if request.user.role == 'database_admin':
        servers = DatabaseServer.objects.filter(assigned_admins=request.user, is_active=True)
    else:
        servers = DatabaseServer.objects.filter(is_active=True)
    
    # Get selected server from URL parameter
    selected_server_id = request.GET.get('server')
    selected_server = None
    
    if selected_server_id:
        try:
            selected_server = DatabaseServer.objects.get(id=selected_server_id, is_active=True)
            # Check permissions for database admins
            if request.user.role == 'database_admin' and not request.user.has_admin_access():
                if request.user not in selected_server.assigned_admins.all():
                    selected_server = None
        except DatabaseServer.DoesNotExist:
            selected_server = None
    
    # If no server selected, use the first available server
    if not selected_server and servers.exists():
        selected_server = servers.first()
    
    # Get time range from URL parameter
    range_param = request.GET.get('range', '24h')
    
    # Map range to hours
    range_hours_map = {
        '1h': 1,
        '6h': 6,
        '24h': 24,
        '7d': 168,
        '30d': 720,
        '90d': 2160,
    }
    
    hours = range_hours_map.get(range_param, 24)
    time_threshold = timezone.now() - timedelta(hours=hours)
    
    # Get metrics for selected server only
    metrics_summary = {}
    alert_trends = []
    
    if selected_server:
        metrics = SQLServerMetrics.objects.filter(
            server=selected_server,
            timestamp__gte=time_threshold
        ).order_by('timestamp')
        
        if metrics.exists():
            cpu_values = [m.cpu_usage_percent or 0 for m in metrics]
            memory_values = []
            connection_values = [m.user_connections or 0 for m in metrics]
            buffer_values = [m.buffer_cache_hit_ratio or 0 for m in metrics]
            
            # Calculate memory percentage for each metric
            for m in metrics:
                memory_percent = getattr(m, 'memory_percentage_used', None)
                if memory_percent is not None:
                    memory_values.append(memory_percent)
                else:
                    # Calculate from OS-level fields if not stored
                    total_memory = getattr(m, 'total_memory_mb', 0) or 0
                    available_memory = getattr(m, 'available_physical_memory_mb', 0) or 0
                    if total_memory > 0:
                        calculated_percent = 100 - (available_memory / total_memory * 100)
                        memory_values.append(calculated_percent)
                    else:
                        memory_values.append(0)
            
            metrics_summary = {
                'avg_cpu': sum(cpu_values) / len(cpu_values) if cpu_values else 0,
                'max_cpu': max(cpu_values) if cpu_values else 0,
                'avg_memory': sum(memory_values) / len(memory_values) if memory_values else 0,
                'max_memory': max(memory_values) if memory_values else 0,
                'avg_connections': sum(connection_values) / len(connection_values) if connection_values else 0,
                'max_connections': max(connection_values) if connection_values else 0,
                'avg_buffer_cache': sum(buffer_values) / len(buffer_values) if buffer_values else 0,
                'min_buffer_cache': min(buffer_values) if buffer_values else 0,
            }
        
        # Get alerts for selected server
        alerts = DatabaseAlert.objects.filter(
            server=selected_server,
            created_at__gte=time_threshold
        ).order_by('-created_at')
        
        # Group alerts by severity
        alert_counts = {}
        for alert in alerts:
            severity = alert.severity
            alert_counts[severity] = alert_counts.get(severity, 0) + 1
        
        alert_trends = [
            {'severity': severity, 'count': count}
            for severity, count in alert_counts.items()
        ]
    
    context = {
        'servers': servers,
        'selected_server': selected_server,
        'selected_range': range_param,
        'time_threshold': time_threshold,
        'metrics_summary': metrics_summary,
        'alert_trends': alert_trends,
        'time_ranges': [
            ('1h', '1 Hour', 1),
            ('6h', '6 Hours', 6),
            ('24h', '24 Hours', 24),
            ('7d', '7 Days', 168),
            ('30d', '30 Days', 720),
            ('90d', '90 Days', 2160),
        ]
    }
    
    return render(request, 'database_monitoring/historical_dashboard.html', context)

@login_required
def server_historical_detail(request, server_id):
    """
    Detailed historical view for a specific server
    """
    if not request.user.has_database_admin_access():
        return redirect('dashboard')
    
    server = get_object_or_404(DatabaseServer, id=server_id)
    
    # Check access permissions
    if request.user.role == 'database_admin' and request.user not in server.assigned_admins.all():
        return redirect('database_monitoring:dashboard')
    
    # Time range
    hours = int(request.GET.get('hours', 24))
    time_threshold = timezone.now() - timedelta(hours=hours)
    
    # Historical metrics
    metrics = SQLServerMetrics.objects.filter(
        server=server,
        timestamp__gte=time_threshold
    ).order_by('timestamp')
    
    # Metrics summary
    metrics_summary = metrics.aggregate(
        total_records=Count('id'),
        avg_cpu=Avg('cpu_usage_percent'),
        max_cpu=Max('cpu_usage_percent'),
        min_cpu=Min('cpu_usage_percent'),
        avg_memory_mb=Avg('memory_usage_mb'),
        max_memory_mb=Max('memory_usage_mb'),
        avg_memory_percent=Avg('memory_percentage_used'),
        max_memory_percent=Max('memory_percentage_used'),
        avg_connections=Avg('user_connections'),
        max_connections=Max('user_connections'),
        avg_buffer_cache=Avg('buffer_cache_hit_ratio'),
        min_buffer_cache=Min('buffer_cache_hit_ratio'),
        avg_page_reads=Avg('page_reads_per_sec'),
        avg_page_writes=Avg('page_writes_per_sec'),
    )
    
    # Recent alerts for this server
    recent_alerts = DatabaseAlert.objects.filter(
        server=server,
        created_at__gte=time_threshold
    ).order_by('-created_at')[:20]
    
    # Query performance (if available)
    slow_queries = DatabaseQuery.objects.filter(
        server=server,
        last_execution__gte=time_threshold
    ).order_by('-avg_duration_ms')[:10]
    
    context = {
        'server': server,
        'hours': hours,
        'metrics_summary': metrics_summary,
        'recent_alerts': recent_alerts,
        'slow_queries': slow_queries,
        'metrics_count': metrics.count(),
        'time_threshold': time_threshold,
    }
    
    return render(request, 'database_monitoring/server_historical_detail.html', context)

@login_required
def historical_metrics_api(request, server_id):
    """
    API endpoint for historical metrics data (for charts)
    """
    if not request.user.has_database_admin_access():
        return JsonResponse({'error': 'Access denied'}, status=403)
    
    server = get_object_or_404(DatabaseServer, id=server_id)
    
    # Check access permissions
    if request.user.role == 'database_admin' and request.user not in server.assigned_admins.all():
        return JsonResponse({'error': 'Access denied'}, status=403)
    
    hours = int(request.GET.get('hours', 24))
    time_threshold = timezone.now() - timedelta(hours=hours)
    
    # Get metrics from stored historical data (same as live dashboard)
    metrics = SQLServerMetrics.objects.filter(
        server=server,
        timestamp__gte=time_threshold
    ).order_by('timestamp').values(
        'timestamp',
        'cpu_usage_percent',
        'memory_usage_mb',
        'total_memory_mb',
        'available_physical_memory_mb',
        'memory_percentage_used',
        'user_connections',
        'buffer_cache_hit_ratio',
        'page_reads_per_sec',
        'page_writes_per_sec',
        'page_life_expectancy'
    )
    
    # Format data for charts (same logic as live dashboard)
    data = {
        'timestamps': [],
        'cpu_usage': [],
        'memory_usage_percent': [],
        'memory_usage_mb': [],
        'total_memory_mb': [],
        'connections': [],
        'buffer_cache_hit_ratio': [],
        'page_life_expectancy': [],
        'io_performance': {
            'page_reads': [],
            'page_writes': []
        }
    }
    
    for metric in metrics:
        # Use consistent timezone-aware timestamp formatting
        timestamp = metric['timestamp']
        if timestamp.tzinfo is None:
            from django.utils import timezone as django_timezone
            from datetime import timezone as dt_timezone
            aware_timestamp = django_timezone.make_aware(timestamp, dt_timezone.utc)
            data['timestamps'].append(aware_timestamp.isoformat().replace('+00:00', 'Z'))
        else:
            data['timestamps'].append(timestamp.isoformat().replace('+00:00', 'Z'))
        data['cpu_usage'].append(float(metric['cpu_usage_percent'] or 0))
        
        # Use OS-level memory fields (same as live dashboard)
        total_memory = metric['total_memory_mb'] or 0
        available_memory = metric['available_physical_memory_mb'] or 0
        used_memory = total_memory - available_memory
        
        data['memory_usage_mb'].append(float(used_memory))
        data['total_memory_mb'].append(float(total_memory))
        
        # Use stored memory_percentage_used or calculate if not available
        memory_percent = metric['memory_percentage_used']
        if memory_percent is None:
            if total_memory > 0:
                memory_percent = 100 - (available_memory / total_memory * 100)
            else:
                memory_percent = 0
        data['memory_usage_percent'].append(float(memory_percent))
        
        data['connections'].append(int(metric['user_connections'] or 0))
        data['buffer_cache_hit_ratio'].append(float(metric['buffer_cache_hit_ratio'] or 0))
        data['page_life_expectancy'].append(float(metric['page_life_expectancy'] or 0))
        data['io_performance']['page_reads'].append(float(metric['page_reads_per_sec'] or 0))
        data['io_performance']['page_writes'].append(float(metric['page_writes_per_sec'] or 0))
    
    return JsonResponse(data)

@login_required
def export_historical_data(request, server_id):
    """
    Export historical data as CSV
    """
    if not request.user.has_database_admin_access():
        return JsonResponse({'error': 'Access denied'}, status=403)
    
    import csv
    from django.http import HttpResponse
    
    server = get_object_or_404(DatabaseServer, id=server_id)
    hours = int(request.GET.get('hours', 24))
    time_threshold = timezone.now() - timedelta(hours=hours)
    
    # Create CSV response
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="{server.name}_metrics_{hours}h.csv"'
    
    writer = csv.writer(response)
    writer.writerow([
        'Timestamp', 'CPU Usage %', 'Memory Usage MB', 'Total Memory MB', 
        'Available Memory MB', 'Memory Usage %', 'User Connections', 'Buffer Cache Hit %',
        'Page Reads/sec', 'Page Writes/sec', 'Batch Requests/sec', 'Page Life Expectancy'
    ])
    
    metrics = SQLServerMetrics.objects.filter(
        server=server,
        timestamp__gte=time_threshold
    ).order_by('timestamp')
    
    for metric in metrics:
        # Use OS-level memory fields (same as live dashboard)
        total_memory = getattr(metric, 'total_memory_mb', 0) or 0
        available_memory = getattr(metric, 'available_physical_memory_mb', 0) or 0
        used_memory = total_memory - available_memory
        
        # Use stored memory_percentage_used or calculate if not available
        memory_percent = getattr(metric, 'memory_percentage_used', None)
        if memory_percent is None:
            if total_memory > 0:
                memory_percent = 100 - (available_memory / total_memory * 100)
            else:
                memory_percent = 0
        
        writer.writerow([
            metric.timestamp,
            metric.cpu_usage_percent or 0,
            used_memory,
            total_memory,
            available_memory,
            f"{memory_percent:.2f}",
            metric.user_connections or 0,
            metric.buffer_cache_hit_ratio or 0,
            metric.page_reads_per_sec or 0,
            metric.page_writes_per_sec or 0,
            metric.batch_requests_per_sec or 0,
            metric.page_life_expectancy or 0
        ])
    
    return response

@login_required
def historical_dashboard_api(request):
    """
    API endpoint for historical dashboard data (for selected server)
    """
    if not request.user.has_database_admin_access():
        return JsonResponse({'error': 'Access denied'}, status=403)
    
    # Get user's servers
    if request.user.role == 'database_admin':
        servers = DatabaseServer.objects.filter(assigned_admins=request.user, is_active=True)
    else:
        servers = DatabaseServer.objects.filter(is_active=True)
    
    # Get selected server from URL parameter
    selected_server_id = request.GET.get('server')
    selected_server = None
    
    if selected_server_id:
        try:
            selected_server = DatabaseServer.objects.get(id=selected_server_id, is_active=True)
            # Check permissions for database admins
            if request.user.role == 'database_admin' and not request.user.has_admin_access():
                if request.user not in selected_server.assigned_admins.all():
                    return JsonResponse({'error': 'Access denied'}, status=403)
        except DatabaseServer.DoesNotExist:
            return JsonResponse({'error': 'Server not found'}, status=404)
    
    # If no server selected, use the first available server
    if not selected_server and servers.exists():
        selected_server = servers.first()
    
    if not selected_server:
        return JsonResponse({'error': 'No servers available'}, status=404)
    
    # Get time range from URL parameter
    range_param = request.GET.get('range', '24h')
    
    # Map range to hours
    range_hours_map = {
        '1h': 1,
        '6h': 6,
        '24h': 24,
        '7d': 168,
        '30d': 720,
        '90d': 2160,
    }
    
    hours = range_hours_map.get(range_param, 24)
    time_threshold = timezone.now() - timedelta(hours=hours)
    
    # Get metrics for selected server only
    metrics = SQLServerMetrics.objects.filter(
        server=selected_server,
        timestamp__gte=time_threshold
    ).order_by('timestamp').values(
        'timestamp',
        'cpu_usage_percent',
        'memory_usage_mb',
        'total_memory_mb',
        'available_physical_memory_mb',
        'memory_percentage_used',
        'user_connections',
        'buffer_cache_hit_ratio'
    )
    
    # Aggregate data by time intervals
    if hours <= 6:
        # For short periods, show data every 5 minutes
        interval_minutes = 5
    elif hours <= 24:
        # For 1 day, show data every 30 minutes
        interval_minutes = 30
    elif hours <= 168:
        # For 1 week, show data every 2 hours
        interval_minutes = 120
    else:
        # For longer periods, show data every 6 hours
        interval_minutes = 360
    
    # Group data by intervals
    from collections import defaultdict
    import math
    
    grouped_data = defaultdict(list)
    
    for metric in metrics:
        # Round timestamp to interval
        timestamp = metric['timestamp']
        interval_start = timestamp.replace(
            minute=(timestamp.minute // interval_minutes) * interval_minutes,
            second=0,
            microsecond=0
        )
        grouped_data[interval_start].append(metric)
    
    # Calculate averages for each interval
    result_data = {
        'server_name': selected_server.name,
        'server_id': str(selected_server.id),
        'timestamps': [],
        'cpu_usage': [],
        'memory_usage_percent': [],
        'connections': [],
        'buffer_cache_hit_ratio': []
    }
    
    for interval_time in sorted(grouped_data.keys()):
        metrics_in_interval = grouped_data[interval_time]
        
        if metrics_in_interval:
            # Calculate averages
            avg_cpu = sum(m['cpu_usage_percent'] or 0 for m in metrics_in_interval) / len(metrics_in_interval)
            
            # Use OS-level memory calculation (same as live dashboard)
            avg_memory_percent = 0
            memory_percent_sum = 0
            valid_memory_count = 0
            
            for m in metrics_in_interval:
                memory_percent = m['memory_percentage_used']
                if memory_percent is not None:
                    memory_percent_sum += memory_percent
                    valid_memory_count += 1
                else:
                    # Calculate from OS-level fields if not stored
                    total_memory = m['total_memory_mb'] or 0
                    available_memory = m['available_physical_memory_mb'] or 0
                    if total_memory > 0:
                        calculated_percent = 100 - (available_memory / total_memory * 100)
                        memory_percent_sum += calculated_percent
                        valid_memory_count += 1
            
            if valid_memory_count > 0:
                avg_memory_percent = memory_percent_sum / valid_memory_count
            
            avg_connections = sum(m['user_connections'] or 0 for m in metrics_in_interval) / len(metrics_in_interval)
            avg_buffer_cache = sum(m['buffer_cache_hit_ratio'] or 0 for m in metrics_in_interval) / len(metrics_in_interval)
            
            result_data['timestamps'].append(interval_time.isoformat())
            result_data['cpu_usage'].append(round(avg_cpu, 1))
            result_data['memory_usage_percent'].append(round(avg_memory_percent, 1))
            result_data['connections'].append(round(avg_connections, 0))
            result_data['buffer_cache_hit_ratio'].append(round(avg_buffer_cache, 1))
    
    # Add detailed connection data by database for the selected server
    if result_data['timestamps']:
        try:
            from .utils import SQLServerConnector
            connector = SQLServerConnector(selected_server)
            detailed_connections = connector.get_connection_counts_by_database()
            
            # Calculate total from detailed data
            total_detailed_connections = sum(item['count'] for item in detailed_connections)
            
            result_data['detailed_connections'] = {
                'total': total_detailed_connections,
                'by_database': detailed_connections
            }
        except Exception as e:
            # If detailed connection data fails, continue with basic data
            result_data['detailed_connections'] = {
                'total': result_data['connections'][-1] if result_data['connections'] else 0,
                'by_database': []
            }
    
    return JsonResponse(result_data)

@login_required
def server_historical_dashboard_api(request, server_id):
    """
    API endpoint for server-specific historical dashboard data
    """
    if not request.user.has_database_admin_access():
        return JsonResponse({'error': 'Access denied'}, status=403)
    
    # Get the specific server
    server = get_object_or_404(DatabaseServer, id=server_id)
    
    # Check permissions for database admins
    if request.user.role == 'database_admin' and not request.user.has_admin_access():
        if request.user not in server.assigned_admins.all():
            return JsonResponse({'error': 'Access denied'}, status=403)
    
    # Get time range from URL parameter
    range_param = request.GET.get('range', '24h')
    
    # Map range to hours
    range_hours_map = {
        '1h': 1,
        '6h': 6,
        '24h': 24,
        '7d': 168,
        '30d': 720,
        '90d': 2160,
    }
    
    hours = range_hours_map.get(range_param, 24)
    time_threshold = timezone.now() - timedelta(hours=hours)
    
    # Get metrics for this specific server only
    metrics = SQLServerMetrics.objects.filter(
        server=server,
        timestamp__gte=time_threshold
    ).order_by('timestamp').values(
        'timestamp',
        'cpu_usage_percent',
        'memory_usage_mb',
        'total_memory_mb',
        'available_physical_memory_mb',
        'memory_percentage_used',
        'user_connections',
        'buffer_cache_hit_ratio'
    )
    
    # Aggregate data by time intervals
    if hours <= 6:
        # For short periods, show data every 5 minutes
        interval_minutes = 5
    elif hours <= 24:
        # For 1 day, show data every 30 minutes
        interval_minutes = 30
    elif hours <= 168:
        # For 1 week, show data every 2 hours
        interval_minutes = 120
    else:
        # For longer periods, show data every 6 hours
        interval_minutes = 360
    
    # Group data by intervals
    from collections import defaultdict
    import math
    
    grouped_data = defaultdict(list)
    
    for metric in metrics:
        # Round timestamp to interval
        timestamp = metric['timestamp']
        interval_start = timestamp.replace(
            minute=(timestamp.minute // interval_minutes) * interval_minutes,
            second=0,
            microsecond=0
        )
        grouped_data[interval_start].append(metric)
    
    # Calculate averages for each interval
    result_data = {
        'server_name': server.name,
        'server_id': str(server.id),
        'timestamps': [],
        'cpu_usage': [],
        'memory_usage_percent': [],
        'connections': [],
        'buffer_cache_hit_ratio': []
    }
    
    for interval_time in sorted(grouped_data.keys()):
        metrics_in_interval = grouped_data[interval_time]
        
        if metrics_in_interval:
            # Calculate averages
            avg_cpu = sum(m['cpu_usage_percent'] or 0 for m in metrics_in_interval) / len(metrics_in_interval)
            
            # Use OS-level memory calculation (same as live dashboard)
            avg_memory_percent = 0
            memory_percent_sum = 0
            valid_memory_count = 0
            
            for m in metrics_in_interval:
                memory_percent = m['memory_percentage_used']
                if memory_percent is not None:
                    memory_percent_sum += memory_percent
                    valid_memory_count += 1
                else:
                    # Calculate from OS-level fields if not stored
                    total_memory = m['total_memory_mb'] or 0
                    available_memory = m['available_physical_memory_mb'] or 0
                    if total_memory > 0:
                        calculated_percent = 100 - (available_memory / total_memory * 100)
                        memory_percent_sum += calculated_percent
                        valid_memory_count += 1
            
            if valid_memory_count > 0:
                avg_memory_percent = memory_percent_sum / valid_memory_count
            
            avg_connections = sum(m['user_connections'] or 0 for m in metrics_in_interval) / len(metrics_in_interval)
            avg_buffer_cache = sum(m['buffer_cache_hit_ratio'] or 0 for m in metrics_in_interval) / len(metrics_in_interval)
            
            result_data['timestamps'].append(to_ist_timestamp(interval_time))
            result_data['cpu_usage'].append(round(avg_cpu, 1))
            result_data['memory_usage_percent'].append(round(avg_memory_percent, 1))
            result_data['connections'].append(round(avg_connections, 0))
            result_data['buffer_cache_hit_ratio'].append(round(avg_buffer_cache, 1))
    
    # Add detailed connection data by database for this server
    if result_data['timestamps']:
        try:
            from .utils import SQLServerConnector
            connector = SQLServerConnector(server)
            detailed_connections = connector.get_connection_counts_by_database()
            
            # Calculate total from detailed data
            total_detailed_connections = sum(item['count'] for item in detailed_connections)
            
            result_data['detailed_connections'] = {
                'total': total_detailed_connections,
                'by_database': detailed_connections
            }
        except Exception as e:
            # If detailed connection data fails, continue with basic data
            result_data['detailed_connections'] = {
                'total': result_data['connections'][-1] if result_data['connections'] else 0,
                'by_database': []
            }
    
    return JsonResponse(result_data)

@login_required
def server_historical_dashboard(request, server_id):
    """
    Server-specific historical dashboard view
    """
    if not request.user.has_database_admin_access():
        return redirect('database_monitoring:dashboard')
    
    # Get the specific server
    server = get_object_or_404(DatabaseServer, id=server_id)
    
    # Debug: Check if server object has any issues
    try:
        server_name = str(server.name)
        server_hostname = str(server.hostname)
        server_port = str(server.port)
    except Exception as e:
        logger.error(f"Error accessing server fields: {e}")
        raise
    
    # Check permissions for database admins
    if request.user.role == 'database_admin' and not request.user.has_admin_access():
        if request.user not in server.assigned_admins.all():
            return redirect('database_monitoring:dashboard')
    
    # Get time range from URL parameter
    range_param = request.GET.get('range', '24h')
    
    # Map range to hours
    range_hours_map = {
        '1h': 1,
        '6h': 6,
        '24h': 24,
        '7d': 168,
        '30d': 720,
        '90d': 2160,
    }
    
    hours = range_hours_map.get(range_param, 24)
    time_threshold = timezone.now() - timedelta(hours=hours)
    
    # Get metrics for this specific server only
    try:
        metrics = SQLServerMetrics.objects.filter(
            server=server,
            timestamp__gte=time_threshold
        ).order_by('timestamp')
        logger.info(f"Successfully queried {metrics.count()} metrics for server {server.name}")
    except Exception as e:
        logger.error(f"Error querying metrics: {e}")
        metrics = SQLServerMetrics.objects.none()
    
    # Debug: Test if the issue is with the metrics query
    try:
        # Test accessing a single metric to see if there's binary data
        if metrics.exists():
            first_metric = metrics.first()
            logger.info(f"First metric accessed successfully: {first_metric.id}")
    except Exception as e:
        logger.error(f"Error accessing first metric: {e}")
        raise
    
    # Calculate summary statistics
    if metrics.exists():
        cpu_values = [m.cpu_usage_percent or 0 for m in metrics]
        memory_values = []
        connection_values = [m.user_connections or 0 for m in metrics]
        buffer_values = [m.buffer_cache_hit_ratio or 0 for m in metrics]
        
        # Calculate memory percentage for each metric
        for m in metrics:
            memory_percent = getattr(m, 'memory_percentage_used', None)
            if memory_percent is not None:
                memory_values.append(memory_percent)
            else:
                # Calculate from OS-level fields if not stored
                total_memory = getattr(m, 'total_memory_mb', 0) or 0
                available_memory = getattr(m, 'available_physical_memory_mb', 0) or 0
                if total_memory > 0:
                    calculated_percent = 100 - (available_memory / total_memory * 100)
                    memory_values.append(calculated_percent)
                else:
                    memory_values.append(0)
        
        metrics_summary = {
            'avg_cpu': sum(cpu_values) / len(cpu_values) if cpu_values else 0,
            'max_cpu': max(cpu_values) if cpu_values else 0,
            'avg_memory': sum(memory_values) / len(memory_values) if memory_values else 0,
            'max_memory': max(memory_values) if memory_values else 0,
            'avg_connections': sum(connection_values) / len(connection_values) if connection_values else 0,
            'max_connections': max(connection_values) if connection_values else 0,
            'avg_buffer_cache': sum(buffer_values) / len(buffer_values) if buffer_values else 0,
            'min_buffer_cache': min(buffer_values) if buffer_values else 0,
        }
    else:
        metrics_summary = {
            'avg_cpu': 0, 'max_cpu': 0,
            'avg_memory': 0, 'max_memory': 0,
            'avg_connections': 0, 'max_connections': 0,
            'avg_buffer_cache': 0, 'min_buffer_cache': 0,
        }
    
    context = {
        'server': server,
        'selected_range': range_param,
        'time_threshold': time_threshold,
        'metrics_summary': metrics_summary,
        'time_ranges': [
            ('1h', '1 Hour', 1),
            ('6h', '6 Hours', 6),
            ('24h', '24 Hours', 24),
            ('7d', '7 Days', 168),
            ('30d', '30 Days', 720),
            ('90d', '90 Days', 2160),
        ]
    }
    
    # Debug: Check if server object has any binary data issues
    try:
        # Test accessing all server fields that might be used in template
        test_fields = {
            'name': server.name,
            'hostname': server.hostname,
            'port': server.port,
            'database_type': server.database_type,
            'environment': server.environment,
            'status': server.status,
            'is_active': server.is_active,
        }
        logger.info(f"Server fields accessed successfully: {list(test_fields.keys())}")
    except Exception as e:
        logger.error(f"Error accessing server fields: {e}")
        raise
    
    # Debug: Test if the issue is with the server object itself
    try:
        # Test server object serialization
        server_data = {
            'id': str(server.id),
            'name': server.name,
            'hostname': server.hostname,
            'port': server.port,
            'database_type': server.database_type.name,
            'environment': server.environment,
            'status': server.status,
            'is_active': server.is_active,
        }
        logger.info(f"Server object serialized successfully: {server_data}")
    except Exception as e:
        logger.error(f"Error serializing server object: {e}")
        raise
    
    # Debug: Test template rendering with minimal context
    try:
        return render(request, 'database_monitoring/server_historical_dashboard.html', context)
    except Exception as e:
        logger.error(f"Template rendering error: {e}")
        # Try with minimal context
        minimal_context = {
            'server': server,
            'selected_range': range_param,
            'time_threshold': time_threshold,
            'metrics_summary': metrics_summary,
            'time_ranges': [('24h', '24 Hours', 24)]
        }
        return render(request, 'database_monitoring/server_historical_dashboard.html', minimal_context)

@login_required
def debug_server_json(request, server_id):
    """
    Debug view to test server object serialization and identify Unicode issues
    """
    try:
        server = get_object_or_404(DatabaseServer, id=server_id)
        
        # Test each field individually to identify the problematic one
        data = {}
        
        # Test basic fields
        try:
            data['id'] = str(server.id)
        except Exception as e:
            return JsonResponse({'ok': False, 'error': f'Error with id field: {str(e)}'})
        
        try:
            data['name'] = server.name
        except Exception as e:
            return JsonResponse({'ok': False, 'error': f'Error with name field: {str(e)}'})
        
        try:
            data['hostname'] = server.hostname
        except Exception as e:
            return JsonResponse({'ok': False, 'error': f'Error with hostname field: {str(e)}'})
        
        try:
            data['port'] = server.port
        except Exception as e:
            return JsonResponse({'ok': False, 'error': f'Error with port field: {str(e)}'})
        
        try:
            data['database_type'] = str(server.database_type)
        except Exception as e:
            return JsonResponse({'ok': False, 'error': f'Error with database_type field: {str(e)}'})
        
        try:
            data['environment'] = server.environment
        except Exception as e:
            return JsonResponse({'ok': False, 'error': f'Error with environment field: {str(e)}'})
        
        try:
            data['status'] = server.status
        except Exception as e:
            return JsonResponse({'ok': False, 'error': f'Error with status field: {str(e)}'})
        
        try:
            data['is_active'] = server.is_active
        except Exception as e:
            return JsonResponse({'ok': False, 'error': f'Error with is_active field: {str(e)}'})
        
        return JsonResponse({'ok': True, 'server': data})
        
    except Exception as e:
        return JsonResponse({'ok': False, 'error': f'General error: {str(e)}'})

@login_required
def debug_metrics_json(request, server_id):
    """
    Debug view to test metrics query and identify Unicode issues
    """
    try:
        server = get_object_or_404(DatabaseServer, id=server_id)
        
        # Test metrics query step by step
        from django.utils import timezone
        from datetime import timedelta
        
        time_threshold = timezone.now() - timedelta(hours=24)
        
        try:
            # Test 1: Basic query
            metrics = SQLServerMetrics.objects.filter(
                server=server,
                timestamp__gte=time_threshold
            )
            data = {'metrics_count': metrics.count()}
            
            # Test 2: Access first metric if exists
            if metrics.exists():
                try:
                    first_metric = metrics.first()
                    data['first_metric_id'] = str(first_metric.id)
                    data['first_metric_timestamp'] = str(first_metric.timestamp)
                    
                    # Test each field of the first metric
                    try:
                        data['cpu_usage_percent'] = first_metric.cpu_usage_percent
                    except Exception as e:
                        return JsonResponse({'ok': False, 'error': f'Error with cpu_usage_percent: {str(e)}'})
                    
                    try:
                        data['memory_usage_mb'] = first_metric.memory_usage_mb
                    except Exception as e:
                        return JsonResponse({'ok': False, 'error': f'Error with memory_usage_mb: {str(e)}'})
                    
                    try:
                        data['user_connections'] = first_metric.user_connections
                    except Exception as e:
                        return JsonResponse({'ok': False, 'error': f'Error with user_connections: {str(e)}'})
                    
                    try:
                        data['buffer_cache_hit_ratio'] = first_metric.buffer_cache_hit_ratio
                    except Exception as e:
                        return JsonResponse({'ok': False, 'error': f'Error with buffer_cache_hit_ratio: {str(e)}'})
                    
                    try:
                        data['total_memory_mb'] = first_metric.total_memory_mb
                    except Exception as e:
                        return JsonResponse({'ok': False, 'error': f'Error with total_memory_mb: {str(e)}'})
                    
                    try:
                        data['available_physical_memory_mb'] = first_metric.available_physical_memory_mb
                    except Exception as e:
                        return JsonResponse({'ok': False, 'error': f'Error with available_physical_memory_mb: {str(e)}'})
                    
                    try:
                        data['memory_percentage_used'] = first_metric.memory_percentage_used
                    except Exception as e:
                        return JsonResponse({'ok': False, 'error': f'Error with memory_percentage_used: {str(e)}'})
                    
                except Exception as e:
                    return JsonResponse({'ok': False, 'error': f'Error accessing first metric: {str(e)}'})
            else:
                data['message'] = 'No metrics found for this server'
            
            return JsonResponse({'ok': True, 'data': data})
            
        except Exception as e:
            return JsonResponse({'ok': False, 'error': f'Error with metrics query: {str(e)}'})
        
    except Exception as e:
        return JsonResponse({'ok': False, 'error': f'General error: {str(e)}'})

@login_required
def debug_template_json(request, server_id):
    """
    Debug view to test template rendering and identify Unicode issues
    """
    try:
        server = get_object_or_404(DatabaseServer, id=server_id)
        
        # Recreate the exact context from the failing view
        from django.utils import timezone
        from datetime import timedelta
        
        range_param = '24h'
        hours = 24
        time_threshold = timezone.now() - timedelta(hours=hours)
        
        # Get metrics (same as failing view)
        metrics = SQLServerMetrics.objects.filter(
            server=server,
            timestamp__gte=time_threshold
        ).order_by('timestamp')
        
        # Calculate summary statistics (same as failing view)
        if metrics.exists():
            cpu_values = [m.cpu_usage_percent or 0 for m in metrics]
            memory_values = []
            connection_values = [m.user_connections or 0 for m in metrics]
            buffer_values = [m.buffer_cache_hit_ratio or 0 for m in metrics]
            
            # Calculate memory percentage for each metric
            for m in metrics:
                memory_percent = getattr(m, 'memory_percentage_used', None)
                if memory_percent is not None:
                    memory_values.append(memory_percent)
                else:
                    # Calculate from OS-level fields if not stored
                    total_memory = getattr(m, 'total_memory_mb', 0) or 0
                    available_memory = getattr(m, 'available_physical_memory_mb', 0) or 0
                    if total_memory > 0:
                        calculated_percent = 100 - (available_memory / total_memory * 100)
                        memory_values.append(calculated_percent)
                    else:
                        memory_values.append(0)
            
            metrics_summary = {
                'avg_cpu': sum(cpu_values) / len(cpu_values) if cpu_values else 0,
                'max_cpu': max(cpu_values) if cpu_values else 0,
                'avg_memory': sum(memory_values) / len(memory_values) if memory_values else 0,
                'max_memory': max(memory_values) if memory_values else 0,
                'avg_connections': sum(connection_values) / len(connection_values) if connection_values else 0,
                'max_connections': max(connection_values) if connection_values else 0,
                'avg_buffer_cache': sum(buffer_values) / len(buffer_values) if buffer_values else 0,
                'min_buffer_cache': min(buffer_values) if buffer_values else 0,
            }
        else:
            metrics_summary = {
                'avg_cpu': 0, 'max_cpu': 0,
                'avg_memory': 0, 'max_memory': 0,
                'avg_connections': 0, 'max_connections': 0,
                'avg_buffer_cache': 0, 'min_buffer_cache': 0,
            }
        
        # Create context (same as failing view)
        context = {
            'server': server,
            'selected_range': range_param,
            'time_threshold': time_threshold,
            'metrics_summary': metrics_summary,
            'time_ranges': [
                ('1h', '1 Hour', 1),
                ('6h', '6 Hours', 6),
                ('24h', '24 Hours', 24),
                ('7d', '7 Days', 168),
                ('30d', '30 Days', 720),
                ('90d', '90 Days', 2160),
            ]
        }
        
        # Test template rendering step by step
        try:
            # Test 1: Try to render with minimal template
            from django.template.loader import render_to_string
            from django.template import Template, Context
            
            # Test with a very simple template first
            simple_template = Template("""
            <html>
            <body>
            <h1>{{ server.name }}</h1>
            <p>Host: {{ server.hostname }}</p>
            <p>Port: {{ server.port }}</p>
            </body>
            </html>
            """)
            
            simple_result = simple_template.render(Context(context))
            data = {'simple_template': 'OK', 'simple_result_length': len(simple_result)}
            
            # Test 2: Try to render the actual template
            try:
                actual_result = render_to_string('database_monitoring/server_historical_dashboard.html', context)
                data['actual_template'] = 'OK'
                data['actual_result_length'] = len(actual_result)
            except Exception as e:
                data['actual_template_error'] = str(e)
            
            return JsonResponse({'ok': True, 'data': data})
            
        except Exception as e:
            return JsonResponse({'ok': False, 'error': f'Error with template rendering: {str(e)}'})
        
    except Exception as e:
        return JsonResponse({'ok': False, 'error': f'General error: {str(e)}'}) 