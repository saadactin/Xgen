from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.db.models import Avg, Max, Min, Count, Sum, Q, F
from django.utils import timezone
from datetime import timedelta, datetime
from ..models import DatabaseServer, SQLServerMetrics, DatabaseAlert, DatabaseQuery, DatabaseInstance
from ..utils import to_ist_timestamp, get_current_ist_time
import json

@login_required
def performance_drill_down(request, server_id):
    """
    Detailed drill-down view for performance analysis
    """
    if not request.user.has_database_admin_access():
        return redirect('dashboard')
    
    server = get_object_or_404(DatabaseServer, id=server_id)
    
    # Check access permissions
    if request.user.role == 'database_admin' and request.user not in server.assigned_admins.all():
        return redirect('database_monitoring:dashboard')
    
    # Time range and metric type
    hours = int(request.GET.get('hours', 1))
    metric_type = request.GET.get('metric', 'cpu')  # cpu, memory, io, connections
    time_threshold = timezone.now() - timedelta(hours=hours)
    
    # Get the specific time point for drill-down
    timestamp = request.GET.get('timestamp')
    if timestamp:
        try:
            # Handle different timestamp formats
            if timestamp.endswith('Z'):
                target_time = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
            elif '+' in timestamp or 'T' in timestamp:
                target_time = datetime.fromisoformat(timestamp)
            else:
                # Try parsing as standard datetime string
                target_time = datetime.strptime(timestamp, '%Y-%m-%d %H:%M:%S')
                target_time = timezone.make_aware(target_time)
            
            # Ensure the target time is timezone-aware
            if target_time.tzinfo is None:
                target_time = timezone.make_aware(target_time)
            
            # Convert to current timezone for more intuitive drill-down
            # Create a window around the target time for historical analysis
            time_window_start = target_time - timedelta(minutes=15)  # 15 minutes before
            time_window_end = target_time + timedelta(minutes=15)    # 15 minutes after
            print(f"📊 Using specific timestamp: {target_time}")
            print(f"📊 Time window: {time_window_start} to {time_window_end}")
            print(f"📊 Original timestamp string: {timestamp}")
            print(f"📊 Local time (IST): {target_time.astimezone().strftime('%Y-%m-%d %H:%M:%S %Z')}")
        except Exception as e:
            print(f"📊 Error parsing timestamp '{timestamp}': {e}")
            # Fallback: use current time with warning
            target_time = timezone.now()
            time_window_start = target_time - timedelta(minutes=15)
            time_window_end = target_time + timedelta(minutes=15)
            print(f"📊 Fallback to current time: {target_time}")
    else:
        target_time = None
        time_window_start = time_threshold
        time_window_end = timezone.now()
        print(f"📊 No specific timestamp, using time range: {time_window_start} to {time_window_end}")
    
    # Get server metrics for the historical time period
    if target_time:
        # For historical drill-down, get metrics closest to the target time
        # Look for metrics within 30 minutes of the target time
        search_start = target_time - timedelta(minutes=30)
        search_end = target_time + timedelta(minutes=30)
        
        # Get the closest metric to the target time within the window
        metrics_in_window = SQLServerMetrics.objects.filter(
            server=server,
            timestamp__gte=search_start,
            timestamp__lte=search_end
        )
        
        if metrics_in_window.exists():
            # Find the closest metric to the target time
            closest_metric = None
            min_time_diff = float('inf')
            
            for metric in metrics_in_window:
                time_diff = abs((metric.timestamp - target_time).total_seconds())
                if time_diff < min_time_diff:
                    min_time_diff = time_diff
                    closest_metric = metric
            
            server_metrics = closest_metric
        else:
            server_metrics = None
        
        # If no metrics in the 30-minute window, get the closest one
        if not server_metrics:
            # Get the closest metric before the target time
            server_metrics = SQLServerMetrics.objects.filter(
                server=server,
                timestamp__lte=target_time
            ).order_by('-timestamp').first()
            
            # If still no metrics before, get the closest one after
            if not server_metrics:
                server_metrics = SQLServerMetrics.objects.filter(
                    server=server,
                    timestamp__gte=target_time
                ).order_by('timestamp').first()
        
        print(f"📊 Historical metrics found: {server_metrics.timestamp if server_metrics else 'None'}")
        print(f"📊 Target time: {target_time}")
        if server_metrics:
            print(f"📊 Time difference: {abs((server_metrics.timestamp - target_time).total_seconds() / 60):.1f} minutes")
    else:
        # For current time analysis, get the most recent metrics
        server_metrics = SQLServerMetrics.objects.filter(
            server=server,
            timestamp__gte=time_window_start,
            timestamp__lte=time_window_end
        ).order_by('-timestamp').first()
    
    # Check if we have any real data collected (expand search to broader time range)
    broader_time_threshold = timezone.now() - timedelta(hours=168)  # Check last 7 days
    has_any_data = DatabaseQuery.objects.filter(
        server=server,
        last_execution__gte=broader_time_threshold
    ).exists()
    
    # Check data in specific window
    has_window_data = DatabaseQuery.objects.filter(
        server=server,
        last_execution__gte=time_window_start,
        last_execution__lte=time_window_end
    ).exists()
    
    # If no data in specific window but have recent data, and no specific timestamp was requested,
    # expand the window to show available data
    if not has_window_data and has_any_data and not target_time:
        print(f"📊 No data in specific window, expanding to show available data")
        time_window_start = broader_time_threshold
        time_window_end = timezone.now()
        has_window_data = True
    elif not has_window_data and target_time:
        # For specific timestamp requests, keep the 15-minute window but look for the closest data
        print(f"📊 UPDATED CODE RUNNING - No data in 30-minute window around {target_time}, keeping narrow window")
        
        # Check if there's any data within a reasonable time range (last 24 hours)
        recent_data_exists = DatabaseQuery.objects.filter(
            server=server,
            last_execution__gte=target_time - timedelta(hours=12),
            last_execution__lte=target_time + timedelta(hours=12)
        ).exists()
        
        if recent_data_exists:
            # Keep the 15-minute window but inform user we're showing nearest available data
            print(f"📊 UPDATED: Found recent data within 24 hours, keeping 30-minute analysis window")
            has_window_data = True
        else:
            # No recent data at all - use a broader search but inform the user
            print(f"📊 UPDATED: No recent data found, expanding to last 7 days for analysis")
            time_window_start = target_time - timedelta(days=3)
            time_window_end = target_time + timedelta(days=3)
            has_window_data = DatabaseQuery.objects.filter(
                server=server,
                last_execution__gte=time_window_start,
                last_execution__lte=time_window_end
            ).exists()
    
    if not has_any_data:
        # No live data available - show helpful message
        context = {
            'server': server,
            'metric_type': metric_type,
            'hours': hours,
            'time_window_start': time_window_start,
            'time_window_end': time_window_end,
            'has_live_data': False,
            'message': 'No live query data available. Please ensure your database connection is working and collect metrics.',
            'current_metrics': server_metrics
        }
        return render(request, 'database_monitoring/performance_drill_down.html', context)
    
    # Get detailed query analysis based on metric type
    # For historical drill-down, use a broader time window around the target time
    if target_time:
        # Use a 60-minute window around the target time for historical analysis
        historical_start = target_time - timedelta(minutes=30)
        historical_end = target_time + timedelta(minutes=30)
        print(f"📊 Historical query analysis window: {historical_start} to {historical_end} (60-minute window)")
        
        # Try 60-minute window first
        query_analysis = get_query_analysis_by_metric(server, metric_type, historical_start, historical_end)
        top_queries = get_top_queries_by_metric(server, metric_type, historical_start, historical_end)
        resource_breakdown = get_resource_breakdown(server, historical_start, historical_end)
        session_analysis = get_session_analysis(server, historical_start, historical_end)
        
        # If no queries found in 60-minute window, expand to 2 hours
        if not query_analysis and not top_queries['queries']:
            print(f"📊 No queries in 60-minute window, expanding to 2-hour window")
            historical_start = target_time - timedelta(hours=1)
            historical_end = target_time + timedelta(hours=1)
            
            query_analysis = get_query_analysis_by_metric(server, metric_type, historical_start, historical_end)
            top_queries = get_top_queries_by_metric(server, metric_type, historical_start, historical_end)
            resource_breakdown = get_resource_breakdown(server, historical_start, historical_end)
            session_analysis = get_session_analysis(server, historical_start, historical_end)
            
            # If still no queries, expand to 4 hours
            if not query_analysis and not top_queries['queries']:
                print(f"📊 No queries in 2-hour window, expanding to 4-hour window")
                historical_start = target_time - timedelta(hours=2)
                historical_end = target_time + timedelta(hours=2)
                
                query_analysis = get_query_analysis_by_metric(server, metric_type, historical_start, historical_end)
                top_queries = get_top_queries_by_metric(server, metric_type, historical_start, historical_end)
                resource_breakdown = get_resource_breakdown(server, historical_start, historical_end)
                session_analysis = get_session_analysis(server, historical_start, historical_end)
    else:
        # For current time analysis, use the broader window
        query_analysis = get_query_analysis_by_metric(server, metric_type, time_window_start, time_window_end)
        top_queries = get_top_queries_by_metric(server, metric_type, time_window_start, time_window_end)
        resource_breakdown = get_resource_breakdown(server, time_window_start, time_window_end)
        session_analysis = get_session_analysis(server, time_window_start, time_window_end)
    
    # Debug information
    print(f"📊 Drill-down debug info:")
    print(f"   - Server: {server.name}")
    print(f"   - Time window: {time_window_start} to {time_window_end}")
    print(f"   - Metric type: {metric_type}")
    print(f"   - Query analysis count: {len(query_analysis) if query_analysis else 0}")
    print(f"   - Top queries count: {len(top_queries['queries']) if top_queries and 'queries' in top_queries else 0}")
    print(f"   - Resource breakdown CPU hogs: {len(resource_breakdown['top_consumers']['cpu_hogs']) if resource_breakdown and 'top_consumers' in resource_breakdown else 0}")
    
    context = {
        'server': server,
        'hours': hours,
        'metric_type': metric_type,
        'target_time': target_time,
        'server_metrics': server_metrics,
        'query_analysis': query_analysis,
        'top_queries': top_queries,
        'resource_breakdown': resource_breakdown,
        'session_analysis': session_analysis,
        'time_window_start': time_window_start,
        'time_window_end': time_window_end,
        'has_live_data': True,
        'current_metrics': server_metrics
    }
    
    return render(request, 'database_monitoring/performance_drill_down.html', context)

