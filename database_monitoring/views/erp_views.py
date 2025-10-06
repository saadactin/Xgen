from django.shortcuts import render, get_object_or_404
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from django.db.models import Q, Avg, Count, Max, Min
from django.core.paginator import Paginator
import json
import logging
from datetime import datetime, timedelta

from ..models import (
    MonitoringLocation, URLMonitoringTarget, URLBaseline, 
    URLPerformanceData, URLAlert
)

logger = logging.getLogger(__name__)

@login_required
def erp_monitoring_dashboard(request):
    """
    Main ERP monitoring dashboard
    """
    # Get summary statistics
    total_locations = MonitoringLocation.objects.filter(is_active=True).count()
    total_targets = URLMonitoringTarget.objects.filter(is_active=True).count()
    active_alerts = URLAlert.objects.filter(status='active').count()
    
    # Get recent performance data
    now = timezone.now()
    last_hour = now - timedelta(hours=1)
    
    recent_data = URLPerformanceData.objects.filter(
        timestamp__gte=last_hour
    ).values('status').annotate(count=Count('id'))
    
    context = {
        'total_locations': total_locations,
        'total_targets': total_targets,
        'active_alerts': active_alerts,
        'recent_data': recent_data,
    }
    
    return render(request, 'database_monitoring/erp_monitoring_dashboard.html', context)

@login_required
def location_management(request):
    """
    Manage monitoring locations
    """
    locations = MonitoringLocation.objects.all().order_by('name')
    
    context = {
        'locations': locations,
    }
    
    return render(request, 'database_monitoring/location_management.html', context)

@login_required
def target_management(request):
    """
    Manage URL monitoring targets
    """
    targets = URLMonitoringTarget.objects.all().order_by('name')
    
    context = {
        'targets': targets,
    }
    
    return render(request, 'database_monitoring/target_management.html', context)

@login_required
def baseline_management(request):
    """
    Manage baselines for URL/location combinations
    """
    baselines = URLBaseline.objects.select_related('target', 'location').all().order_by('target__name', 'location__name')
    
    context = {
        'baselines': baselines,
    }
    
    return render(request, 'database_monitoring/baseline_management.html', context)

# API Endpoints

@csrf_exempt
@require_http_methods(["POST"])
def agent_heartbeat_api(request):
    """
    Endpoint for agents to send heartbeat signals
    """
    try:
        data = json.loads(request.body)
        location_id = data.get('location_id')
        agent_version = data.get('agent_version', '')
        
        if not location_id:
            return JsonResponse({'error': 'location_id is required'}, status=400)
        
        # Get or create the location
        try:
            location = MonitoringLocation.objects.get(id=location_id)
        except MonitoringLocation.DoesNotExist:
            # Auto-create new location from agent data
            location = MonitoringLocation.objects.create(
                id=location_id,
                name=data.get('location_name', 'New Agent Location'),
                city=data.get('city', 'Unknown'),
                country=data.get('country', 'Unknown'),
                latitude=float(data.get('latitude', 0.0)) if data.get('latitude') else 0.0,
                longitude=float(data.get('longitude', 0.0)) if data.get('longitude') else 0.0,
                agent_version=agent_version,
                last_heartbeat=timezone.now(),
                is_active=True
            )
            logger.info(f"Auto-created new monitoring location: {location.name} (ID: {location_id})")
        
        # Update existing location
        location.last_heartbeat = timezone.now()
        location.agent_version = agent_version
        
        # Update location details if provided by agent
        if data.get('location_name'):
            location.name = data['location_name']
        if data.get('city'):
            location.city = data['city']
        if data.get('country'):
            location.country = data['country']
        if data.get('latitude'):
            try:
                location.latitude = float(data['latitude'])
            except (ValueError, TypeError):
                pass
        if data.get('longitude'):
            try:
                location.longitude = float(data['longitude'])
            except (ValueError, TypeError):
                pass
        
        location.save()
        
        return JsonResponse({'success': True, 'message': 'Heartbeat received'})
        
    except json.JSONDecodeError:
        return JsonResponse({'error': 'Invalid JSON'}, status=400)
    except Exception as e:
        logger.error(f"Heartbeat API error: {str(e)}")
        return JsonResponse({'error': 'Internal server error'}, status=500)

