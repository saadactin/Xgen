from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.utils import timezone
from django.db.models import Q, F, OuterRef, Subquery, Case, When, Value, FloatField
from django.views.decorators.http import require_POST
from django.views.decorators.csrf import csrf_protect
from .models import User, SystemMetrics, Alert, UserActivity
from .forms import LoginForm, UserRegistrationForm, UserEditForm
from database_monitoring.models import DatabaseServer, SQLServerMetrics, DatabaseAlert
from datetime import timedelta
import psutil
import json
import socket
from database_monitoring.models import DatabaseWaitStats, DiskSpaceMetrics

def get_client_ip(request):
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0]
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip

def log_user_activity(user, action, request):
    UserActivity.objects.create(
        user=user,
        action=action,
        ip_address=get_client_ip(request),
        user_agent=request.META.get('HTTP_USER_AGENT', '')
    )

def login_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    
    if request.method == 'POST':
        form = LoginForm(request.POST)
        if form.is_valid():
            username = form.cleaned_data['username']
            password = form.cleaned_data['password']
            
            user = authenticate(request, username=username, password=password)
            if user is not None:
                if user.is_active:
                    login(request, user)
                    user.is_active_session = True
                    user.last_activity = timezone.now()
                    user.save()
                    
                    log_user_activity(user, 'User logged in', request)
                    messages.success(request, f'Welcome back, {user.first_name or user.username}!')
                    
                    next_url = request.GET.get('next', 'dashboard')
                    return redirect(next_url)
                else:
                    messages.error(request, 'Your account has been deactivated.')
            else:
                messages.error(request, 'Invalid username or password.')
    else:
        form = LoginForm()
    
    return render(request, 'monitoring/login.html', {'form': form})

def logout_view(request):
    if request.user.is_authenticated:
        user = request.user
        user.is_active_session = False
        user.save()
        log_user_activity(user, 'User logged out', request)
        logout(request)
        messages.success(request, 'You have been logged out successfully.')
    return redirect('login')

@login_required
def dashboard_view(request):
    user = request.user
    user.last_activity = timezone.now()
    user.save()
    
    # Get database server counts and data
    try:
        # Get servers based on user role
        if user.role == 'database_admin':
            db_servers = DatabaseServer.objects.filter(assigned_admins=user, is_active=True)
        else:
            db_servers = DatabaseServer.objects.filter(is_active=True)
        
        total_db_servers = db_servers.count()
        online_db_servers = db_servers.filter(status='online').count()
        offline_db_servers = total_db_servers - online_db_servers
        
        # Time threshold for recent data (last 24 hours)
        time_threshold = timezone.now() - timedelta(hours=24)
        
        # Section 1: Wait Time Analysis
        wait_time_data = get_wait_time_analysis(db_servers, time_threshold)
        
        # Section 2: Status Summary
        status_summary = get_status_summary(db_servers, time_threshold)
        
        # Section 3: Registered Instances
        registered_instances = get_registered_instances(db_servers, time_threshold)
        
    except Exception as e:
        import logging
        logger = logging.getLogger(__name__)
        logger.error(f"Error getting database data: {str(e)}")
        total_db_servers = 0
        online_db_servers = 0
        offline_db_servers = 0
        wait_time_data = {'highest_wait_instances': [], 'trending_up_instances': []}
        status_summary = {'monitoring': 0, 'wait_time': 0, 'tuning': 0, 'cpu': 0, 'memory': 0, 'disk': 0, 'session': 0}
        registered_instances = []
    
    context = {
        'user': user,
        'wait_time_data': wait_time_data,
        'status_summary': status_summary,
        'registered_instances': registered_instances,
        'total_db_servers': total_db_servers,
        'online_db_servers': online_db_servers,
        'offline_db_servers': offline_db_servers,
    }
    
    return render(request, 'monitoring/dashboard.html', context)

def get_wait_time_analysis(servers, time_threshold):
    """
    Get instances with highest wait time and greatest upward trends
    """
    try:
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
            database_wait_times[db_key]['wait_count'] += stat.waiting_tasks_count or 0
        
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
        trending_up_instances = highest_wait_instances[:5]  # Top 5 for now
        
        return {
            'highest_wait_instances': highest_wait_instances,
            'trending_up_instances': trending_up_instances
        }
    except Exception as e:
        import logging
        logger = logging.getLogger(__name__)
        logger.error(f"Error getting wait time analysis: {str(e)}")
        return {'highest_wait_instances': [], 'trending_up_instances': []}