def get_query_analysis_by_metric(server, metric_type, start_time, end_time):
    """
    Get query analysis based on the selected metric type
    """
    queries = DatabaseQuery.objects.filter(
        server=server,
        last_execution__gte=start_time,
        last_execution__lte=end_time
    )
    
    if metric_type == 'cpu':
        return queries.order_by('-total_cpu_ms')[:20]
    elif metric_type == 'memory':
        return queries.annotate(
            memory_score=F('total_reads') + F('total_writes')
        ).order_by('-memory_score')[:20]
    elif metric_type == 'io':
        return queries.annotate(
            io_score=F('total_reads') + F('total_writes')
        ).order_by('-io_score')[:20]
    else:  # connections/general
        return queries.order_by('-avg_duration_ms')[:20]

def get_top_queries_by_metric(server, metric_type, start_time, end_time):
    """
    Get top resource-consuming queries with detailed metrics
    """
    base_query = DatabaseQuery.objects.filter(
        server=server,
        last_execution__gte=start_time,
        last_execution__lte=end_time
    )
    
    if metric_type == 'cpu':
        queries = base_query.order_by('-total_cpu_ms')[:10]
        metric_field = 'total_cpu_ms'
        metric_label = 'CPU Time (ms)'
    elif metric_type == 'memory':
        queries = base_query.annotate(
            memory_usage=F('total_reads') * 8  # Approximate memory in KB
        ).order_by('-memory_usage')[:10]
        metric_field = 'memory_usage'
        metric_label = 'Memory Usage (KB)'
    elif metric_type == 'io':
        queries = base_query.annotate(
            total_io=F('total_reads') + F('total_writes')
        ).order_by('-total_io')[:10]
        metric_field = 'total_io'
        metric_label = 'Total I/O Operations'
    else:
        queries = base_query.order_by('-avg_duration_ms')[:10]
        metric_field = 'avg_duration_ms'
        metric_label = 'Average Duration (ms)'
    
    return {
        'queries': queries,
        'metric_field': metric_field,
        'metric_label': metric_label
    }