@csrf_exempt
@require_http_methods(["POST"])
def performance_data_api(request):
    """
    Endpoint for agents to submit performance data
    """
    try:
        data = json.loads(request.body)
        
        # Required fields
        target_id = data.get('target_id')
        location_id = data.get('location_id')
        response_time_ms = data.get('response_time_ms')
        status_code = data.get('status_code')
        
        if not all([target_id, location_id, response_time_ms is not None, status_code is not None]):
            return JsonResponse({'error': 'Missing required fields'}, status=400)
        
        target = get_object_or_404(URLMonitoringTarget, id=target_id, is_active=True)
        location = get_object_or_404(MonitoringLocation, id=location_id, is_active=True)
        
        # Get baseline for this target/location combination
        baseline = URLBaseline.objects.filter(target=target, location=location).first()
        
        # Determine status based on baseline
        status = 'normal'
        if baseline:
            if response_time_ms > baseline.critical_threshold_ms:
                status = 'critical'
            elif response_time_ms > baseline.warning_threshold_ms:
                status = 'warning'
        
        if status_code >= 400:
            status = 'error'
        
        # Create performance data record
        performance_data = URLPerformanceData.objects.create(
            target=target,
            location=location,
            response_time_ms=response_time_ms,
            status_code=status_code,
            dns_lookup_time_ms=data.get('dns_lookup_time_ms', 0),
            tcp_connection_time_ms=data.get('tcp_connection_time_ms', 0),
            ssl_handshake_time_ms=data.get('ssl_handshake_time_ms', 0),
            time_to_first_byte_ms=data.get('time_to_first_byte_ms', 0),
            content_download_time_ms=data.get('content_download_time_ms', 0),
            response_size_bytes=data.get('response_size_bytes', 0),
            content_type=data.get('content_type', ''),
            error_message=data.get('error_message', ''),
            timeout_occurred=data.get('timeout_occurred', False),
            baseline=baseline,
            status=status
        )
        
        # Check if alert should be generated
        if status in ['warning', 'critical', 'error']:
            generate_alert_if_needed(performance_data, baseline)
        
        return JsonResponse({
            'success': True, 
            'message': 'Performance data recorded',
            'status': status
        })
        
    except json.JSONDecodeError:
        return JsonResponse({'error': 'Invalid JSON'}, status=400)
    except Exception as e:
        logger.error(f"Performance data API error: {str(e)}")
        return JsonResponse({'error': 'Internal server error'}, status=500)

def generate_alert_if_needed(performance_data, baseline):
    """
    Generate alert if conditions are met
    """
    try:
        # Check if there's already an active alert for this target/location
        existing_alert = URLAlert.objects.filter(
            target=performance_data.target,
            location=performance_data.location,
            status='active',
            alert_type=f'response_time_{performance_data.status}'
        ).first()
        
        if existing_alert:
            # Update existing alert with new data
            existing_alert.actual_value = performance_data.response_time_ms
            existing_alert.triggering_measurement = performance_data
            existing_alert.updated_at = timezone.now()
            existing_alert.save()
            return
        
        # Create new alert
        if performance_data.status == 'critical':
            severity = 'critical'
            title = f"Critical Response Time: {performance_data.target.name}"
            description = f"Response time ({performance_data.response_time_ms}ms) exceeded critical threshold"
            if baseline:
                description += f" ({baseline.critical_threshold_ms}ms)"
        elif performance_data.status == 'warning':
            severity = 'medium'
            title = f"High Response Time: {performance_data.target.name}"
            description = f"Response time ({performance_data.response_time_ms}ms) exceeded warning threshold"
            if baseline:
                description += f" ({baseline.warning_threshold_ms}ms)"
        elif performance_data.status == 'error':
            severity = 'high'
            title = f"HTTP Error: {performance_data.target.name}"
            description = f"HTTP {performance_data.status_code} error from {performance_data.target.url}"
        else:
            return  # No alert needed
        
        URLAlert.objects.create(
            target=performance_data.target,
            location=performance_data.location,
            baseline=baseline,
            alert_type=f'response_time_{performance_data.status}',
            severity=severity,
            title=title,
            description=description,
            threshold_value=baseline.critical_threshold_ms if baseline and performance_data.status == 'critical' else (baseline.warning_threshold_ms if baseline else None),
            actual_value=performance_data.response_time_ms,
            triggering_measurement=performance_data
        )
        
    except Exception as e:
        logger.error(f"Error generating alert: {str(e)}")