def get_status_summary(servers, time_threshold):
    """
    Get status summary counts for different categories
    """
    try:
        # Get latest metrics for each server
        latest_metrics = {}
        for server in servers:
            metric = SQLServerMetrics.objects.filter(server=server).order_by('-timestamp').first()
            if metric:
                latest_metrics[server.id] = metric
        
        # Track servers with specific issues
        servers_with_cpu_issues = []
        servers_with_memory_issues = []
        servers_with_session_issues = []
        servers_with_tuning_issues = []
        servers_with_wait_time_issues = []
        
        for server in servers:
            metric = latest_metrics.get(server.id)
            if metric:
                # CPU issues (above 80%)
                if metric.cpu_usage_percent and metric.cpu_usage_percent > 80:
                    servers_with_cpu_issues.append(server)
                
                # Memory issues (above 65%)
                if metric.memory_percentage_used and metric.memory_percentage_used > 65:
                    servers_with_memory_issues.append(server)
                
                # Session issues (above 80% of max connections)
                if metric.user_connections and metric.max_connections:
                    session_percent = (metric.user_connections / metric.max_connections) * 100
                    if session_percent > 80:
                        servers_with_session_issues.append(server)
                
                # Tuning issues (buffer cache hit ratio below 90%)
                if metric.buffer_cache_hit_ratio and metric.buffer_cache_hit_ratio < 90:
                    servers_with_tuning_issues.append(server)
            
            # Wait time issues (offline servers)
            if server.status == 'offline':
                servers_with_wait_time_issues.append(server)
        
        # Check for disk space issues
        disk_metrics = DiskSpaceMetrics.objects.filter(
            server__in=servers,
            timestamp__gte=time_threshold
        ).values('server').distinct()
        
        servers_with_disk_issues = []
        for disk_metric in disk_metrics:
            latest_disk = DiskSpaceMetrics.objects.filter(
                server_id=disk_metric['server']
            ).order_by('-timestamp').first()
            if latest_disk and latest_disk.used_percent > 85:
                server = servers.filter(id=disk_metric['server']).first()
                if server:
                    servers_with_disk_issues.append(server)
        
        # Prepare JSON-safe data for JavaScript
        servers_with_issues_json = {
            'cpu': [{'id': str(s.id), 'name': s.name} for s in servers_with_cpu_issues],
            'memory': [{'id': str(s.id), 'name': s.name} for s in servers_with_memory_issues],
            'disk': [{'id': str(s.id), 'name': s.name} for s in servers_with_disk_issues],
            'session': [{'id': str(s.id), 'name': s.name} for s in servers_with_session_issues],
            'tuning': [{'id': str(s.id), 'name': s.name} for s in servers_with_tuning_issues],
            'wait_time': [{'id': str(s.id), 'name': s.name} for s in servers_with_wait_time_issues],
        }

        return {
            'monitoring': servers.count(),
            'wait_time': len(servers_with_wait_time_issues),
            'tuning': len(servers_with_tuning_issues),
            'cpu': len(servers_with_cpu_issues),
            'memory': len(servers_with_memory_issues),
            'disk': len(servers_with_disk_issues),
            'session': len(servers_with_session_issues),
            # Include the actual servers with issues for direct linking
            'servers_with_cpu_issues': servers_with_cpu_issues,
            'servers_with_memory_issues': servers_with_memory_issues,
            'servers_with_disk_issues': servers_with_disk_issues,
            'servers_with_session_issues': servers_with_session_issues,
            'servers_with_tuning_issues': servers_with_tuning_issues,
            'servers_with_wait_time_issues': servers_with_wait_time_issues,
            # JSON-safe version for JavaScript
            'servers_with_issues_json': servers_with_issues_json,
        }
    except Exception as e:
        import logging
        logger = logging.getLogger(__name__)
        logger.error(f"Error getting status summary: {str(e)}")
        return {'monitoring': 0, 'wait_time': 0, 'tuning': 0, 'cpu': 0, 'memory': 0, 'disk': 0, 'session': 0}