def get_resource_breakdown(server, start_time, end_time):
    """
    Get resource utilization breakdown
    """
    # Get all queries in the time window
    queries = DatabaseQuery.objects.filter(
        server=server,
        last_execution__gte=start_time,
        last_execution__lte=end_time
    )
    
    # Calculate totals
    total_cpu = queries.aggregate(Sum('total_cpu_ms'))['total_cpu_ms__sum'] or 0
    total_reads = queries.aggregate(Sum('total_reads'))['total_reads__sum'] or 0
    total_writes = queries.aggregate(Sum('total_writes'))['total_writes__sum'] or 0
    total_executions = queries.aggregate(Sum('execution_count'))['execution_count__sum'] or 0
    
    # Get top consumers by category
    cpu_hogs = queries.order_by('-total_cpu_ms')[:5]
    io_intensive = queries.annotate(
        total_io=F('total_reads') + F('total_writes')
    ).order_by('-total_io')[:5]
    frequent_queries = queries.order_by('-execution_count')[:5]
    long_running = queries.order_by('-max_duration_ms')[:5]
    
    return {
        'totals': {
            'cpu': total_cpu,
            'reads': total_reads,
            'writes': total_writes,
            'executions': total_executions
        },
        'top_consumers': {
            'cpu_hogs': cpu_hogs,
            'io_intensive': io_intensive,
            'frequent_queries': frequent_queries,
            'long_running': long_running
        }
    }