def dashboard_api(request):
    """
    API endpoint for dashboard real-time data
    """
    try:
        now = timezone.now()
        last_hour = now - timedelta(hours=1)
        
        # Get recent performance summary
        recent_performance = URLPerformanceData.objects.filter(
            timestamp__gte=last_hour
        ).values('target__name', 'location__name', 'status').annotate(
            avg_response_time=Avg('response_time_ms'),
            count=Count('id')
        )
        
        # Get active alerts
        active_alerts = URLAlert.objects.filter(
            status='active'
        ).select_related('target', 'location').order_by('-created_at')[:10]
        
        # Get location status
        locations = MonitoringLocation.objects.filter(is_active=True).annotate(
            last_data=Max('url_performance_data__timestamp')
        )
        
        location_status = []
        for location in locations:
            # Debug location status calculation
            now_debug = timezone.now()
            heartbeat_debug = location.last_heartbeat
            time_diff = now_debug - heartbeat_debug if heartbeat_debug else None
            time_diff_minutes = time_diff.total_seconds() / 60 if time_diff else None
            
            logger.info(f"Location {location.name}: last_heartbeat={heartbeat_debug}, now={now_debug}, diff_minutes={time_diff_minutes}")
            
            status = 'online' if location.last_heartbeat and location.last_heartbeat > now - timedelta(minutes=5) else 'offline'
            location_status.append({
                'id': str(location.id),
                'name': location.name,
                'city': location.city,
                'country': location.country,
                'status': status,
                'last_heartbeat': location.last_heartbeat.isoformat() if location.last_heartbeat else None,
                'latitude': location.latitude,
                'longitude': location.longitude
            })
        
        alerts_data = []
        for alert in active_alerts:
            alerts_data.append({
                'id': str(alert.id),
                'title': alert.title,
                'description': alert.description,
                'severity': alert.severity,
                'target': alert.target.name,
                'location': alert.location.name,
                'created_at': alert.created_at.isoformat(),
                'actual_value': alert.actual_value,
                'threshold_value': alert.threshold_value
            })
        
        performance_data = []
        for perf in recent_performance:
            performance_data.append({
                'target': perf['target__name'],
                'location': perf['location__name'],
                'status': perf['status'],
                'avg_response_time': round(perf['avg_response_time'], 2),
                'count': perf['count']
            })
        
        return JsonResponse({
            'success': True,
            'data': {
                'locations': location_status,
                'alerts': alerts_data,
                'recent_performance': performance_data,
                'timestamp': now.isoformat()
            }
        })
        
    except Exception as e:
        logger.error(f"Dashboard API error: {str(e)}")
        return JsonResponse({'error': 'Internal server error'}, status=500)

@login_required
def performance_history_api(request):
    """
    API endpoint for performance history charts
    """
    try:
        target_id = request.GET.get('target_id')
        location_id = request.GET.get('location_id')
        hours = int(request.GET.get('hours', 24))
        
        if not target_id or not location_id:
            return JsonResponse({'error': 'target_id and location_id are required'}, status=400)
        
        start_time = timezone.now() - timedelta(hours=hours)
        
        performance_data = URLPerformanceData.objects.filter(
            target_id=target_id,
            location_id=location_id,
            timestamp__gte=start_time
        ).order_by('timestamp')
        
        data_points = []
        for data in performance_data:
            data_points.append({
                'timestamp': data.timestamp.isoformat(),
                'response_time_ms': data.response_time_ms,
                'status_code': data.status_code,
                'status': data.status
            })
        
        # Get baseline if exists
        baseline = URLBaseline.objects.filter(
            target_id=target_id,
            location_id=location_id
        ).first()
        
        baseline_data = None
        if baseline:
            baseline_data = {
                'baseline_response_time_ms': baseline.baseline_response_time_ms,
                'warning_threshold_ms': baseline.warning_threshold_ms,
                'critical_threshold_ms': baseline.critical_threshold_ms
            }
        
        return JsonResponse({
            'success': True,
            'data': {
                'performance_data': data_points,
                'baseline': baseline_data,
                'target': URLMonitoringTarget.objects.get(id=target_id).name,
                'location': MonitoringLocation.objects.get(id=location_id).name
            }
        })
        
    except Exception as e:
        logger.error(f"Performance history API error: {str(e)}")
        return JsonResponse({'error': 'Internal server error'}, status=500)

