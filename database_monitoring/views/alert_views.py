from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.utils import timezone
from ..models import DatabaseAlert, DatabaseServer

@login_required
def database_alerts(request):
    """
    List all database alerts
    """
    if not request.user.has_database_admin_access():
        messages.error(request, 'Access denied. Database Administrator privileges required.')
        return redirect('dashboard')
    
    # Get user's servers
    if request.user.role == 'database_admin':
        servers = DatabaseServer.objects.filter(assigned_admins=request.user, is_active=True)
        alerts = DatabaseAlert.objects.filter(server__in=servers)
    else:
        alerts = DatabaseAlert.objects.all()
    
    # Apply filters
    status_filter = request.GET.get('status', '')  # Show all alerts by default
    severity_filter = request.GET.get('severity')
    server_filter = request.GET.get('server')
    
    if status_filter:
        alerts = alerts.filter(status=status_filter)
    
    if severity_filter:
        alerts = alerts.filter(severity=severity_filter)
    
    if server_filter:
        alerts = alerts.filter(server_id=server_filter)
    
    alerts = alerts.select_related('server', 'database', 'acknowledged_by', 'resolved_by').order_by('-created_at')
    
    # Get filter options
    if request.user.role == 'database_admin':
        available_servers = DatabaseServer.objects.filter(assigned_admins=request.user, is_active=True)
    else:
        available_servers = DatabaseServer.objects.filter(is_active=True)
    
    context = {
        'alerts': alerts,
        'available_servers': available_servers,
        'current_filters': {
            'status': status_filter,
            'severity': severity_filter,
            'server': server_filter,
        },
        'status_choices': DatabaseAlert.STATUS_CHOICES,
        'severity_choices': DatabaseAlert.SEVERITY_CHOICES,
    }
    
    return render(request, 'database_monitoring/alerts.html', context)

@login_required
@require_http_methods(["POST"])
def acknowledge_alert(request, alert_id):
    """
    Acknowledge a database alert
    """
    # Only allow admin, database_admin, manager, operator (not viewer)
    allowed_roles = ["admin", "database_admin", "manager", "operator"]
    if request.user.role not in allowed_roles:
        return JsonResponse({'error': 'Access denied: insufficient role'}, status=403)
    
    alert = get_object_or_404(DatabaseAlert, id=alert_id)
    
    # Check access for database admins
    if request.user.role == 'database_admin' and request.user not in alert.server.assigned_admins.all():
        return JsonResponse({'error': 'Access denied'}, status=403)
    
    if alert.status == 'active':
        alert.status = 'acknowledged'
        alert.acknowledged_by = request.user
        alert.acknowledged_at = timezone.now()
        alert.save()
        
        return JsonResponse({
            'success': True,
            'message': f'Alert "{alert.title}" acknowledged successfully',
            'acknowledged_by': request.user.username,
            'acknowledged_at': alert.acknowledged_at.strftime('%Y-%m-%d %H:%M:%S'),
        })
    else:
        return JsonResponse({
            'success': False,
            'message': 'Alert is not in active state'
        })

@login_required
@require_http_methods(["POST"])
def resolve_alert(request, alert_id):
    """
    Resolve a database alert
    """
    if not request.user.has_database_admin_access():
        return JsonResponse({'error': 'Access denied'}, status=403)
    
    alert = get_object_or_404(DatabaseAlert, id=alert_id)
    
    # Check access for database admins
    if request.user.role == 'database_admin' and request.user not in alert.server.assigned_admins.all():
        return JsonResponse({'error': 'Access denied'}, status=403)
    
    resolution_notes = request.POST.get('resolution_notes', '')
    
    if alert.status in ['active', 'acknowledged']:
        alert.status = 'resolved'
        alert.resolved_by = request.user
        alert.resolved_at = timezone.now()
        alert.resolution_notes = resolution_notes
        alert.save()
        
        return JsonResponse({
            'success': True,
            'message': f'Alert "{alert.title}" resolved successfully'
        })
    else:
        return JsonResponse({
            'success': False,
            'message': 'Alert is not in active or acknowledged state'
        })