def get_session_analysis(server, start_time, end_time):
    """
    Analyze session and connection patterns
    """
    # Get queries grouped by application and user
    app_analysis = DatabaseQuery.objects.filter(
        server=server,
        last_execution__gte=start_time,
        last_execution__lte=end_time
    ).values('application_name').annotate(
        query_count=Count('id'),
        total_cpu=Sum('total_cpu_ms'),
        total_duration=Sum('total_duration_ms'),
        avg_duration=Avg('avg_duration_ms')
    ).order_by('-total_cpu')[:10]
    
    user_analysis = DatabaseQuery.objects.filter(
        server=server,
        last_execution__gte=start_time,
        last_execution__lte=end_time
    ).values('username').annotate(
        query_count=Count('id'),
        total_cpu=Sum('total_cpu_ms'),
        total_duration=Sum('total_duration_ms'),
        avg_duration=Avg('avg_duration_ms')
    ).order_by('-total_cpu')[:10]
    
    return {
        'by_application': app_analysis,
        'by_user': user_analysis
    }

@login_required
def query_detail_drill_down(request, server_id, query_hash):
    """
    Detailed view for a specific query
    """
    if not request.user.has_database_admin_access():
        return redirect('dashboard')
    
    server = get_object_or_404(DatabaseServer, id=server_id)
    query = get_object_or_404(DatabaseQuery, server=server, query_hash=query_hash)
    
    # Time range for analysis
    hours = int(request.GET.get('hours', 24))
    time_threshold = timezone.now() - timedelta(hours=hours)
    
    # Get execution history for this query
    execution_history = DatabaseQuery.objects.filter(
        server=server,
        query_hash=query_hash,
        last_execution__gte=time_threshold
    ).order_by('-last_execution')
    
    # Calculate performance trends
    performance_trends = execution_history.aggregate(
        min_duration=Min('avg_duration_ms'),
        max_duration=Max('avg_duration_ms'),
        avg_duration=Avg('avg_duration_ms'),
        total_executions=Sum('execution_count'),
        total_cpu=Sum('total_cpu_ms'),
        total_reads=Sum('total_reads'),
        total_writes=Sum('total_writes')
    )
    
    # Get similar queries (by duration or resource usage)
    similar_queries = DatabaseQuery.objects.filter(
        server=server,
        avg_duration_ms__gte=query.avg_duration_ms * 0.8,
        avg_duration_ms__lte=query.avg_duration_ms * 1.2,
        last_execution__gte=time_threshold
    ).exclude(query_hash=query_hash)[:10]
    
    context = {
        'server': server,
        'query': query,
        'execution_history': execution_history,
        'performance_trends': performance_trends,
        'similar_queries': similar_queries,
        'hours': hours
    }
    
    return render(request, 'database_monitoring/query_detail_drill_down.html', context)