def get_registered_instances(servers, time_threshold):
    """
    Get detailed information for registered instances
    """
    try:
        instances_data = []
        
        for server in servers:
            # Get latest metrics
            latest_metric = SQLServerMetrics.objects.filter(server=server).order_by('-timestamp').first()
            
            # Get latest disk metrics
            latest_disk = DiskSpaceMetrics.objects.filter(server=server).order_by('-timestamp').first()
            
            # Get active alerts
            active_alerts = DatabaseAlert.objects.filter(
                server=server,
                status='active'
            ).order_by('-created_at')[:3]
            
            # Determine status indicators
            monitor_status = 'on' if server.status == 'online' else 'off'
            
            # CPU status
            cpu_status = 'normal'
            if latest_metric and latest_metric.cpu_usage_percent:
                if latest_metric.cpu_usage_percent > 90:
                    cpu_status = 'critical'
                elif latest_metric.cpu_usage_percent > 80:
                    cpu_status = 'warning'
            
            # Memory status
            memory_status = 'normal'
            if latest_metric and latest_metric.memory_percentage_used:
                if latest_metric.memory_percentage_used > 80:
                    memory_status = 'critical'
                elif latest_metric.memory_percentage_used > 65:
                    memory_status = 'warning'
            
            # Disk status
            disk_status = 'normal'
            if latest_disk and latest_disk.used_percent:
                if latest_disk.used_percent > 95:
                    disk_status = 'critical'
                elif latest_disk.used_percent > 85:
                    disk_status = 'warning'
            
            # Session status
            session_status = 'normal'
            if latest_metric and latest_metric.user_connections and latest_metric.max_connections:
                session_percent = (latest_metric.user_connections / latest_metric.max_connections) * 100
                if session_percent > 90:
                    session_status = 'critical'
                elif session_percent > 80:
                    session_status = 'warning'
            
            # Tuning advisory
            tuning_advisory = 'None'
            if latest_metric:
                if latest_metric.buffer_cache_hit_ratio and latest_metric.buffer_cache_hit_ratio < 90:
                    tuning_advisory = 'Buffer Cache Optimization'
                elif latest_metric.cpu_usage_percent and latest_metric.cpu_usage_percent > 80:
                    tuning_advisory = 'CPU Optimization'
                elif latest_metric.memory_percentage_used and latest_metric.memory_percentage_used > 65:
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
    except Exception as e:
        import logging
        logger = logging.getLogger(__name__)
        logger.error(f"Error getting registered instances: {str(e)}")
        return []

@login_required
def user_management_view(request):
    if not request.user.has_manager_access():
        messages.error(request, 'You do not have permission to access this page.')
        return redirect('dashboard')
    
    users = User.objects.all().order_by('-created_at')
    
    if request.method == 'POST':
        form = UserRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            log_user_activity(request.user, f'Created new user: {user.username}', request)
            messages.success(request, f'User {user.username} created successfully.')
            return redirect('user_management')
    else:
        form = UserRegistrationForm()
    
    # Additional statistics for admin
    user_stats = {
        'total_users': users.count(),
        'active_users': users.filter(is_active=True).count(),
        'online_users': users.filter(is_active_session=True).count(),
        'admin_users': users.filter(role='admin').count(),
        'database_admin_users': users.filter(role='database_admin').count(),
        'manager_users': users.filter(role='manager').count(),
        'operator_users': users.filter(role='operator').count(),
        'viewer_users': users.filter(role='viewer').count(),
    }
    
    context = {
        'users': users,
        'form': form,
        'user_stats': user_stats,
        'can_edit_users': request.user.has_admin_access(),
    }
    
    return render(request, 'monitoring/user_management.html', context)

@login_required
@require_POST
def toggle_user_status(request, user_id):
    if not request.user.has_admin_access():
        return JsonResponse({'success': False, 'message': 'Permission denied'})
    
    try:
        user = get_object_or_404(User, id=user_id)
        if user == request.user:
            return JsonResponse({'success': False, 'message': 'Cannot deactivate your own account'})
        
        user.is_active = not user.is_active
        user.save()
        
        action = 'activated' if user.is_active else 'deactivated'
        log_user_activity(request.user, f'User {user.username} {action}', request)
        
        return JsonResponse({
            'success': True, 
            'message': f'User {user.username} {action} successfully',
            'is_active': user.is_active
        })
    except User.DoesNotExist:
        return JsonResponse({'success': False, 'message': 'User not found'})

@login_required
@require_POST
def change_user_role(request, user_id):
    if not request.user.has_admin_access():
        return JsonResponse({'success': False, 'message': 'Permission denied'})
    
    try:
        user = get_object_or_404(User, id=user_id)
        new_role = request.POST.get('role')
        
        if new_role not in ['admin', 'database_admin', 'manager', 'operator', 'viewer']:
            return JsonResponse({'success': False, 'message': 'Invalid role'})
        
        old_role = user.role
        user.role = new_role
        user.save()
        
        log_user_activity(request.user, f'Changed {user.username} role from {old_role} to {new_role}', request)
        
        return JsonResponse({
            'success': True, 
            'message': f'User role changed to {new_role}',
            'role': new_role,
            'role_display': user.get_role_display()
        })
    except User.DoesNotExist:
        return JsonResponse({'success': False, 'message': 'User not found'})