@login_required
@require_http_methods(["POST"])
def acknowledge_alert_api(request, alert_id):
    """
    Acknowledge an alert
    """
    try:
        alert = get_object_or_404(URLAlert, id=alert_id)
        
        alert.status = 'acknowledged'
        alert.acknowledged_by = request.user
        alert.acknowledged_at = timezone.now()
        alert.save()
        
        return JsonResponse({'success': True, 'message': 'Alert acknowledged'})
        
    except Exception as e:
        logger.error(f"Acknowledge alert API error: {str(e)}")
        return JsonResponse({'error': 'Internal server error'}, status=500)

@login_required
@require_http_methods(["POST"])
def resolve_alert_api(request, alert_id):
    """
    Resolve an alert
    """
    try:
        data = json.loads(request.body)
        resolution_notes = data.get('resolution_notes', '')
        
        alert = get_object_or_404(URLAlert, id=alert_id)
        
        alert.status = 'resolved'
        alert.resolved_by = request.user
        alert.resolved_at = timezone.now()
        alert.resolution_notes = resolution_notes
        alert.save()
        
        return JsonResponse({'success': True, 'message': 'Alert resolved'})
        
    except json.JSONDecodeError:
        return JsonResponse({'error': 'Invalid JSON'}, status=400)
    except Exception as e:
        logger.error(f"Resolve alert API error: {str(e)}")
        return JsonResponse({'error': 'Internal server error'}, status=500)

@csrf_exempt
def targets_list_api(request):
    """
    API to get list of monitoring targets for agents
    Filters targets based on agent's location_id if provided
    """
    try:
        location_id = request.GET.get('location_id')
        
        if location_id:
            # Get targets assigned to this specific location via baselines
            baselines = URLBaseline.objects.filter(
                location_id=location_id,
                target__is_active=True
            ).select_related('target')
            
            targets_data = []
            for baseline in baselines:
                target = baseline.target
                targets_data.append({
                    'id': str(target.id),
                    'name': target.name,
                    'url': target.url,
                    'method': target.method,
                    'expected_status_code': target.expected_status_code,
                    'expected_content_pattern': target.expected_content_pattern,
                    'auth_required': target.auth_required,
                    'auth_headers': target.auth_headers,
                    'category': target.category,
                    'priority': target.priority,
                    'baseline': {
                        'baseline_response_time_ms': baseline.baseline_response_time_ms,
                        'warning_threshold_ms': baseline.warning_threshold_ms,
                        'critical_threshold_ms': baseline.critical_threshold_ms
                    }
                })
            
            logger.info(f"Found {len(targets_data)} targets for location {location_id}")
        else:
            # Fallback: return all active targets (for backward compatibility)
            targets = URLMonitoringTarget.objects.filter(is_active=True)
            
            targets_data = []
            for target in targets:
                targets_data.append({
                    'id': str(target.id),
                    'name': target.name,
                    'url': target.url,
                    'method': target.method,
                    'expected_status_code': target.expected_status_code,
                    'expected_content_pattern': target.expected_content_pattern,
                    'auth_required': target.auth_required,
                    'auth_headers': target.auth_headers,
                    'category': target.category,
                    'priority': target.priority
                })
            
            logger.warning("No location_id provided, returning all targets")
        
        return JsonResponse({
            'success': True,
            'targets': targets_data
        })
        
    except Exception as e:
        logger.error(f"Targets list API error: {str(e)}")
        return JsonResponse({'error': 'Internal server error'}, status=500)