@login_required
def real_time_drill_down_api(request, server_id):
    """
    API for drill-down data - supports both real-time and historical data
    """
    if not request.user.has_database_admin_access():
        return JsonResponse({'error': 'Access denied'}, status=403)
    
    server = get_object_or_404(DatabaseServer, id=server_id)
    metric_type = request.GET.get('metric', 'cpu')
    
    # Get time range parameters
    hours = int(request.GET.get('hours', 1))  # Default to 1 hour for historical analysis
    timestamp = request.GET.get('timestamp')  # Specific timestamp for drill-down
    
    # Determine time window based on parameters
    current_time = timezone.now()
    
    if timestamp:
        # Historical drill-down: specific timestamp analysis
        try:
            if timestamp.endswith('Z'):
                target_time = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
            elif '+' in timestamp or 'T' in timestamp:
                target_time = datetime.fromisoformat(timestamp)
            else:
                target_time = datetime.strptime(timestamp, '%Y-%m-%d %H:%M:%S')
                target_time = timezone.make_aware(target_time)
            
            if target_time.tzinfo is None:
                target_time = timezone.make_aware(target_time)
            
            # Create a 30-minute window around the target time for historical analysis
            time_threshold = target_time - timedelta(minutes=15)
            time_end = target_time + timedelta(minutes=15)
            print(f"📊 Historical drill-down: {time_threshold} to {time_end}")
        except Exception as e:
            print(f"📊 Error parsing timestamp '{timestamp}': {e}")
            # Fallback to recent data
            time_threshold = current_time - timedelta(hours=hours)
            time_end = current_time
    else:
        # Real-time or time-range analysis
        if hours <= 1:
            # For short time ranges, look at recent data (5-15 minutes)
            time_threshold = current_time - timedelta(minutes=15)
        else:
            # For longer time ranges, use the full specified period
            time_threshold = current_time - timedelta(hours=hours)
        time_end = current_time
        print(f"📊 Time-range drill-down: {time_threshold} to {time_end}")
    
    # Initialize data as empty list to prevent UnboundLocalError
    data = []
    
    # Add debug information
    print(f"🔍 Drill-down API called for server: {server.name} (ID: {server_id})")
    print(f"📊 Metric type: {metric_type}")
    print(f"⏰ Time window: {time_threshold} to {time_end}")
    print(f"🕒 Hours parameter: {hours}")
    
    try:
        # Base query with server filter and time range
        base_query = DatabaseQuery.objects.filter(
            server=server,
            last_execution__gte=time_threshold,
            last_execution__lte=time_end
        )
        
        # If no data in the specific window, expand the search for historical data
        total_queries = base_query.count()
        if total_queries == 0 and timestamp:
            print(f"📊 No data in 30-minute window, expanding search for historical data")
            # Expand to a broader historical range (6 hours around target time)
            broader_start = target_time - timedelta(hours=3)
            broader_end = target_time + timedelta(hours=3)
            base_query = DatabaseQuery.objects.filter(
                server=server,
                last_execution__gte=broader_start,
                last_execution__lte=broader_end
            )
            total_queries = base_query.count()
            print(f"📊 Expanded search found {total_queries} queries")
        
        print(f"📈 Total queries for {server.name} in time window: {total_queries}")
        
        if metric_type == 'cpu':
            top_queries = base_query.order_by('-total_cpu_ms')[:20]  # Increased from 10 to 20
            
            data = [{
                'query_hash': q.query_hash,
                'query_text': q.query_text[:150] + '...' if len(q.query_text) > 150 else q.query_text,
                'value': q.total_cpu_ms,
                'executions': q.execution_count,
                'avg_duration': q.avg_duration_ms,
                'max_duration': q.max_duration_ms,
                'username': q.username,
                'application': q.application_name,
                'server_name': server.name,
                'first_execution': to_ist_timestamp(q.first_execution),
                'last_execution': to_ist_timestamp(q.last_execution)
            } for q in top_queries]
            
        elif metric_type == 'memory':
            top_queries = base_query.annotate(
                memory_score=F('total_reads') * 8
            ).order_by('-memory_score')[:20]
            
            data = [{
                'query_hash': q.query_hash,
                'query_text': q.query_text[:150] + '...' if len(q.query_text) > 150 else q.query_text,
                'value': q.total_reads * 8,  # Approximate memory usage
                'executions': q.execution_count,
                'avg_duration': q.avg_duration_ms,
                'max_duration': q.max_duration_ms,
                'total_reads': q.total_reads,
                'username': q.username,
                'application': q.application_name,
                'server_name': server.name,
                'first_execution': to_ist_timestamp(q.first_execution),
                'last_execution': to_ist_timestamp(q.last_execution)
            } for q in top_queries]
            
        elif metric_type == 'io':
            top_queries = base_query.annotate(
                io_score=F('total_reads') + F('total_writes')
            ).order_by('-io_score')[:20]
            
            data = [{
                'query_hash': q.query_hash,
                'query_text': q.query_text[:150] + '...' if len(q.query_text) > 150 else q.query_text,
                'value': q.total_reads + q.total_writes,
                'executions': q.execution_count,
                'avg_duration': q.avg_duration_ms,
                'max_duration': q.max_duration_ms,
                'total_reads': q.total_reads,
                'total_writes': q.total_writes,
                'username': q.username,
                'application': q.application_name,
                'server_name': server.name,
                'first_execution': to_ist_timestamp(q.first_execution),
                'last_execution': to_ist_timestamp(q.last_execution)
            } for q in top_queries]
            
        elif metric_type == 'performance':
            # Handle performance metric type - show top queries by duration
            top_queries = base_query.order_by('-avg_duration_ms')[:20]
            
            data = [{
                'query_hash': q.query_hash,
                'query_text': q.query_text[:150] + '...' if len(q.query_text) > 150 else q.query_text,
                'value': q.avg_duration_ms,
                'executions': q.execution_count,
                'avg_duration': q.avg_duration_ms,
                'max_duration': q.max_duration_ms,
                'total_duration': q.total_duration_ms,
                'username': q.username,
                'application': q.application_name,
                'server_name': server.name,
                'first_execution': to_ist_timestamp(q.first_execution),
                'last_execution': to_ist_timestamp(q.last_execution)
            } for q in top_queries]
            
        else:
            # Default case for unknown metric types
            top_queries = base_query.order_by('-total_cpu_ms')[:20]
            
            data = [{
                'query_hash': q.query_hash,
                'query_text': q.query_text[:150] + '...' if len(q.query_text) > 150 else q.query_text,
                'value': q.total_cpu_ms,
                'executions': q.execution_count,
                'avg_duration': q.avg_duration_ms,
                'max_duration': q.max_duration_ms,
                'username': q.username,
                'application': q.application_name,
                'server_name': server.name,
                'first_execution': to_ist_timestamp(q.first_execution),
                'last_execution': to_ist_timestamp(q.last_execution)
            } for q in top_queries]
        
        print(f"✅ Returning {len(data)} queries for {server.name}")
        if data:
            print(f"📝 First query: {data[0]['query_text'][:50]}...")
            print(f"📅 Query time range: {data[0]['first_execution']} to {data[0]['last_execution']}")
            
    except Exception as e:
        # Handle any database errors gracefully
        print(f"❌ Error in drill-down API for {server.name}: {str(e)}")
        return JsonResponse({
            'error': f'Failed to load drill-down data: {str(e)}',
            'metric_type': metric_type,
            'queries': [],
            'timestamp': to_ist_timestamp(current_time),
            'server_name': server.name,
            'server_id': str(server_id),
            'time_window': {
                'start': to_ist_timestamp(time_threshold),
                'end': to_ist_timestamp(time_end)
            }
        }, status=500)
    
    return JsonResponse({
        'metric_type': metric_type,
        'queries': data,
        'timestamp': to_ist_timestamp(current_time),
        'server_name': server.name,
        'server_id': str(server_id),
        'total_queries_available': total_queries,
        'time_window': {
            'start': to_ist_timestamp(time_threshold),
            'end': to_ist_timestamp(time_end),
            'hours': hours,
            'target_timestamp': timestamp if timestamp else ''
        }
    })