@login_required
def edit_user_view(request, user_id):
    if not request.user.has_admin_access():
        messages.error(request, 'You do not have permission to access this page.')
        return redirect('user_management')
    
    user_to_edit = get_object_or_404(User, id=user_id)
    
    if request.method == 'POST':
        form = UserEditForm(request.POST, instance=user_to_edit)
        if form.is_valid():
            form.save()
            log_user_activity(request.user, f'Updated user: {user_to_edit.username}', request)
            messages.success(request, f'User {user_to_edit.username} updated successfully.')
            return redirect('user_management')
    else:
        form = UserEditForm(instance=user_to_edit)
    
    context = {
        'form': form,
        'user_to_edit': user_to_edit,
    }
    
    return render(request, 'monitoring/edit_user.html', context)

@login_required
@require_POST
def bulk_user_action(request):
    if not request.user.has_admin_access():
        return JsonResponse({'success': False, 'message': 'Permission denied'})
    
    try:
        action = request.POST.get('action')
        user_ids = request.POST.getlist('user_ids[]')
        
        if not user_ids:
            return JsonResponse({'success': False, 'message': 'No users selected'})
        
        users = User.objects.filter(id__in=user_ids).exclude(id=request.user.id)
        count = users.count()
        
        if action == 'activate':
            users.update(is_active=True)
            log_user_activity(request.user, f'Bulk activated {count} users', request)
            message = f'{count} users activated successfully'
        elif action == 'deactivate':
            users.update(is_active=False)
            log_user_activity(request.user, f'Bulk deactivated {count} users', request)
            message = f'{count} users deactivated successfully'
        elif action == 'delete':
            users.delete()
            log_user_activity(request.user, f'Bulk deleted {count} users', request)
            message = f'{count} users deleted successfully'
        else:
            return JsonResponse({'success': False, 'message': 'Invalid action'})
        
        return JsonResponse({'success': True, 'message': message})
        
    except Exception as e:
        return JsonResponse({'success': False, 'message': str(e)})

@login_required
def alerts_view(request):
    if not request.user.can_view_monitoring():
        messages.error(request, 'You do not have permission to access this page.')
        return redirect('dashboard')
    
    alerts = Alert.objects.all()
    
    # Filter based on user role
    if not request.user.has_manager_access():
        alerts = alerts.filter(level__in=['info', 'warning'])
    
    context = {
        'alerts': alerts,
    }
    
    return render(request, 'monitoring/alerts.html', context)

@login_required
def acknowledge_alert(request, alert_id):
    # Only allow admin, database_admin, manager, operator (not viewer)
    allowed_roles = ["admin", "database_admin", "manager", "operator"]
    if request.user.role not in allowed_roles:
        return JsonResponse({'success': False, 'message': 'Permission denied: insufficient role'})
    
    try:
        alert = Alert.objects.get(id=alert_id)
        alert.is_acknowledged = True
        alert.acknowledged_by = request.user
        alert.acknowledged_at = timezone.now()
        alert.save()
        
        log_user_activity(request.user, f'Acknowledged alert: {alert.title}', request)
        
        return JsonResponse({'success': True, 'message': 'Alert acknowledged successfully', 'acknowledged_by': request.user.username, 'acknowledged_at': alert.acknowledged_at.strftime('%Y-%m-%d %H:%M:%S')})
    except Alert.DoesNotExist:
        return JsonResponse({'success': False, 'message': 'Alert not found'})

@login_required
def alerts_api(request):
    """
    API endpoint for system alerts data (for auto-refresh)
    """
    if not request.user.has_operator_access():
        return JsonResponse({'error': 'Access denied'}, status=403)
    
    # Get alerts based on user role
    try:
        if request.user.has_admin_access():
            alerts = Alert.objects.filter(resolved_at__isnull=True)[:5]
        elif request.user.has_manager_access():
            alerts = Alert.objects.filter(
                level__in=['warning', 'error', 'critical'],
                resolved_at__isnull=True
            )[:5]
        else:
            alerts = Alert.objects.filter(
                level='info',
                resolved_at__isnull=True
            )[:5]
    except Exception as e:
        alerts = []
    
    # Format alerts data
    alerts_data = []
    for alert in alerts:
        alerts_data.append({
            'id': str(alert.id),
            'title': alert.title,
            'description': alert.message,  # Use 'message' field instead of 'description'
            'level': alert.level,
            'server_name': alert.server_name,
            'created_at': alert.created_at.isoformat(),
            'is_acknowledged': alert.is_acknowledged,
        })
    
    # Get alert counts
    critical_count = Alert.objects.filter(level='critical', resolved_at__isnull=True).count()
    
    return JsonResponse({
        'alerts': alerts_data,
        'critical_count': critical_count,
        'timestamp': timezone.now().isoformat(),
    })