@csrf_exempt
@require_http_methods(["POST"])
def test_target_api(request):
    """
    API endpoint to test a URL before creating a target
    """
    import requests
    import time
    
    try:
        data = json.loads(request.body)
        url = data.get('url')
        method = data.get('method', 'GET').upper()
        expected_status_code = data.get('expected_status_code', 200)
        auth_headers = data.get('auth_headers', {})
        content_pattern = data.get('content_pattern', '')
        
        if not url:
            return JsonResponse({'error': 'URL is required'}, status=400)
        
        # Prepare request headers
        headers = {
            'User-Agent': 'ActMon URL Tester/1.0'
        }
        headers.update(auth_headers)
        
        # Start timing
        start_time = time.time()
        
        try:
            # Make the request
            response = requests.request(
                method=method,
                url=url,
                headers=headers,
                timeout=30,
                allow_redirects=True
            )
            
            # Calculate response time
            response_time = (time.time() - start_time) * 1000  # Convert to milliseconds
            
            # Check content pattern if provided
            content_match = None
            if content_pattern:
                content_match = content_pattern.lower() in response.text.lower()
            
            # Determine if test was successful
            status_match = response.status_code == expected_status_code
            success = status_match and (content_match is None or content_match)
            
            return JsonResponse({
                'success': success,
                'response_time': round(response_time, 2),
                'status_code': response.status_code,
                'content_size': len(response.content),
                'content_match': content_match,
                'status_match': status_match,
                'message': 'Test successful' if success else f'Test failed - Status: {response.status_code}, Expected: {expected_status_code}'
            })
            
        except requests.exceptions.RequestException as e:
            return JsonResponse({
                'success': False,
                'message': f'Request failed: {str(e)}',
                'error_type': type(e).__name__
            })
            
    except json.JSONDecodeError:
        return JsonResponse({'error': 'Invalid JSON'}, status=400)
    except Exception as e:
        logger.error(f"Test target API error: {str(e)}")
        return JsonResponse({'error': 'Internal server error'}, status=500)

@csrf_exempt 
@require_http_methods(["POST"])
def create_target_api(request):
    """
    API endpoint to create a new monitoring target with baseline
    """
    try:
        data = json.loads(request.body)
        
        # Required fields
        name = data.get('name')
        url = data.get('url')
        location_id = data.get('location_id')
        
        if not all([name, url, location_id]):
            return JsonResponse({'error': 'name, url, and location_id are required'}, status=400)
        
        # Verify location exists
        try:
            location = MonitoringLocation.objects.get(id=location_id, is_active=True)
        except MonitoringLocation.DoesNotExist:
            return JsonResponse({'error': 'Invalid location_id'}, status=400)
        
        # Check if target with same name already exists
        if URLMonitoringTarget.objects.filter(name=name).exists():
            return JsonResponse({'error': 'Target with this name already exists'}, status=400)
        
        # Create the target
        target = URLMonitoringTarget.objects.create(
            name=name,
            url=url,
            description=data.get('description', ''),
            method=data.get('method', 'GET'),
            expected_status_code=data.get('expected_status_code', 200),
            expected_content_pattern=data.get('expected_content_pattern', ''),
            auth_required=data.get('auth_required', False),
            auth_headers=data.get('auth_headers', {}),
            category=data.get('category', 'other'),
            priority=data.get('priority', 'medium'),
            is_active=True
        )
        
        # Create baseline if provided
        baseline_data = data.get('baseline')
        if baseline_data:
            baseline = URLBaseline.objects.create(
                target=target,
                location=location,
                baseline_response_time_ms=baseline_data.get('baseline_response_time_ms', 1000),
                warning_threshold_ms=baseline_data.get('warning_threshold_ms', 1500),
                critical_threshold_ms=baseline_data.get('critical_threshold_ms', 2000),
                confidence_level=0.95,
                sample_size=1,
                auto_update=True
            )
            
            logger.info(f"Created baseline for target {target.name} at location {location.name}")
        
        logger.info(f"Created new monitoring target: {target.name} for location {location.name}")
        
        return JsonResponse({
            'success': True,
            'message': 'Target created successfully',
            'target_id': str(target.id),
            'target_name': target.name,
            'baseline_created': baseline_data is not None
        })
        
    except json.JSONDecodeError:
        return JsonResponse({'error': 'Invalid JSON'}, status=400)
    except Exception as e:
        logger.error(f"Create target API error: {str(e)}")
        return JsonResponse({'error': f'Internal server error: {str(e)}'}, status=500) 