@login_required
def export_drill_down_data(request, server_id):
    """
    Export detailed drill-down data as CSV
    """
    if not request.user.has_database_admin_access():
        return JsonResponse({'error': 'Access denied'}, status=403)
    
    import csv
    from django.http import HttpResponse
    
    server = get_object_or_404(DatabaseServer, id=server_id)
    metric_type = request.GET.get('metric', 'cpu')
    hours = int(request.GET.get('hours', 24))
    
    time_threshold = timezone.now() - timedelta(hours=hours)
    
    # Create CSV response
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="{server.name}_drill_down_{metric_type}_{hours}h.csv"'
    
    writer = csv.writer(response)
    writer.writerow([
        'Query Hash', 'Query Text (First 200 chars)', 'Username', 'Application',
        'Execution Count', 'Total Duration (ms)', 'Avg Duration (ms)', 'Max Duration (ms)',
        'Total CPU (ms)', 'Total Reads', 'Total Writes', 'First Execution', 'Last Execution'
    ])
    
    queries = DatabaseQuery.objects.filter(
        server=server,
        last_execution__gte=time_threshold
    )
    
    if metric_type == 'cpu':
        queries = queries.order_by('-total_cpu_ms')
    elif metric_type == 'memory':
        queries = queries.annotate(
            memory_score=F('total_reads') * 8
        ).order_by('-memory_score')
    elif metric_type == 'io':
        queries = queries.annotate(
            io_score=F('total_reads') + F('total_writes')
        ).order_by('-io_score')
    else:
        queries = queries.order_by('-avg_duration_ms')
    
    for query in queries:
        writer.writerow([
            query.query_hash,
            query.query_text[:200],
            query.username,
            query.application_name,
            query.execution_count,
            query.total_duration_ms,
            query.avg_duration_ms,
            query.max_duration_ms,
            query.total_cpu_ms,
            query.total_reads,
            query.total_writes,
            query.first_execution,
            query.last_execution
        ])
    
    return response 