@login_required
def system_metrics_api(request):
    if not request.user.can_view_monitoring():
        return JsonResponse({'error': 'Permission denied'}, status=403)
    
    try:
        cpu_percent = psutil.cpu_percent(interval=1)
        memory = psutil.virtual_memory()
        
        # Get disk usage for all partitions
        disk_partitions = psutil.disk_partitions()
        disk_data = []
        
        for partition in disk_partitions:
            try:
                # Skip certain filesystem types
                if partition.fstype in ['tmpfs', 'devtmpfs', 'sysfs', 'proc']:
                    continue
                
                disk_usage = psutil.disk_usage(partition.mountpoint)
                usage_percent = (disk_usage.used / disk_usage.total) * 100
                
                disk_data.append({
                    'device': partition.device,
                    'mountpoint': partition.mountpoint,
                    'filesystem': partition.fstype,
                    'total': disk_usage.total,
                    'used': disk_usage.used,
                    'free': disk_usage.free,
                    'usage_percent': usage_percent,
                    'status': 'critical' if usage_percent >= 95 else 'warning' if usage_percent >= 85 else 'normal'
                })
            except (PermissionError, OSError):
                continue
        
        # Get root disk usage for backward compatibility
        root_disk = psutil.disk_usage('/')
        root_usage_percent = (root_disk.used / root_disk.total) * 100
        
        data = {
            'cpu_usage': cpu_percent,
            'memory_usage': memory.percent,
            'disk_usage': root_usage_percent,  # Backward compatibility
            'disk_partitions': disk_data,
            'timestamp': timezone.now().isoformat(),
        }
        
        return JsonResponse(data)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@login_required
def system_monitoring_view(request):
    """System monitoring page showing local server metrics"""
    user = request.user
    user.last_activity = timezone.now()
    user.save()
    
    # Get current server hostname and IP
    try:
        current_hostname = socket.gethostname()
        current_ip = socket.gethostbyname(current_hostname)
    except:
        current_hostname = "Unknown"
        current_ip = "Unknown"
    
    # Get system metrics
    try:
        cpu_percent = psutil.cpu_percent(interval=1)
        memory = psutil.virtual_memory()
        
        # Get disk usage for all partitions
        disk_partitions = psutil.disk_partitions()
        disk_data = []
        
        for partition in disk_partitions:
            try:
                # Skip certain filesystem types
                if partition.fstype in ['tmpfs', 'devtmpfs', 'sysfs', 'proc']:
                    continue
                
                disk_usage = psutil.disk_usage(partition.mountpoint)
                usage_percent = (disk_usage.used / disk_usage.total) * 100
                
                disk_data.append({
                    'device': partition.device,
                    'mountpoint': partition.mountpoint,
                    'filesystem': partition.fstype,
                    'total_gb': round(disk_usage.total / (1024**3), 2),
                    'used_gb': round(disk_usage.used / (1024**3), 2),
                    'free_gb': round(disk_usage.free / (1024**3), 2),
                    'usage_percent': round(usage_percent, 1),
                    'status': 'critical' if usage_percent >= 95 else 'warning' if usage_percent >= 85 else 'normal'
                })
            except (PermissionError, OSError):
                continue
        
        # Sort by usage percentage (highest first)
        disk_data.sort(key=lambda x: x['usage_percent'], reverse=True)
        
    except Exception as e:
        import logging
        logger = logging.getLogger(__name__)
        logger.error(f"Error getting system metrics: {str(e)}")
        cpu_percent = 0
        memory = None
        disk_data = []
    
    context = {
        'user': user,
        'server_name': current_hostname,
        'server_ip': current_ip,
        'cpu_percent': cpu_percent,
        'memory': memory,
        'disk_data': disk_data,
    }
    
    return render(request, 'monitoring/system_monitoring.html', context)

@login_required
def user_activity_view(request):
    if not request.user.has_admin_access():
        messages.error(request, 'You do not have permission to access this page.')
        return redirect('dashboard')
    
    activities = UserActivity.objects.all().select_related('user')[:100]
    
    context = {
        'activities': activities,
    }
    
    return render(request, 'monitoring/user_activity.html', context)