@login_required
def live_alerts_api(request):
    """
    API endpoint for live alerts data (for auto-refresh)
    """
    if not request.user.has_database_admin_access():
        return JsonResponse({'error': 'Access denied'}, status=403)
    
    # Get user's servers
    if request.user.role == 'database_admin':
        servers = DatabaseServer.objects.filter(assigned_admins=request.user, is_active=True)
        alerts = DatabaseAlert.objects.filter(server__in=servers)
    else:
        alerts = DatabaseAlert.objects.all()
    
    # Apply filters
    status_filter = request.GET.get('status', 'active')
    severity_filter = request.GET.get('severity')
    server_filter = request.GET.get('server')
    
    # For live alerts, only show truly active (unacknowledged) alerts by default
    if status_filter == 'active' or not status_filter:
        alerts = alerts.filter(status='active')
    elif status_filter:
        alerts = alerts.filter(status=status_filter)
    
    if severity_filter:
        alerts = alerts.filter(severity=severity_filter)
    
    if server_filter:
        alerts = alerts.filter(server_id=server_filter)
    
    alerts = alerts.select_related('server', 'database', 'acknowledged_by', 'resolved_by').order_by('-created_at')
    
    # Format alerts data
    alerts_data = []
    for alert in alerts:
        alerts_data.append({
            'id': str(alert.id),
            'title': alert.title,
            'description': alert.description,
            'severity': alert.severity,
            'status': alert.status,
            'alert_type': alert.alert_type,
            'threshold_value': alert.threshold_value,
            'current_value': alert.current_value,
            'server': {
                'id': str(alert.server.id),
                'name': alert.server.name,
                'hostname': alert.server.hostname,
                'port': alert.server.port,
            },
            'database': {
                'id': str(alert.database.id),
                'name': alert.database.name,
            } if alert.database else None,
            'created_at': alert.created_at.isoformat(),
            'acknowledged_by': alert.acknowledged_by.username if alert.acknowledged_by else None,
            'acknowledged_at': alert.acknowledged_at.isoformat() if alert.acknowledged_at else None,
            'resolved_by': alert.resolved_by.username if alert.resolved_by else None,
            'resolved_at': alert.resolved_at.isoformat() if alert.resolved_at else None,
            'resolution_notes': alert.resolution_notes,
        })
    
    # Get alert counts
    all_alerts = DatabaseAlert.objects.filter(server__in=servers) if request.user.role == 'database_admin' else DatabaseAlert.objects.all()
    
    alert_counts = {
        'total': all_alerts.count(),
        'active': all_alerts.filter(status='active').count(),
        'acknowledged': all_alerts.filter(status='acknowledged').count(),
        'resolved': all_alerts.filter(status='resolved').count(),
        'critical': all_alerts.filter(severity='critical', status='active').count(),
        'high': all_alerts.filter(severity='high', status='active').count(),
        'medium': all_alerts.filter(severity='medium', status='active').count(),
        'low': all_alerts.filter(severity='low', status='active').count(),
    }
    
    return JsonResponse({
        'success': True,
        'alerts': alerts_data,
        'counts': alert_counts,
        'timestamp': timezone.now().isoformat(),
        'filters': {
            'status': status_filter,
            'severity': severity_filter,
            'server': server_filter,
        }
    })

@login_required
@require_http_methods(["POST"])
def clear_all_alerts(request):
    """
    Clear all alerts for the current user's accessible servers
    """
    if not request.user.has_database_admin_access():
        return JsonResponse({'error': 'Access denied'}, status=403)
    
    try:
        # Get user's servers based on role
        if request.user.role == 'database_admin':
            servers = DatabaseServer.objects.filter(assigned_admins=request.user, is_active=True)
            alerts = DatabaseAlert.objects.filter(server__in=servers)
        else:
            # Full admin can clear all alerts
            alerts = DatabaseAlert.objects.all()
        
        # Clear ALL alerts regardless of status (active, acknowledged, and resolved)
        alerts_to_clear = alerts
        
        # Count alerts before clearing
        count = alerts_to_clear.count()
        
        if count == 0:
            return JsonResponse({
                'success': True,
                'message': 'No alerts to clear'
            })
        
        # Update all alerts - handle already resolved alerts differently
        updated_count = 0
        
        for alert in alerts_to_clear:
            if alert.status in ['active', 'acknowledged']:
                # For active/acknowledged alerts, mark as resolved
                alert.status = 'resolved'
                alert.resolved_by = request.user
                alert.resolved_at = timezone.now()
                alert.resolution_notes = 'Bulk cleared by administrator'
            else:
                # For already resolved alerts, just update resolution notes to indicate bulk clear
                existing_notes = alert.resolution_notes or ''
                bulk_note = 'Bulk cleared by administrator'
                if bulk_note not in existing_notes:
                    alert.resolution_notes = f"{existing_notes}\n{bulk_note}".strip()
            
            alert.save()
            updated_count += 1
        
        return JsonResponse({
            'success': True,
            'message': f'Successfully processed {updated_count} alert(s) - all alerts have been cleared',
            'cleared_count': updated_count
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'Error clearing alerts: {str(e)}'
        }, status=500)