@login_required
def debug_server_queries(request, server_id):
    """
    Debug endpoint to check server-specific query data
    """
    if not request.user.has_database_admin_access():
        return JsonResponse({'error': 'Access denied'}, status=403)
    
    from django.utils import timezone
    from datetime import timedelta
    
    server = get_object_or_404(DatabaseServer, id=server_id)
    time_threshold = timezone.now() - timedelta(hours=24)
    
    # Get query data for this server
    queries = DatabaseQuery.objects.filter(
        server=server,
        last_execution__gte=time_threshold
    ).order_by('-total_cpu_ms')[:10]
    
    debug_data = {
        'server_name': server.name,
        'server_id': str(server_id),
        'total_queries_24h': DatabaseQuery.objects.filter(server=server, last_execution__gte=time_threshold).count(),
        'total_queries_all_time': DatabaseQuery.objects.filter(server=server).count(),
        'top_queries': [{
            'query_hash': q.query_hash,
            'query_text': q.query_text[:100] + '...' if len(q.query_text) > 100 else q.query_text,
            'total_cpu_ms': q.total_cpu_ms,
            'execution_count': q.execution_count,
            'avg_duration_ms': q.avg_duration_ms,
            'last_execution': to_ist_timestamp(q.last_execution) if q.last_execution else None,
            'username': q.username,
            'application_name': q.application_name
        } for q in queries],
        'timestamp': to_ist_timestamp(timezone.now())
    }
    
    return JsonResponse(debug_data, indent=2) 

@login_required
def debug_cpu_metrics(request, server_id):
    """
    Debug endpoint to check CPU metrics data for a specific server
    """
    if not request.user.has_database_admin_access():
        return JsonResponse({'error': 'Access denied'}, status=403)
    
    from django.utils import timezone
    from datetime import timedelta
    
    server = get_object_or_404(DatabaseServer, id=server_id)
    time_threshold = timezone.now() - timedelta(hours=24)
    
    # Get query data for this server
    queries = DatabaseQuery.objects.filter(
        server=server,
        last_execution__gte=time_threshold
    )
    
    # Check CPU metrics specifically
    cpu_queries = queries.filter(total_cpu_ms__gt=0)
    zero_cpu_queries = queries.filter(total_cpu_ms=0)
    
    debug_data = {
        'server_name': server.name,
        'server_id': str(server_id),
        'total_queries_24h': queries.count(),
        'queries_with_cpu': cpu_queries.count(),
        'queries_with_zero_cpu': zero_cpu_queries.count(),
        'cpu_metrics_summary': {
            'avg_cpu_ms': queries.aggregate(Avg('total_cpu_ms'))['total_cpu_ms__avg'],
            'max_cpu_ms': queries.aggregate(Max('total_cpu_ms'))['total_cpu_ms__max'],
            'min_cpu_ms': queries.aggregate(Min('total_cpu_ms'))['total_cpu_ms__min'],
        },
        'sample_cpu_queries': [{
            'query_hash': q.query_hash,
            'query_text': q.query_text[:100] + '...' if len(q.query_text) > 100 else q.query_text,
            'total_cpu_ms': q.total_cpu_ms,
            'execution_count': q.execution_count,
            'avg_duration_ms': q.avg_duration_ms,
            'last_execution': to_ist_timestamp(q.last_execution) if q.last_execution else None,
            'username': q.username,
            'application_name': q.application_name
        } for q in cpu_queries[:5]],
        'sample_zero_cpu_queries': [{
            'query_hash': q.query_hash,
            'query_text': q.query_text[:100] + '...' if len(q.query_text) > 100 else q.query_text,
            'total_cpu_ms': q.total_cpu_ms,
            'execution_count': q.execution_count,
            'avg_duration_ms': q.avg_duration_ms,
            'last_execution': to_ist_timestamp(q.last_execution) if q.last_execution else None,
            'username': q.username,
            'application_name': q.application_name
        } for q in zero_cpu_queries[:5]],
        'timestamp': to_ist_timestamp(timezone.now())
    }
    
    return JsonResponse(debug_data, indent=2) 