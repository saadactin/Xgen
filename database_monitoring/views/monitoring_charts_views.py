from django.shortcuts import get_object_or_404
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.db.models import Avg, Max, Min, Count, Q
from django.utils import timezone
from datetime import timedelta
import json
import pytz
from ..models import (
    DatabaseServer, DatabaseInstance, SQLServerMetrics, 
    DatabaseAlert, DatabaseQuery, DatabaseBackupStatus, SQLServerMetricHistory,
    BackupThresholdConfig, ConnectionThresholdConfig
)
from ..utils import SQLServerConnector
from database_monitoring.models import SampledWaitTime
from django.core.exceptions import ValidationError

@login_required
def backup_monitoring_api(request, server_id):
    """API endpoint for backup monitoring data using historical data"""
    print(f"Backup monitoring API called for server_id: {server_id}")
    
    server = get_object_or_404(DatabaseServer, id=server_id)
    print(f"Found server: {server.name}")
    
    # Check permissions
    if not request.user.has_admin_access() and not request.user.has_database_admin_access():
        print(f"Permission denied for user: {request.user.username}")
        return JsonResponse({'error': 'Permission denied'}, status=403)
    
    # For database admins, check if they're assigned to this server
    if request.user.has_database_admin_access() and not request.user.has_admin_access():
        if request.user not in server.assigned_admins.all():
            print(f"Database admin not assigned to server: {request.user.username}")
            return JsonResponse({'error': 'Permission denied'}, status=403)
    
    # Get time range - use requested range or default to 1 hour
    try:
        hours = int(request.GET.get('hours', 1))  # Default to 1 hour
        print(f"Requested time range: {hours} hours")
    except ValueError:
        print(f"Invalid hours parameter: {request.GET.get('hours')}")
        return JsonResponse({
            'success': False,
            'error': 'Invalid parameter',
            'message': 'Invalid hours parameter'
        }, status=400)
    
    # Calculate time threshold using timezone-aware datetime
    from django.utils import timezone
    time_threshold = timezone.now() - timezone.timedelta(hours=hours)
    print(f"Time threshold: {time_threshold}")
    
    try:
        # Get historical data from database for the specified time range
        history_records = SQLServerMetricHistory.objects.filter(
            server=server,
            timestamp__gte=time_threshold
        ).order_by('timestamp')
        
        record_count = history_records.count()
        print(f"Found {record_count} records in the requested time range")
        
        # If no records in the requested time range, return empty response
        if not history_records.exists():
            print("No historical data found in the requested time range")
            return JsonResponse({
                'success': True,
                'message': f'No data available for the last {hours} hour(s)',
                'timestamps': [],
                'active_backup_jobs': [],
                'longest_without_backup': [],
                'longest_without_full_backup': [],
                'longest_without_log_backup': [],
                'transaction_log_size': [],
                'backup_assets': []
            })
        
        # Extract data from historical records
        timestamps = []
        active_jobs_data = []
        longest_without_backup_data = []
        longest_without_full_backup_data = []
        longest_without_log_backup_data = []
        log_size_data = []
        backup_assets_data = []
        
        for record in history_records:
            # Convert timestamp to ISO format for consistent timezone handling
            timestamps.append(timezone.localtime(record.timestamp).isoformat())
            metrics = record.metrics
            
            active_jobs_data.append(metrics.get('active_backup_jobs', 0))
            longest_without_backup_data.append(metrics.get('longest_without_backup', 0))
            longest_without_full_backup_data.append(metrics.get('longest_without_full_backup', 0))
            longest_without_log_backup_data.append(metrics.get('longest_without_log_backup', 0))
            log_size_data.append(metrics.get('transaction_log_size', 0.0))
            backup_assets_data.append(metrics.get('backup_assets', 0.0))
        
        print(f"Returning {len(timestamps)} data points")
        
        return JsonResponse({
            'success': True,
            'timestamps': timestamps,
            'active_backup_jobs': active_jobs_data,
            'longest_without_backup': longest_without_backup_data,
            'longest_without_full_backup': longest_without_full_backup_data,
            'longest_without_log_backup': longest_without_log_backup_data,
            'transaction_log_size': log_size_data,
            'backup_assets': backup_assets_data
        })
        
    except Exception as e:
        print(f"Error processing backup monitoring data: {str(e)}")
        return JsonResponse({
            'success': False,
            'error': 'Server error',
            'message': str(e)
        }, status=500)

@login_required
def connection_monitoring_api(request, server_id):
    """API endpoint for connection monitoring data using individual connection tables"""
    print(f"Connection monitoring API called for server_id: {server_id}")
    server = get_object_or_404(DatabaseServer, id=server_id)
    print(f"Found server: {server.name}")
    
    # Check permissions
    if not request.user.has_admin_access() and not request.user.has_database_admin_access():
        print(f"Permission denied for user: {request.user.username}")
        return JsonResponse({'error': 'Permission denied'}, status=403)
    
    # For database admins, check if they're assigned to this server
    if request.user.has_database_admin_access() and not request.user.has_admin_access():
        if request.user not in server.assigned_admins.all():
            print(f"Database admin not assigned to server: {request.user.username}")
            return JsonResponse({'error': 'Permission denied'}, status=403)
    
    # Get time range - use requested range or default to 1 hour
    try:
        hours = int(request.GET.get('hours', 1))  # Default to 1 hour
        print(f"Requested time range: {hours} hours")
    except ValueError:
        print(f"Invalid hours parameter: {request.GET.get('hours')}")
        return JsonResponse({
            'success': False,
            'error': 'Invalid parameter',
            'message': 'Invalid hours parameter'
        }, status=400)
    
    # Calculate time threshold using timezone-aware datetime
    from django.utils import timezone
    time_threshold = timezone.now() - timezone.timedelta(hours=hours)
    print(f"Time threshold: {time_threshold}")
    
    try:
        # Import the connection models
        from database_monitoring.models import SConnectedDevices, SConnectedUsers, SUserSession, SSystemSession
        
        # Get data from individual connection tables for the specified time range
        devices_records = SConnectedDevices.objects.filter(
            server=server,
            timestamp__gte=time_threshold
        ).order_by('timestamp')
        
        users_records = SConnectedUsers.objects.filter(
            server=server,
            timestamp__gte=time_threshold
        ).order_by('timestamp')
        
        user_sessions_records = SUserSession.objects.filter(
            server=server,
            timestamp__gte=time_threshold
        ).order_by('timestamp')
        
        system_sessions_records = SSystemSession.objects.filter(
            server=server,
            timestamp__gte=time_threshold
        ).order_by('timestamp')
        
        print(f"Found {devices_records.count()} device records, {users_records.count()} user records")
        
        # If no records in the requested time range, return empty response
        if not devices_records.exists() and not users_records.exists():
            print("No connection data found in the requested time range")
            return JsonResponse({
                'success': True,
                'message': f'No data available for the last {hours} hour(s)',
                'timestamps': [],
                'connected_devices': [],
                'connected_users': [],
                'sessions': [],
                'active_sessions': [],
                'blocked_sessions': []
            })
        
        # Create unified data points from all records within the time range
        # Use a more intelligent approach to handle timestamp mismatches
        timestamps = []
        connected_devices_data = []
        connected_users_data = []
        sessions_data = []
        active_sessions_data = []
        blocked_sessions_data = []
        
        # Get all records and create a time-based lookup
        device_lookup = {d.timestamp: d.connected_devices for d in devices_records}
        user_lookup = {u.timestamp: u.connected_users for u in users_records}
        session_lookup = {s.timestamp: s.system_sessions for s in system_sessions_records}
        user_session_lookup = {us.timestamp: us.user_sessions for us in user_sessions_records}
        
        # Get all unique timestamps
        all_timestamps = sorted(set(list(device_lookup.keys()) + list(user_lookup.keys()) + list(session_lookup.keys())))
        
        if all_timestamps:
            print(f"Processing {len(all_timestamps)} unique timestamps")
            
            for timestamp in all_timestamps:
                # Convert to IST for display
                ist_timestamp = timezone.localtime(timestamp).isoformat()
                timestamps.append(ist_timestamp)
                
                # Get values with fallback to nearest available data
                device_val = device_lookup.get(timestamp, 0)
                user_val = user_lookup.get(timestamp, 0)
                session_val = session_lookup.get(timestamp, 0)
                user_session_val = user_session_lookup.get(timestamp, 0)
                
                # If we don't have data for this exact timestamp, try to find the closest available data
                if device_val == 0 and device_lookup:
                    # Find the closest device data within 5 minutes
                    closest_device_ts = min(device_lookup.keys(), key=lambda x: abs((x - timestamp).total_seconds()))
                    if abs((closest_device_ts - timestamp).total_seconds()) <= 300:  # 5 minutes
                        device_val = device_lookup[closest_device_ts]
                
                if user_val == 0 and user_lookup:
                    # Find the closest user data within 5 minutes
                    closest_user_ts = min(user_lookup.keys(), key=lambda x: abs((x - timestamp).total_seconds()))
                    if abs((closest_user_ts - timestamp).total_seconds()) <= 300:  # 5 minutes
                        user_val = user_lookup[closest_user_ts]
                
                if session_val == 0 and session_lookup:
                    # Find the closest session data within 5 minutes
                    closest_session_ts = min(session_lookup.keys(), key=lambda x: abs((x - timestamp).total_seconds()))
                    if abs((closest_session_ts - timestamp).total_seconds()) <= 300:  # 5 minutes
                        session_val = session_lookup[closest_session_ts]
                
                if user_session_val == 0 and user_session_lookup:
                    # Find the closest user session data within 5 minutes
                    closest_user_session_ts = min(user_session_lookup.keys(), key=lambda x: abs((x - timestamp).total_seconds()))
                    if abs((closest_user_session_ts - timestamp).total_seconds()) <= 300:  # 5 minutes
                        user_session_val = user_session_lookup[closest_user_session_ts]
                
                # Add the data points
                connected_devices_data.append(device_val)
                connected_users_data.append(user_val)
                sessions_data.append(session_val)
                active_sessions_data.append(user_session_val)
                blocked_sessions_data.append(0)  # We don't have blocked sessions data
        
        print(f"Returning {len(timestamps)} data points from connection tables")
        if timestamps:
            print(f"First timestamp: {timestamps[0]}")
            print(f"Last timestamp: {timestamps[-1]}")
            print(f"Time range: {len(timestamps)} hours")
        
        return JsonResponse({
            'success': True,
            'timestamps': timestamps,
            'connected_devices': connected_devices_data,
            'connected_users': connected_users_data,
            'sessions': sessions_data,
            'active_sessions': active_sessions_data,
            'blocked_sessions': blocked_sessions_data
        })
        
    except Exception as e:
        print(f"Error processing connection monitoring data: {str(e)}")
        return JsonResponse({
            'success': False,
            'error': 'Server error',
            'message': str(e)
        }, status=500)

@login_required
def connected_devices_api(request, server_id):
    """API endpoint for connected devices data"""
    print(f"Connected devices API called for server_id: {server_id}")
    server = get_object_or_404(DatabaseServer, id=server_id)
    
    # Check permissions
    if not request.user.has_admin_access() and not request.user.has_database_admin_access():
        return JsonResponse({'error': 'Permission denied'}, status=403)
    
    if request.user.has_database_admin_access() and not request.user.has_admin_access():
        if request.user not in server.assigned_admins.all():
            return JsonResponse({'error': 'Permission denied'}, status=403)
    
    try:
        from database_monitoring.models import SConnectedDevices
        
        # Get all records for this server, ordered by timestamp
        records = SConnectedDevices.objects.filter(
            server=server
        ).order_by('timestamp')
        
        print(f"Found {records.count()} records for server {server.name}")
        
        if not records.exists():
            return JsonResponse({
                'success': True,
                'message': 'No data available',
                'timestamps': [],
                'connected_devices': []
            })
        
        timestamps = []
        connected_devices_data = []
        
        for record in records:
            timestamps.append(timezone.localtime(record.timestamp).isoformat())
            connected_devices_data.append(record.connected_devices)
        
        print(f"Returning {len(timestamps)} data points")
        
        return JsonResponse({
            'success': True,
            'timestamps': timestamps,
            'connected_devices': connected_devices_data
        })
        
    except Exception as e:
        print(f"Error processing connected devices data: {str(e)}")
        return JsonResponse({
            'success': False,
            'error': 'Server error',
            'message': str(e)
        }, status=500)

@login_required
def connected_users_api(request, server_id):
    """API endpoint for connected users data"""
    print(f"Connected users API called for server_id: {server_id}")
    server = get_object_or_404(DatabaseServer, id=server_id)
    
    # Check permissions
    if not request.user.has_admin_access() and not request.user.has_database_admin_access():
        return JsonResponse({'error': 'Permission denied'}, status=403)
    
    if request.user.has_database_admin_access() and not request.user.has_admin_access():
        if request.user not in server.assigned_admins.all():
            return JsonResponse({'error': 'Permission denied'}, status=403)
    
    try:
        from database_monitoring.models import SConnectedUsers
        
        # Get all records for this server, ordered by timestamp
        records = SConnectedUsers.objects.filter(
            server=server
        ).order_by('timestamp')
        
        print(f"Found {records.count()} records for server {server.name}")
        
        if not records.exists():
            return JsonResponse({
                'success': True,
                'message': 'No data available',
                'timestamps': [],
                'connected_users': []
            })
        
        timestamps = []
        connected_users_data = []
        
        for record in records:
            timestamps.append(timezone.localtime(record.timestamp).isoformat())
            connected_users_data.append(record.connected_users)
        
        print(f"Returning {len(timestamps)} data points")
        
        return JsonResponse({
            'success': True,
            'timestamps': timestamps,
            'connected_users': connected_users_data
        })
        
    except Exception as e:
        print(f"Error processing connected users data: {str(e)}")
        return JsonResponse({
            'success': False,
            'error': 'Server error',
            'message': str(e)
        }, status=500)

@login_required
def user_sessions_api(request, server_id):
    """API endpoint for user sessions data"""
    print(f"User sessions API called for server_id: {server_id}")
    server = get_object_or_404(DatabaseServer, id=server_id)
    
    # Check permissions
    if not request.user.has_admin_access() and not request.user.has_database_admin_access():
        return JsonResponse({'error': 'Permission denied'}, status=403)
    
    if request.user.has_database_admin_access() and not request.user.has_admin_access():
        if request.user not in server.assigned_admins.all():
            return JsonResponse({'error': 'Permission denied'}, status=403)
    
    try:
        from database_monitoring.models import SUserSession
        
        # Get all records for this server, ordered by timestamp
        records = SUserSession.objects.filter(
            server=server
        ).order_by('timestamp')
        
        print(f"Found {records.count()} records for server {server.name}")
        
        if not records.exists():
            return JsonResponse({
                'success': True,
                'message': 'No data available',
                'timestamps': [],
                'user_sessions': []
            })
        
        timestamps = []
        user_sessions_data = []
        
        for record in records:
            timestamps.append(timezone.localtime(record.timestamp).isoformat())
            user_sessions_data.append(record.user_sessions)
        
        print(f"Returning {len(timestamps)} data points")
        
        return JsonResponse({
            'success': True,
            'timestamps': timestamps,
            'user_sessions': user_sessions_data
        })
        
    except Exception as e:
        print(f"Error processing user sessions data: {str(e)}")
        return JsonResponse({
            'success': False,
            'error': 'Server error',
            'message': str(e)
        }, status=500)

@login_required
def system_sessions_api(request, server_id):
    """API endpoint for system sessions data"""
    print(f"System sessions API called for server_id: {server_id}")
    server = get_object_or_404(DatabaseServer, id=server_id)
    
    # Check permissions
    if not request.user.has_admin_access() and not request.user.has_database_admin_access():
        return JsonResponse({'error': 'Permission denied'}, status=403)
    
    if request.user.has_database_admin_access() and not request.user.has_admin_access():
        if request.user not in server.assigned_admins.all():
            return JsonResponse({'error': 'Permission denied'}, status=403)
    
    try:
        from database_monitoring.models import SSystemSession
        
        # Get all records for this server, ordered by timestamp
        records = SSystemSession.objects.filter(
            server=server
        ).order_by('timestamp')
        
        print(f"Found {records.count()} records for server {server.name}")
        
        if not records.exists():
            return JsonResponse({
                'success': True,
                'message': 'No data available',
                'timestamps': [],
                'system_sessions': []
            })
        
        timestamps = []
        system_sessions_data = []
        
        for record in records:
            timestamps.append(timezone.localtime(record.timestamp).isoformat())
            system_sessions_data.append(record.system_sessions)
        
        print(f"Returning {len(timestamps)} data points")
        
        return JsonResponse({
            'success': True,
            'timestamps': timestamps,
            'system_sessions': system_sessions_data
        })
        
    except Exception as e:
        print(f"Error processing system sessions data: {str(e)}")
        return JsonResponse({
            'success': False,
            'error': 'Server error',
            'message': str(e)
        }, status=500)

@login_required
def cpu_monitoring_api(request, server_id):
    """API endpoint for CPU monitoring data using historical data"""
    print(f"CPU monitoring API called for server_id: {server_id}")
    server = get_object_or_404(DatabaseServer, id=server_id)
    print(f"Found server: {server.name}")
    
    # Check permissions
    if not request.user.has_admin_access() and not request.user.has_database_admin_access():
        print(f"Permission denied for user: {request.user.username}")
        return JsonResponse({'error': 'Permission denied'}, status=403)
    
    # For database admins, check if they're assigned to this server
    if request.user.has_database_admin_access() and not request.user.has_admin_access():
        if request.user not in server.assigned_admins.all():
            print(f"Database admin not assigned to server: {request.user.username}")
            return JsonResponse({'error': 'Permission denied'}, status=403)
    
    # Get time range - use requested range or default to 1 hour
    try:
        hours = int(request.GET.get('hours', 1))  # Default to 1 hour
        print(f"Requested time range: {hours} hours")
    except ValueError:
        print(f"Invalid hours parameter: {request.GET.get('hours')}")
        return JsonResponse({
            'success': False,
            'error': 'Invalid parameter',
            'message': 'Invalid hours parameter'
        }, status=400)
    
    # Calculate time threshold using timezone-aware datetime
    from django.utils import timezone
    current_time = timezone.now()
    time_threshold = current_time - timezone.timedelta(hours=hours)
    print(f"Current time: {current_time}")
    print(f"Time threshold: {time_threshold}")
    
    try:
        # First, clean up old data (older than 30 days)
        cleanup_threshold = current_time - timezone.timedelta(days=30)
        SQLServerMetricHistory.objects.filter(
            server=server,
            timestamp__lt=cleanup_threshold
        ).delete()
        
        # Get historical data from database for the specified time range
        history_records = SQLServerMetricHistory.objects.filter(
            server=server,
            timestamp__gte=time_threshold,
            timestamp__lte=current_time  # Add upper bound
        ).order_by('timestamp')
        
        record_count = history_records.count()
        print(f"Found {record_count} records in the requested time range")
        
        # Debug output
        if record_count > 0:
            first_record = history_records.first()
            last_record = history_records.last()
            print(f"First record timestamp: {first_record.timestamp}")
            print(f"Last record timestamp: {last_record.timestamp}")
            print(f"Time range: {(last_record.timestamp - first_record.timestamp).total_seconds() / 3600:.2f} hours")
        
        # If no records in the requested time range, return empty response
        if not history_records.exists():
            print("No historical data found in the requested time range")
            return JsonResponse({
                'success': True,
                'message': f'No data available for the last {hours} hour(s)',
                'timestamps': [],
                'core_count': [],
                'instance_cpu_utilization': [],
                'os_cpu_utilization': [],
                'signal_waits': [],
                'round_trip_time_ms': []
            })
        
        # Extract data from historical records
        timestamps = []
        core_count_data = []
        instance_cpu_data = []
        os_cpu_data = []
        signal_waits_data = []
        round_trip_time_data = []
        
        for record in history_records:
            # Skip records outside the time range (extra safety check)
            if record.timestamp < time_threshold or record.timestamp > current_time:
                continue
                
            # Convert timestamp to ISO format for consistent timezone handling
            local_ts = timezone.localtime(record.timestamp)
            timestamps.append(local_ts.isoformat())
            metrics = record.metrics
            
            core_count_data.append(metrics.get('core_count', 0))
            instance_cpu_data.append(metrics.get('instance_cpu_utilization', 0.0))
            os_cpu_data.append(metrics.get('os_cpu_utilization', 0.0))
            signal_waits_data.append(metrics.get('signal_waits', 0.0))
            round_trip_time_data.append(metrics.get('round_trip_time_ms', 0.0))
        
        print(f"Returning {len(timestamps)} data points")
        print(f"First timestamp: {timestamps[0] if timestamps else 'None'}")
        print(f"Last timestamp: {timestamps[-1] if timestamps else 'None'}")
        
        return JsonResponse({
            'success': True,
            'timestamps': timestamps,
            'core_count': core_count_data,
            'instance_cpu_utilization': instance_cpu_data,
            'os_cpu_utilization': os_cpu_data,
            'signal_waits': signal_waits_data,
            'round_trip_time_ms': round_trip_time_data
        })
        
    except Exception as e:
        print(f"Error processing CPU monitoring data: {str(e)}")
        return JsonResponse({
            'success': False,
            'error': 'Server error',
            'message': str(e)
        }, status=500)

@login_required
def disk_monitoring_api(request, server_id):
    """API endpoint for disk monitoring data using historical data"""
    print(f"Disk monitoring API called for server_id: {server_id}")
    server = get_object_or_404(DatabaseServer, id=server_id)
    
    # Check permissions
    if not request.user.has_admin_access() and not request.user.has_database_admin_access():
        print(f"Permission denied for user: {request.user.username}")
        return JsonResponse({'error': 'Permission denied'}, status=403)
    
    # For database admins, check if they're assigned to this server
    if request.user.has_database_admin_access() and not request.user.has_admin_access():
        if request.user not in server.assigned_admins.all():
            print(f"Database admin not assigned to server: {request.user.username}")
            return JsonResponse({'error': 'Permission denied'}, status=403)
    
    # Get time range - use requested range or default to 1 hour
    try:
        hours = int(request.GET.get('hours', 1))  # Default to 1 hour
        print(f"Requested time range: {hours} hours")
    except ValueError:
        print(f"Invalid hours parameter: {request.GET.get('hours')}")
        return JsonResponse({
            'success': False,
            'error': 'Invalid parameter',
            'message': 'Invalid hours parameter'
        }, status=400)
    
    # Calculate time threshold using timezone-aware datetime
    from django.utils import timezone
    time_threshold = timezone.now() - timezone.timedelta(hours=hours)
    print(f"Time threshold: {time_threshold}")
    
    try:
        # Get historical data from SQLServerMetricHistory for page reads/writes
        history_records = SQLServerMetricHistory.objects.filter(
            server=server,
            timestamp__gte=time_threshold
        ).order_by('timestamp')
        
        # Get drive I/O data from SQLDriveIOStats for latency and I/O stats
        from ..models import SQLDriveIOStats
        drive_io_records = SQLDriveIOStats.objects.filter(
            server=server,
            collected_at__gte=time_threshold
        ).order_by('collected_at')
        
        history_count = history_records.count()
        drive_io_count = drive_io_records.count()
        print(f"Found {history_count} history records and {drive_io_count} drive I/O records in the requested time range")
        
        # If no records in the requested time range, return empty response
        if not history_records.exists() and not drive_io_records.exists():
            print("No data found in the requested time range")
            return JsonResponse({
                'success': True,
                'message': f'No data available for the last {hours} hour(s)',
                'timestamps': [],
                'disk_queue_length': [],
                'page_reads': [],
                'page_writes': [],
                'total_reads': [],
                'total_writes': [],
                'read_latency': [],
                'write_latency': [],
                'total_io_wait': [],
                'read_io_wait': [],
                'write_io_wait': []
            })
        
        # Use individual drive I/O records instead of grouping by timestamp
        # This provides more granular data for the charts
        sorted_drive_records = sorted(drive_io_records, key=lambda x: x.collected_at)
        
        # Create a mapping of history data by timestamp for interpolation
        history_data_map = {}
        for record in history_records:
            timestamp_key = timezone.localtime(record.timestamp).isoformat()
            metrics = record.metrics
            history_data_map[timestamp_key] = {
                'page_reads': metrics.get('page_reads_per_sec', 0),
                'page_writes': metrics.get('page_writes_per_sec', 0),
                'avg_io_wait_sec_per_file': metrics.get('avg_io_wait_sec_per_file', 0),
                'avg_read_io_wait_sec': metrics.get('avg_read_io_wait_sec', 0),
                'avg_write_io_wait_sec': metrics.get('avg_write_io_wait_sec', 0)
            }
        
        # Extract data using individual drive I/O records as primary timeline
        timestamps = []
        page_reads_data = []
        page_writes_data = []
        total_reads_data = []
        total_writes_data = []
        read_latency_data = []
        write_latency_data = []
        total_io_wait_data = []
        read_io_wait_data = []
        write_io_wait_data = []
        
        # Get the latest history data for interpolation
        latest_history = None
        if history_data_map:
            latest_timestamp = max(history_data_map.keys())
            latest_history = history_data_map[latest_timestamp]
        
        # Get the most recent history record for I/O wait fallback
        latest_history_record = history_records.order_by('-timestamp').first()
        latest_io_wait_data = None
        if latest_history_record:
            latest_io_wait_data = latest_history_record.metrics
        
        for record in sorted_drive_records:
            timestamp_key = record.collected_at.isoformat()
            timestamps.append(timestamp_key)
            
            # For page reads/writes, use history data if available, otherwise use latest or estimate
            if timestamp_key in history_data_map:
                page_reads_data.append(history_data_map[timestamp_key]['page_reads'])
                page_writes_data.append(history_data_map[timestamp_key]['page_writes'])
            elif latest_history:
                # Use the latest available history data for this timestamp
                page_reads_data.append(latest_history['page_reads'])
                page_writes_data.append(latest_history['page_writes'])
            else:
                # No history data available, use 0
                page_reads_data.append(0)
                page_writes_data.append(0)
            
            # Use individual drive I/O data for reads/writes and latency
            total_reads_data.append(record.num_of_reads)
            total_writes_data.append(record.num_of_writes)
            read_latency_data.append(record.read_latency_ms)
            write_latency_data.append(record.write_latency_ms)  # Using actual write latency
            
            # Use history data for I/O wait metrics (more accurate)
            if timestamp_key in history_data_map:
                history_data = history_data_map[timestamp_key]
                total_io_wait_data.append(history_data.get('avg_io_wait_sec_per_file', 0))
                read_io_wait_data.append(history_data.get('avg_read_io_wait_sec', 0))
                write_io_wait_data.append(history_data.get('avg_write_io_wait_sec', 0))
            elif latest_io_wait_data:
                # Use the latest available history data for this timestamp
                total_io_wait_data.append(latest_io_wait_data.get('avg_io_wait_sec_per_file', 0))
                read_io_wait_data.append(latest_io_wait_data.get('avg_read_io_wait_sec', 0))
                write_io_wait_data.append(latest_io_wait_data.get('avg_write_io_wait_sec', 0))
            else:
                # Fallback to drive I/O data if no history available
                total_io_wait_data.append(record.total_io_stall_ms / 1000)  # Convert to seconds
                read_io_wait_data.append(record.io_stall_read_ms / 1000)  # Convert to seconds
                write_io_wait_data.append(record.io_stall_write_ms / 1000)  # Convert to seconds
        
        print(f"Returning {len(timestamps)} data points")
        
        # Get the latest history timestamp for display
        latest_history_timestamp = None
        if latest_history_record:
            latest_history_timestamp = timezone.localtime(latest_history_record.timestamp).isoformat()
        
        return JsonResponse({
            'success': True,
            'timestamps': timestamps,
            'latest_history_timestamp': latest_history_timestamp,  # Add latest history timestamp
            'disk_queue_length': [0] * len(timestamps),  # Not available in drive I/O stats
            'page_reads': page_reads_data,
            'page_writes': page_writes_data,
            'total_reads': total_reads_data,
            'total_writes': total_writes_data,
            'read_latency': read_latency_data,
            'write_latency': write_latency_data,
            'total_io_wait': total_io_wait_data,
            'read_io_wait': read_io_wait_data,
            'write_io_wait': write_io_wait_data
        })
        
    except Exception as e:
        print(f"Error processing disk monitoring data: {str(e)}")
        return JsonResponse({
            'success': False,
            'error': 'Server error',
            'message': str(e)
        }, status=500)

@login_required
def active_backup_jobs_api(request, server_id):
    """API endpoint for active backup jobs using sys.dm_exec_requests"""
    print(f"Active backup jobs API called for server_id: {server_id}")
    
    server = get_object_or_404(DatabaseServer, id=server_id)
    print(f"Found server: {server.name}")
    
    # Check permissions
    if not request.user.has_admin_access() and not request.user.has_database_admin_access():
        print(f"Permission denied for user: {request.user.username}")
        return JsonResponse({'error': 'Permission denied'}, status=403)
    
    # For database admins, check if they're assigned to this server
    if request.user.has_database_admin_access() and not request.user.has_admin_access():
        if request.user not in server.assigned_admins.all():
            print(f"Database admin not assigned to server: {request.user.username}")
            return JsonResponse({'error': 'Permission denied'}, status=403)
    
    try:
        # Use SQLServerConnector to execute the query
        from ..utils import SQLServerConnector
        connector = SQLServerConnector(server)
        conn = connector._get_connection()
        cursor = conn.cursor()
        
        # Execute the active backup jobs query - simplified count version
        active_backup_query = """
        SELECT 
            count(*) as active_backup_count
        FROM sys.dm_exec_requests r
        JOIN sys.dm_exec_sessions s ON r.session_id = s.session_id
        CROSS APPLY sys.dm_exec_sql_text(r.sql_handle) AS t
        WHERE r.command IN ('BACKUP DATABASE', 'BACKUP LOG');
        """
        
        cursor.execute(active_backup_query)
        result = cursor.fetchone()
        
        # Get the count of active backup jobs
        active_backup_count = result[0] if result else 0
        
        response_data = {
            'success': True,
            'active_backup_count': active_backup_count,
            'total_count': active_backup_count
        }
        
        print(f"Found {active_backup_count} active backup jobs")
        return JsonResponse(response_data)
        
    except Exception as e:
        print(f"Error in active backup jobs API: {str(e)}")
        return JsonResponse({
            'success': False,
            'error': str(e),
            'message': 'Failed to retrieve active backup jobs data'
        }, status=500) 

@login_required
def detailed_backup_status_api(request, server_id):
    """API endpoint for detailed backup status per database"""
    print(f"=== DETAILED BACKUP STATUS API CALLED ===")
    print(f"Server ID: {server_id}")
    print(f"Request method: {request.method}")
    print(f"User: {request.user.username}")
    print(f"User permissions - Admin: {request.user.has_admin_access()}, DB Admin: {request.user.has_database_admin_access()}")
    
    # Simple test response to verify the endpoint works
    if request.GET.get('test') == 'true':
        print(f"Returning test response")
        return JsonResponse({
            'success': True,
            'message': 'Test response - API endpoint is working',
            'test': True
        })
    
    try:
        server = get_object_or_404(DatabaseServer, id=server_id)
        print(f"Found server: {server.name}")
        print(f"Server status: {server.status}")
        print(f"Server hostname: {server.hostname}:{server.port}")
    except Exception as e:
        print(f"Error getting server: {str(e)}")
        return JsonResponse({
            'success': False,
            'error': f'Server not found: {str(e)}',
            'message': 'Server not found or invalid server ID'
        }, status=404)
    
    # Check permissions
    if not request.user.has_admin_access() and not request.user.has_database_admin_access():
        print(f"Permission denied for user: {request.user.username}")
        return JsonResponse({'error': 'Permission denied'}, status=403)
    
    # For database admins, check if they're assigned to this server
    if request.user.has_database_admin_access() and not request.user.has_admin_access():
        if request.user not in server.assigned_admins.all():
            print(f"Database admin not assigned to server: {request.user.username}")
            return JsonResponse({'error': 'Permission denied'}, status=403)
    
    print(f"Permissions check passed for user: {request.user.username}")
    
    conn = None
    cursor = None
    try:
        print(f"Attempting to create SQLServerConnector for server: {server.name}")
        # Use SQLServerConnector to execute the query
        from ..utils import SQLServerConnector
        connector = SQLServerConnector(server)
        print(f"SQLServerConnector created successfully")
        
        try:
            print(f"Attempting to connect to server: {server.name}")
            conn = connector._get_connection()
            cursor = conn.cursor()
            print(f"Successfully connected to server: {server.name}")
        except Exception as conn_error:
            print(f"Connection error for server {server.name}: {str(conn_error)}")
            return JsonResponse({
                'success': False,
                'error': f'Connection failed: {str(conn_error)}',
                'message': 'Failed to connect to SQL Server. Check server status and credentials.'
            }, status=500)
        
        # First, get database creation dates and states
        try:
            print(f"Executing database info query...")
            db_info_query = """
            SELECT 
                d.name,
                d.recovery_model_desc,
                d.create_date,
                d.state_desc,
                DATABASEPROPERTYEX(d.name, 'Status') as status
            FROM sys.databases d
            WHERE d.name NOT IN ('tempdb')
            """
            
            cursor.execute(db_info_query)
            db_info_raw = cursor.fetchall()
            db_info_results = {}
            for row in db_info_raw:
                db_name = row[0]
                # Handle bytes in database info as well
                db_info_results[db_name] = {
                    'recovery_model': row[1] if not isinstance(row[1], bytes) else row[1].decode('utf-8', errors='ignore'),
                    'create_date': row[2].isoformat() if hasattr(row[2], 'isoformat') else str(row[2]),
                    'state': row[3] if not isinstance(row[3], bytes) else row[3].decode('utf-8', errors='ignore'),
                    'status': row[4] if not isinstance(row[4], bytes) else row[4].decode('utf-8', errors='ignore')
                }
            print(f"Successfully retrieved database info for {len(db_info_results)} databases")
            
        except Exception as db_info_error:
            print(f"Database info query error: {str(db_info_error)}")
            return JsonResponse({
                'success': False,
                'error': f'Database info query failed: {str(db_info_error)}',
                'message': 'Failed to retrieve database information. Check SQL Server permissions.'
            }, status=500)
        
        # Execute the detailed backup status query with error handling
        try:
            print(f"Executing detailed backup status query...")
            detailed_backup_query = """
            SELECT 
                d.name AS [Database Name],
                d.recovery_model_desc AS [Recovery Model],
                d.create_date AS [Create Date],

                -- Last full backup
                MAX(CASE WHEN b.type = 'D' THEN b.backup_finish_date END) AS [Last Full Backup],

                -- Last differential backup
                MAX(CASE WHEN b.type = 'I' THEN b.backup_finish_date END) AS [Last Differential Backup],

                -- Last log backup
                MAX(CASE WHEN b.type = 'L' THEN b.backup_finish_date END) AS [Last Log Backup],

                -- Days since last full backup
                DATEDIFF(DAY, MAX(CASE WHEN b.type = 'D' THEN b.backup_finish_date END), GETDATE()) AS [Days Since Last Full Backup],

                -- Days since last diff backup
                DATEDIFF(DAY, MAX(CASE WHEN b.type = 'I' THEN b.backup_finish_date END), GETDATE()) AS [Days Since Last Differential Backup],

                -- Hours since last log backup
                DATEDIFF(HOUR, MAX(CASE WHEN b.type = 'L' THEN b.backup_finish_date END), GETDATE()) AS [Hours Since Last Log Backup]

            FROM sys.databases d
            LEFT JOIN msdb.dbo.backupset b 
                ON b.database_name = d.name
                AND b.type IN ('D', 'I', 'L')  -- D = Full, I = Diff, L = Log

            WHERE d.name NOT IN ('tempdb')  -- tempdb is never backed up

            GROUP BY 
                d.name, 
                d.recovery_model_desc,
                d.create_date

            ORDER BY 
                [Days Since Last Full Backup] DESC,
                [Days Since Last Differential Backup] DESC,
                [Hours Since Last Log Backup] DESC;
            """
            
            cursor.execute(detailed_backup_query)
            results = cursor.fetchall()
            print(f"Successfully retrieved backup status for {len(results)} query results")
            
        except Exception as backup_query_error:
            print(f"Backup query error: {str(backup_query_error)}")
            # If msdb access fails, provide basic database info without backup history
            try:
                print(f"Attempting fallback query...")
                # Fallback: provide database list without backup history
                fallback_query = """
                SELECT 
                    d.name AS [Database Name],
                    d.recovery_model_desc AS [Recovery Model],
                    d.create_date AS [Create Date],
                    NULL AS [Last Full Backup],
                    NULL AS [Last Differential Backup],
                    NULL AS [Last Log Backup],
                    NULL AS [Days Since Last Full Backup],
                    NULL AS [Days Since Last Differential Backup],
                    NULL AS [Hours Since Last Log Backup]
                FROM sys.databases d
                WHERE d.name NOT IN ('tempdb')
                ORDER BY d.name;
                """
                
                cursor.execute(fallback_query)
                results = cursor.fetchall()
                print(f"Used fallback query, retrieved {len(results)} databases without backup history")
                
            except Exception as fallback_error:
                print(f"Fallback query also failed: {str(fallback_error)}")
                return JsonResponse({
                    'success': False,
                    'error': f'Backup status query failed: {str(backup_query_error)}. Fallback also failed: {str(fallback_error)}',
                    'message': 'Failed to retrieve backup status. This may be due to insufficient permissions to access msdb database or backup history tables.'
                }, status=500)
        
        # Get column names
        columns = [column[0] for column in cursor.description]
        print(f"Query returned columns: {columns}")
        
        # Get current backup threshold configuration
        try:
            print(f"Getting backup threshold configuration...")
            backup_config = BackupThresholdConfig.get_thresholds()
            print(f"Backup config retrieved successfully")
        except Exception as config_error:
            print(f"Failed to get backup config, using defaults: {str(config_error)}")
            # Create a default config object if database config fails
            class DefaultConfig:
                full_backup_warning_threshold = 3
                full_backup_critical_threshold = 7
                log_backup_warning_threshold = 12
                log_backup_critical_threshold = 24
                diff_backup_warning_threshold = 2
                diff_backup_critical_threshold = 4
                simple_backup_warning_threshold = 3
                simple_backup_critical_threshold = 7
                new_database_threshold = 24
            backup_config = DefaultConfig()
        
        # Convert results to list of dictionaries
        print(f"Processing {len(results)} database rows...")
        backup_status_list = []
        for i, row in enumerate(results):
            try:
                print(f"Processing row {i+1}/{len(results)}: {row[0] if row else 'Unknown'}")
                db_data = {}
                for j, value in enumerate(row):
                    # Handle different data types for JSON serialization
                    if value is None:
                        db_data[columns[j]] = None
                    elif isinstance(value, bytes):
                        # Convert bytes to string representation
                        try:
                            db_data[columns[j]] = value.decode('utf-8')
                        except UnicodeDecodeError:
                            # If UTF-8 decode fails, use hex representation
                            db_data[columns[j]] = value.hex()
                    elif hasattr(value, 'isoformat'):
                        # Handle datetime objects
                        db_data[columns[j]] = value.isoformat()
                    elif isinstance(value, (int, float, str, bool)):
                        # Handle basic types
                        db_data[columns[j]] = value
                    else:
                        # Convert any other type to string
                        db_data[columns[j]] = str(value)
                
                # Get database info
                db_name = db_data['Database Name']
                db_info = db_info_results.get(db_name, {})
                
                # Determine backup health status based on recovery model using configurable thresholds
                recovery_model = db_data['Recovery Model']
                full_days = db_data['Days Since Last Full Backup']
                diff_days = db_data['Days Since Last Differential Backup']
                log_hours = db_data['Hours Since Last Log Backup']
                create_date = db_data['Create Date']
                
                # Initialize status as Good
                status = 'Good'
                status_class = 'success'
                
                # Calculate days since creation
                from datetime import datetime
                try:
                    create_date_obj = datetime.fromisoformat(create_date.rstrip('Z'))
                    days_since_creation = (datetime.now() - create_date_obj).days
                except:
                    days_since_creation = 999  # Default to old database if date parsing fails
                
                # Check if database is within the new database grace period (convert hours to fraction of days)
                new_db_threshold_days = backup_config.new_database_threshold / 24.0
                
                # For newly created databases within grace period, don't mark as critical
                if days_since_creation < new_db_threshold_days:
                    status = 'New'
                    status_class = 'info'
                else:
                    # For SIMPLE recovery model, only check full backup
                    if recovery_model == 'SIMPLE':
                        if full_days is None:
                            if days_since_creation > backup_config.simple_backup_critical_threshold:
                                status = 'Critical'
                                status_class = 'danger'
                            elif days_since_creation > backup_config.simple_backup_warning_threshold:
                                status = 'Warning'
                                status_class = 'warning'
                            else:
                                status = 'New'
                                status_class = 'info'
                        elif full_days >= backup_config.simple_backup_critical_threshold:
                            status = 'Critical'
                            status_class = 'danger'
                        elif full_days >= backup_config.simple_backup_warning_threshold:
                            status = 'Warning'
                            status_class = 'warning'
                    else:
                        # For FULL and BULK_LOGGED recovery models, check both full and log backups
                        if full_days is None:
                            if days_since_creation > backup_config.full_backup_critical_threshold:
                                status = 'Critical'
                                status_class = 'danger'
                            elif days_since_creation > backup_config.full_backup_warning_threshold:
                                status = 'Warning'
                                status_class = 'warning'
                            else:
                                status = 'New'
                                status_class = 'info'
                        elif full_days >= backup_config.full_backup_critical_threshold:
                            status = 'Critical'
                            status_class = 'danger'
                        elif full_days >= backup_config.full_backup_warning_threshold:
                            status = 'Warning'
                            status_class = 'warning'
                        
                        # Only check log backup status for non-SIMPLE recovery models
                        if log_hours is not None and log_hours >= backup_config.log_backup_critical_threshold:
                            status = 'Critical'
                            status_class = 'danger'
                        elif log_hours is not None and log_hours >= backup_config.log_backup_warning_threshold:
                            status = 'Warning'
                            status_class = 'warning'
                
                # Add database state information
                db_data['Database State'] = db_info.get('state', 'UNKNOWN')
                db_data['Database Status'] = db_info.get('status', 'UNKNOWN')
                db_data['Days Since Creation'] = days_since_creation
                db_data['Status'] = status
                db_data['StatusClass'] = status_class
                
                backup_status_list.append(db_data)
                print(f"Successfully processed database: {db_name}")
                
            except Exception as row_error:
                print(f"Error processing database row {i+1}: {str(row_error)}")
                continue  # Skip this row and continue with others
        
        print(f"Creating response data...")
        response_data = {
            'success': True,
            'backup_status': backup_status_list,
            'total_databases': len(backup_status_list)
        }
        
        print(f"Response data created successfully")
        print(f"Response data keys: {list(response_data.keys())}")
        print(f"Backup status list length: {len(backup_status_list)}")
        print(f"=== SUCCESS: Found backup status for {len(backup_status_list)} databases ===")
        
        # Debug: Check for bytes objects in the response data
        print(f"Checking for bytes objects in response data...")
        def check_for_bytes(obj, path=""):
            if isinstance(obj, bytes):
                print(f"FOUND BYTES at {path}: {type(obj)} - {obj[:50]}...")
                return True
            elif isinstance(obj, dict):
                for key, value in obj.items():
                    if check_for_bytes(value, f"{path}.{key}" if path else key):
                        return True
            elif isinstance(obj, list):
                for i, item in enumerate(obj):
                    if check_for_bytes(item, f"{path}[{i}]"):
                        return True
            return False
        
        has_bytes = check_for_bytes(response_data, "response_data")
        if has_bytes:
            print(f"WARNING: Found bytes objects in response data!")
        else:
            print(f"No bytes objects found in response data")
        
        # Test JSON serialization
        try:
            import json
            test_json = json.dumps(response_data)
            print(f"JSON serialization test passed, length: {len(test_json)}")
        except Exception as json_error:
            print(f"JSON serialization failed: {str(json_error)}")
            # Try to identify the problematic field
            print(f"Attempting to identify problematic field...")
            try:
                # Test each database individually
                for i, db_data in enumerate(backup_status_list):
                    try:
                        json.dumps(db_data)
                        print(f"Database {i+1} ({db_data.get('Database Name', 'Unknown')}) serializes OK")
                    except Exception as db_error:
                        print(f"Database {i+1} ({db_data.get('Database Name', 'Unknown')}) fails: {str(db_error)}")
                        # Check each field in this database
                        for key, value in db_data.items():
                            try:
                                json.dumps({key: value})
                            except Exception as field_error:
                                print(f"  Field '{key}' with value type {type(value)} fails: {str(field_error)}")
                                if isinstance(value, bytes):
                                    print(f"    Value is bytes: {value[:50]}...")
            except Exception as debug_error:
                print(f"Debug attempt failed: {str(debug_error)}")
            
            return JsonResponse({
                'success': False,
                'error': f'JSON serialization failed: {str(json_error)}',
                'message': 'Failed to serialize response data'
            }, status=500)
        
        return JsonResponse(response_data)
        
    except Exception as e:
        print(f"=== CRITICAL ERROR in detailed backup status API: {str(e)} ===")
        import traceback
        traceback.print_exc()
        return JsonResponse({
            'success': False,
            'error': str(e),
            'message': 'Failed to retrieve detailed backup status data'
        }, status=500)
    
    finally:
        # Always clean up connections
        if cursor is not None:
            try:
                cursor.close()
                print(f"Cursor closed successfully")
            except Exception:
                print(f"Error closing cursor")
                pass
        if conn is not None:
            try:
                conn.close()
                print(f"Connection closed successfully")
            except Exception:
                print(f"Error closing connection")
                pass

@login_required
def buffer_cache_metrics_api(request, server_id):
    """API endpoint for buffer cache metrics historical data"""
    print(f"Buffer cache metrics API called for server_id: {server_id}")
    
    server = get_object_or_404(DatabaseServer, id=server_id)
    print(f"Found server: {server.name}")
    
    # Check permissions
    if not request.user.has_admin_access() and not request.user.has_database_admin_access():
        print(f"Permission denied for user: {request.user.username}")
        return JsonResponse({'error': 'Permission denied'}, status=403)
    
    # For database admins, check if they're assigned to this server
    if request.user.has_database_admin_access() and not request.user.has_admin_access():
        if request.user not in server.assigned_admins.all():
            print(f"Database admin not assigned to server: {request.user.username}")
            return JsonResponse({'error': 'Permission denied'}, status=403)
    
    # Get time range
    hours = int(request.GET.get('hours', 24))
    time_threshold = timezone.now() - timedelta(hours=hours)
    
    try:
        # Get historical data from stored metrics
        metrics = SQLServerMetrics.objects.filter(
            server=server,
            timestamp__gte=time_threshold
        ).order_by('timestamp').values('timestamp', 'buffer_cache_hit_ratio', 'buffer_cache_size_mb')
        
        if not metrics.exists():
            print("No historical data found, returning empty response")
            return JsonResponse({
                'success': True,
                'has_data': False,
                'message': 'No historical data available',
                'timestamps': [],
                'buffer_cache_hit_ratio': [],
                'buffer_cache_size_mb': []
            })
        
        # Process historical data
        timestamps = []
        buffer_cache_hit_ratio = []
        buffer_cache_size_mb = []
        
        for metric in metrics:
            # Convert to IST timezone for display
            ist_tz = pytz.timezone('Asia/Kolkata')
            ist_timestamp = metric['timestamp'].astimezone(ist_tz).strftime('%Y-%m-%dT%H:%M:%S+05:30')
            timestamps.append(ist_timestamp)
            buffer_cache_hit_ratio.append(float(metric['buffer_cache_hit_ratio'] or 0))
            buffer_cache_size_mb.append(float(metric['buffer_cache_size_mb'] or 0))
        
        print(f"Returning {len(metrics)} historical data points for Buffer Cache Metrics")
        return JsonResponse({
            'success': True,
            'has_data': True,
            'message': f'Historical data from {len(metrics)} data points',
            'timestamps': timestamps,
            'buffer_cache_hit_ratio': buffer_cache_hit_ratio,
            'buffer_cache_size_mb': buffer_cache_size_mb
        })
        
    except Exception as e:
        print(f"Error in buffer cache metrics API: {str(e)}")
        return JsonResponse({
            'success': False,
            'error': str(e),
            'message': 'Failed to retrieve buffer cache metrics'
        }, status=500)

@login_required
def log_activity_metrics_api(request, server_id):
    """API endpoint for log activity metrics historical data"""
    print(f"Log activity metrics API called for server_id: {server_id}")
    
    server = get_object_or_404(DatabaseServer, id=server_id)
    print(f"Found server: {server.name}")
    
    # Check permissions
    if not request.user.has_admin_access() and not request.user.has_database_admin_access():
        print(f"Permission denied for user: {request.user.username}")
        return JsonResponse({'error': 'Permission denied'}, status=403)
    
    # For database admins, check if they're assigned to this server
    if request.user.has_database_admin_access() and not request.user.has_admin_access():
        if request.user not in server.assigned_admins.all():
            print(f"Database admin not assigned to server: {request.user.username}")
            return JsonResponse({'error': 'Permission denied'}, status=403)
    
    # Get time range
    hours = int(request.GET.get('hours', 24))
    time_threshold = timezone.now() - timedelta(hours=hours)
    
    try:
        # Get historical data from stored metrics
        metrics = SQLServerMetrics.objects.filter(
            server=server,
            timestamp__gte=time_threshold
        ).order_by('timestamp').values('timestamp', 'log_bytes_flushed_per_sec', 'log_flushes_per_sec')
        
        if not metrics.exists():
            print("No historical data found, returning empty response")
            return JsonResponse({
                'success': True,
                'has_data': False,
                'message': 'No historical data available',
                'timestamps': [],
                'log_bytes_flushed_per_sec': [],
                'log_flushes_per_sec': []
            })
        
        # Process historical data
        timestamps = []
        log_bytes_flushed_per_sec = []
        log_flushes_per_sec = []
        
        for metric in metrics:
            # Convert to IST timezone for display
            ist_tz = pytz.timezone('Asia/Kolkata')
            ist_timestamp = metric['timestamp'].astimezone(ist_tz).strftime('%Y-%m-%dT%H:%M:%S+05:30')
            timestamps.append(ist_timestamp)
            log_bytes_flushed_per_sec.append(float(metric['log_bytes_flushed_per_sec'] or 0))
            log_flushes_per_sec.append(float(metric['log_flushes_per_sec'] or 0))
        
        print(f"Returning {len(metrics)} historical data points for Log Activity Metrics")
        return JsonResponse({
            'success': True,
            'has_data': True,
            'message': f'Historical data from {len(metrics)} data points',
            'timestamps': timestamps,
            'log_bytes_flushed_per_sec': log_bytes_flushed_per_sec,
            'log_flushes_per_sec': log_flushes_per_sec
        })
        
    except Exception as e:
        print(f"Error in log activity metrics API: {str(e)}")
        return JsonResponse({
            'success': False,
            'error': str(e),
            'message': 'Failed to retrieve log activity metrics'
        }, status=500)

@login_required
def page_reads_metrics_api(request, server_id):
    """API endpoint for page reads per second historical data"""
    print(f"Page reads metrics API called for server_id: {server_id}")
    
    server = get_object_or_404(DatabaseServer, id=server_id)
    print(f"Found server: {server.name}")
    
    # Check permissions
    if not request.user.has_admin_access() and not request.user.has_database_admin_access():
        print(f"Permission denied for user: {request.user.username}")
        return JsonResponse({'error': 'Permission denied'}, status=403)
    
    # For database admins, check if they're assigned to this server
    if request.user.has_database_admin_access() and not request.user.has_admin_access():
        if request.user not in server.assigned_admins.all():
            print(f"Database admin not assigned to server: {request.user.username}")
            return JsonResponse({'error': 'Permission denied'}, status=403)
    
    # Get time range
    hours = int(request.GET.get('hours', 24))
    time_threshold = timezone.now() - timedelta(hours=hours)
    
    try:
        # Get historical data from stored metrics
        metrics = SQLServerMetricHistory.objects.filter(
            server=server,
            timestamp__gte=time_threshold
        ).order_by('timestamp').values('timestamp', 'metrics')
        
        if not metrics.exists():
            print("No historical data found, returning empty response")
            return JsonResponse({
                'success': True,
                'has_data': False,
                'message': 'No historical data available',
                'timestamps': [],
                'page_reads_per_sec': []
            })
        
        # Process historical data
        timestamps = []
        page_reads_per_sec = []
        
        for metric in metrics:
            timestamps.append(metric['timestamp'].isoformat())
            page_reads_per_sec.append(int(metric['metrics'].get('page_reads_per_sec', 0)))
        
        print(f"Returning {len(metrics)} historical data points for Page Reads")
        return JsonResponse({
            'success': True,
            'has_data': True,
            'message': f'Historical data from {len(metrics)} data points',
            'timestamps': timestamps,
            'page_reads_per_sec': page_reads_per_sec
        })
        
    except Exception as e:
        print(f"Error in page reads metrics API: {str(e)}")
        return JsonResponse({
            'success': False,
            'error': str(e),
            'message': 'Failed to retrieve page reads metrics'
        }, status=500)

@login_required
def os_memory_utilization_api(request, server_id):
    """API endpoint for OS Memory Utilization historical data"""
    print(f"OS Memory Utilization API called for server_id: {server_id}")
    
    server = get_object_or_404(DatabaseServer, id=server_id)
    print(f"Found server: {server.name}")
    
    # Check permissions
    if not request.user.has_admin_access() and not request.user.has_database_admin_access():
        print(f"Permission denied for user: {request.user.username}")
        return JsonResponse({'error': 'Permission denied'}, status=403)
    
    # For database admins, check if they're assigned to this server
    if request.user.has_database_admin_access() and not request.user.has_admin_access():
        if request.user not in server.assigned_admins.all():
            print(f"Database admin not assigned to server: {request.user.username}")
            return JsonResponse({'error': 'Permission denied'}, status=403)
    
    # Get time range
    hours = int(request.GET.get('hours', 24))
    time_threshold = timezone.now() - timedelta(hours=hours)
    
    try:
        # Get historical data from stored metrics
        metrics = SQLServerMetrics.objects.filter(
            server=server,
            timestamp__gte=time_threshold
        ).order_by('timestamp').values('timestamp', 'memory_percentage_used', 'total_memory_mb', 'available_physical_memory_mb')
        
        if not metrics.exists():
            print("No historical data found, returning empty response")
            return JsonResponse({
                'success': True,
                'has_data': False,
                'message': 'No historical data available',
                'timestamps': [],
                'memory_utilization_percent': [],
                'total_memory_mb': [],
                'available_memory_mb': []
            })
        
        # Process historical data
        timestamps = []
        memory_utilization_percent = []
        total_memory_mb = []
        available_memory_mb = []
        
        for metric in metrics:
            # Convert to IST timezone for display
            ist_tz = pytz.timezone('Asia/Kolkata')
            ist_timestamp = metric['timestamp'].astimezone(ist_tz).strftime('%Y-%m-%dT%H:%M:%S+05:30')
            timestamps.append(ist_timestamp)
            memory_utilization_percent.append(float(metric['memory_percentage_used'] or 0))
            total_memory_mb.append(float(metric['total_memory_mb'] or 0))
            available_memory_mb.append(float(metric['available_physical_memory_mb'] or 0))
        
        print(f"Returning {len(metrics)} historical data points for OS Memory Utilization")
        return JsonResponse({
            'success': True,
            'has_data': True,
            'message': f'Historical data from {len(metrics)} data points',
            'timestamps': timestamps,
            'memory_utilization_percent': memory_utilization_percent,
            'total_memory_mb': total_memory_mb,
            'available_memory_mb': available_memory_mb
        })
        
    except Exception as e:
        print(f"Error in OS Memory Utilization API: {str(e)}")
        return JsonResponse({
            'success': False,
            'error': str(e),
            'message': 'Failed to retrieve OS Memory Utilization data'
        }, status=500)

@login_required
def page_life_expectancy_api(request, server_id):
    """API endpoint for Page Life Expectancy historical data"""
    print(f"Page Life Expectancy API called for server_id: {server_id}")
    
    server = get_object_or_404(DatabaseServer, id=server_id)
    print(f"Found server: {server.name}")
    
    # Check permissions
    if not request.user.has_admin_access() and not request.user.has_database_admin_access():
        print(f"Permission denied for user: {request.user.username}")
        return JsonResponse({'error': 'Permission denied'}, status=403)
    
    # For database admins, check if they're assigned to this server
    if request.user.has_database_admin_access() and not request.user.has_admin_access():
        if request.user not in server.assigned_admins.all():
            print(f"Database admin not assigned to server: {request.user.username}")
            return JsonResponse({'error': 'Permission denied'}, status=403)
    
    # Get time range
    hours = int(request.GET.get('hours', 24))
    time_threshold = timezone.now() - timedelta(hours=hours)
    
    try:
        # Get historical data from stored metrics
        metrics = SQLServerMetrics.objects.filter(
            server=server,
            timestamp__gte=time_threshold
        ).order_by('timestamp').values('timestamp', 'page_life_expectancy')
        
        if not metrics.exists():
            print("No historical data found, returning empty response")
            return JsonResponse({
                'success': True,
                'has_data': False,
                'message': 'No historical data available',
                'timestamps': [],
                'page_life_expectancy_sec': []
            })
        
        # Process historical data
        timestamps = []
        page_life_expectancy_sec = []
        
        for metric in metrics:
            # Convert to IST timezone for display
            ist_tz = pytz.timezone('Asia/Kolkata')
            ist_timestamp = metric['timestamp'].astimezone(ist_tz).strftime('%Y-%m-%dT%H:%M:%S+05:30')
            timestamps.append(ist_timestamp)
            page_life_expectancy_sec.append(int(metric['page_life_expectancy'] or 0))
        
        print(f"Returning {len(metrics)} historical data points for Page Life Expectancy")
        return JsonResponse({
            'success': True,
            'has_data': True,
            'message': f'Historical data from {len(metrics)} data points',
            'timestamps': timestamps,
            'page_life_expectancy_sec': page_life_expectancy_sec
        })
        
    except Exception as e:
        print(f"Error in Page Life Expectancy API: {str(e)}")
        return JsonResponse({
            'success': False,
            'error': str(e),
            'message': 'Failed to retrieve Page Life Expectancy data'
        }, status=500)

@login_required
def plan_cache_size_api(request, server_id):
    """API endpoint for Plan Cache Size historical data"""
    print(f"Plan Cache Size API called for server_id: {server_id}")
    
    server = get_object_or_404(DatabaseServer, id=server_id)
    print(f"Found server: {server.name}")
    
    # Check permissions
    if not request.user.has_admin_access() and not request.user.has_database_admin_access():
        print(f"Permission denied for user: {request.user.username}")
        return JsonResponse({'error': 'Permission denied'}, status=403)
    
    # For database admins, check if they're assigned to this server
    if request.user.has_database_admin_access() and not request.user.has_admin_access():
        if request.user not in server.assigned_admins.all():
            print(f"Database admin not assigned to server: {request.user.username}")
            return JsonResponse({'error': 'Permission denied'}, status=403)
    
    # Get time range
    hours = int(request.GET.get('hours', 24))
    time_threshold = timezone.now() - timedelta(hours=hours)
    
    try:
        # Get historical data from stored metrics
        metrics = SQLServerMetrics.objects.filter(
            server=server,
            timestamp__gte=time_threshold
        ).order_by('timestamp').values('timestamp', 'plan_cache_size_mb')
        
        if not metrics.exists():
            print("No historical data found, returning empty response")
            return JsonResponse({
                'success': True,
                'has_data': False,
                'message': 'No historical data available',
                'timestamps': [],
                'plan_cache_size_mb': []
            })
        
        # Process historical data
        timestamps = []
        plan_cache_size_mb = []
        
        for metric in metrics:
            # Convert to IST timezone for display
            ist_tz = pytz.timezone('Asia/Kolkata')
            ist_timestamp = metric['timestamp'].astimezone(ist_tz).strftime('%Y-%m-%dT%H:%M:%S+05:30')
            timestamps.append(ist_timestamp)
            plan_cache_size_mb.append(float(metric['plan_cache_size_mb'] or 0))
        
        print(f"Returning {len(metrics)} historical data points for Plan Cache Size")
        return JsonResponse({
            'success': True,
            'has_data': True,
            'message': f'Historical data from {len(metrics)} data points',
            'timestamps': timestamps,
            'plan_cache_size_mb': plan_cache_size_mb
        })
        
    except Exception as e:
        print(f"Error in Plan Cache Size API: {str(e)}")
        return JsonResponse({
            'success': False,
            'error': str(e),
            'message': 'Failed to retrieve Plan Cache Size data'
        }, status=500)

@login_required
def sql_compilations_api(request, server_id):
    """API endpoint for SQL Compilations historical data"""
    print(f"SQL Compilations API called for server_id: {server_id}")
    
    server = get_object_or_404(DatabaseServer, id=server_id)
    print(f"Found server: {server.name}")
    
    # Check permissions
    if not request.user.has_admin_access() and not request.user.has_database_admin_access():
        print(f"Permission denied for user: {request.user.username}")
        return JsonResponse({'error': 'Permission denied'}, status=403)
    
    # For database admins, check if they're assigned to this server
    if request.user.has_database_admin_access() and not request.user.has_admin_access():
        if request.user not in server.assigned_admins.all():
            print(f"Database admin not assigned to server: {request.user.username}")
            return JsonResponse({'error': 'Permission denied'}, status=403)
    
    # Get time range
    hours = int(request.GET.get('hours', 24))
    time_threshold = timezone.now() - timedelta(hours=hours)
    
    try:
        # Get historical data from stored metrics
        metrics = SQLServerMetrics.objects.filter(
            server=server,
            timestamp__gte=time_threshold
        ).order_by('timestamp').values('timestamp', 'sql_compilations_per_sec')
        
        if not metrics.exists():
            print("No historical data found, returning empty response")
            return JsonResponse({
                'success': True,
                'has_data': False,
                'message': 'No historical data available',
                'timestamps': [],
                'sql_compilations_per_sec': []
            })
        
        # Process historical data
        timestamps = []
        sql_compilations_per_sec = []
        
        for metric in metrics:
            # Convert to IST timezone for display
            ist_tz = pytz.timezone('Asia/Kolkata')
            ist_timestamp = metric['timestamp'].astimezone(ist_tz).strftime('%Y-%m-%dT%H:%M:%S+05:30')
            timestamps.append(ist_timestamp)
            sql_compilations_per_sec.append(float(metric['sql_compilations_per_sec'] or 0))
        
        print(f"Returning {len(metrics)} historical data points for SQL Compilations")
        return JsonResponse({
            'success': True,
            'has_data': True,
            'message': f'Historical data from {len(metrics)} data points',
            'timestamps': timestamps,
            'sql_compilations_per_sec': sql_compilations_per_sec
        })
        
    except Exception as e:
        print(f"Error in SQL Compilations API: {str(e)}")
        return JsonResponse({
            'success': False,
            'error': str(e),
            'message': 'Failed to retrieve SQL Compilations data'
        }, status=500)

@login_required
def sql_recompilations_api(request, server_id):
    """API endpoint for SQL Re-Compilations historical data"""
    print(f"SQL Re-Compilations API called for server_id: {server_id}")
    
    server = get_object_or_404(DatabaseServer, id=server_id)
    print(f"Found server: {server.name}")
    
    # Check permissions
    if not request.user.has_admin_access() and not request.user.has_database_admin_access():
        print(f"Permission denied for user: {request.user.username}")
        return JsonResponse({'error': 'Permission denied'}, status=403)
    
    # For database admins, check if they're assigned to this server
    if request.user.has_database_admin_access() and not request.user.has_admin_access():
        if request.user not in server.assigned_admins.all():
            print(f"Database admin not assigned to server: {request.user.username}")
            return JsonResponse({'error': 'Permission denied'}, status=403)
    
    # Get time range
    hours = int(request.GET.get('hours', 24))
    time_threshold = timezone.now() - timedelta(hours=hours)
    
    try:
        # Get historical data from stored metrics
        metrics = SQLServerMetrics.objects.filter(
            server=server,
            timestamp__gte=time_threshold
        ).order_by('timestamp').values('timestamp', 'sql_recompilations_per_sec')
        
        if not metrics.exists():
            print("No historical data found, returning empty response")
            return JsonResponse({
                'success': True,
                'has_data': False,
                'message': 'No historical data available',
                'timestamps': [],
                'sql_recompilations_per_sec': []
            })
        
        # Process historical data
        timestamps = []
        sql_recompilations_per_sec = []
        
        for metric in metrics:
            # Convert to IST timezone for display
            ist_tz = pytz.timezone('Asia/Kolkata')
            ist_timestamp = metric['timestamp'].astimezone(ist_tz).strftime('%Y-%m-%dT%H:%M:%S+05:30')
            timestamps.append(ist_timestamp)
            sql_recompilations_per_sec.append(float(metric['sql_recompilations_per_sec'] or 0))
        
        print(f"Returning {len(metrics)} historical data points for SQL Re-Compilations")
        return JsonResponse({
            'success': True,
            'has_data': True,
            'message': f'Historical data from {len(metrics)} data points',
            'timestamps': timestamps,
            'sql_recompilations_per_sec': sql_recompilations_per_sec
        })
        
    except Exception as e:
        print(f"Error in SQL Re-Compilations API: {str(e)}")
        return JsonResponse({
            'success': False,
            'error': str(e),
            'message': 'Failed to retrieve SQL Re-Compilations data'
        }, status=500)

@login_required
def total_instance_wait_time_api(request, server_id):
    """API endpoint for Total Instance Wait Time historical data"""
    print(f"Total Instance Wait Time API called for server_id: {server_id}")
    
    server = get_object_or_404(DatabaseServer, id=server_id)
    print(f"Found server: {server.name}")
    
    # Check permissions
    if not request.user.has_admin_access() and not request.user.has_database_admin_access():
        print(f"Permission denied for user: {request.user.username}")
        return JsonResponse({'error': 'Permission denied'}, status=403)
    
    # For database admins, check if they're assigned to this server
    if request.user.has_database_admin_access() and not request.user.has_admin_access():
        if request.user not in server.assigned_admins.all():
            print(f"Database admin not assigned to server: {request.user.username}")
            return JsonResponse({'error': 'Permission denied'}, status=403)
    
    # Get time range
    hours = int(request.GET.get('hours', 24))
    time_threshold = timezone.now() - timedelta(hours=hours)
    
    try:
        # Get historical data from stored metrics
        metrics = SQLServerMetrics.objects.filter(
            server=server,
            timestamp__gte=time_threshold
        ).order_by('timestamp').values('timestamp', 'total_instance_wait_time_sec')
        
        if not metrics.exists():
            print("No historical data found, returning empty response")
            return JsonResponse({
                'success': True,
                'has_data': False,
                'message': 'No historical data available',
                'timestamps': [],
                'total_wait_time_sec': []
            })
        
        # Process historical data
        timestamps = []
        total_wait_time_sec = []
        
        for metric in metrics:
            # Convert to IST timezone for display
            ist_tz = pytz.timezone('Asia/Kolkata')
            ist_timestamp = metric['timestamp'].astimezone(ist_tz).strftime('%Y-%m-%dT%H:%M:%S+05:30')
            timestamps.append(ist_timestamp)
            total_wait_time_sec.append(float(metric['total_instance_wait_time_sec'] or 0))
        
        print(f"Returning {len(metrics)} historical data points for Total Instance Wait Time")
        return JsonResponse({
            'success': True,
            'has_data': True,
            'message': f'Historical data from {len(metrics)} data points',
            'timestamps': timestamps,
            'total_wait_time_sec': total_wait_time_sec
        })
        
    except Exception as e:
        print(f"Error in Total Instance Wait Time API: {str(e)}")
        return JsonResponse({
            'success': False,
            'error': str(e),
            'message': 'Failed to retrieve Total Instance Wait Time data'
        }, status=500) 

@login_required
def sampled_wait_time_api(request, server_id):
    """API endpoint for 1-second wait time sampling with historical charting"""
    print(f"Sampled wait time API called for server_id: {server_id}")
    
    server = get_object_or_404(DatabaseServer, id=server_id)
    print(f"Found server: {server.name}")
    
    # Check permissions
    if not request.user.has_admin_access() and not request.user.has_database_admin_access():
        print(f"Permission denied for user: {request.user.username}")
        return JsonResponse({'error': 'Permission denied'}, status=403)
    
    # For database admins, check if they're assigned to this server
    if request.user.has_database_admin_access() and not request.user.has_admin_access():
        if request.user not in server.assigned_admins.all():
            print(f"Database admin not assigned to server: {request.user.username}")
            return JsonResponse({'error': 'Permission denied'}, status=403)
    
    try:
        # Use SQLServerConnector to execute the 1-second wait time query
        from ..utils import SQLServerConnector
        connector = SQLServerConnector(server)
        
        # Collect the wait time with 1-second sampling (this will take ~1 second due to WAITFOR DELAY)
        wait_time_sec = connector.collect_sampled_wait_time()
        sampled_at = timezone.now()
        
        # Check if we should store this sample (every 10 minutes)
        from datetime import timedelta
        ten_minutes_ago = sampled_at - timedelta(minutes=10)
        
        # Get the most recent stored sample
        latest_sample = SampledWaitTime.objects.filter(server=server).order_by('-sampled_at').first()
        
        should_store = True
        if latest_sample:
            # Only store if more than 10 minutes have passed since the last sample
            if latest_sample.sampled_at > ten_minutes_ago:
                should_store = False
                print(f"Using cached sample from {latest_sample.sampled_at}")
                wait_time_sec = latest_sample.wait_time_sec
                sampled_at = latest_sample.sampled_at
        
        if should_store:
            # Store the sample in the new model
            SampledWaitTime.objects.create(
                server=server,
                wait_time_sec=wait_time_sec,
                sampled_at=sampled_at
            )
            print(f"Stored new sample: {wait_time_sec} seconds at {sampled_at}")
        
        # Get last 24 hours of samples for charting
        time_threshold = sampled_at - timedelta(hours=24)
        samples = SampledWaitTime.objects.filter(
            server=server,
            sampled_at__gte=time_threshold
        ).order_by('sampled_at')
        timestamps = [s.sampled_at.isoformat() for s in samples]
        wait_times = [s.wait_time_sec for s in samples]
        
        return JsonResponse({
            'success': True,
            'current_wait_time': wait_time_sec,
            'sampled_at': sampled_at.isoformat(),
            'timestamps': timestamps,
            'wait_times': wait_times
        })
        
    except Exception as e:
        print(f"Error in sampled wait time API: {str(e)}")
        return JsonResponse({
            'success': False,
            'error': str(e),
            'message': 'Failed to retrieve sampled wait time data'
        }, status=500)

@login_required
def tab_alert_status_api(request, server_id):
    """API endpoint to get current alert status for tab indicators"""
    server = get_object_or_404(DatabaseServer, id=server_id)
    
    # Check permissions
    if not request.user.has_admin_access() and not request.user.has_database_admin_access():
        return JsonResponse({'error': 'Permission denied'}, status=403)
    
    # For database admins, check if they're assigned to this server
    if request.user.has_database_admin_access() and not request.user.has_admin_access():
        if request.user not in server.assigned_admins.all():
            return JsonResponse({'error': 'Permission denied'}, status=403)
    
    try:
        # Get latest metrics
        latest_metrics = SQLServerMetrics.objects.filter(server=server).order_by('-timestamp').first()
        
        if not latest_metrics:
            return JsonResponse({
                'success': True,
                'alerts': {
                    'cpu': {'status': 'normal', 'severity': None, 'value': 0},
                    'memory': {'status': 'normal', 'severity': None, 'value': 0},
                    'disk': {'status': 'normal', 'severity': None, 'value': 0},
                    'backup': {'status': 'normal', 'severity': None, 'value': 0},
                    'connection': {'status': 'normal', 'severity': None, 'value': 0},
                    'wait': {'status': 'normal', 'severity': None, 'value': 0}
                }
            })
        
        # Define thresholds (matching alert_generator.py)
        thresholds = {
            'cpu_usage_percent': {'warning': 80.0, 'critical': 90.0},
            'memory_percentage_used': {'warning': 65.0, 'critical': 80.0},
            'avg_disk_read_ms': {'warning': 20.0, 'critical': 50.0},
            'avg_disk_write_ms': {'warning': 20.0, 'critical': 50.0},
            'user_connections': {'warning': 80.0, 'critical': 90.0},  # Percentage of max
            'buffer_cache_hit_ratio': {'warning': 95.0, 'critical': 90.0},
            'total_instance_wait_time_sec': {'warning': 1000.0, 'critical': 5000.0},
            'sampled_wait_time_sec': {'warning': 20.0, 'critical': 50.0},  # More reasonable for 1-second samples
            'page_life_expectancy': {'warning': 300.0, 'critical': 60.0},  # Lower is worse
            'sql_compilations_per_sec': {'warning': 100.0, 'critical': 200.0},
            'sql_recompilations_per_sec': {'warning': 10.0, 'critical': 25.0}
        }
        
        def get_alert_status(value, threshold_key, reverse=False):
            """Get alert status based on value and thresholds"""
            if value is None:
                return {'status': 'normal', 'severity': None, 'value': 0}
            
            if threshold_key not in thresholds:
                return {'status': 'normal', 'severity': None, 'value': value}
            
            warning_threshold = thresholds[threshold_key]['warning']
            critical_threshold = thresholds[threshold_key]['critical']
            
            if reverse:
                # For metrics where lower is worse (like buffer cache hit ratio)
                if value <= critical_threshold:
                    return {'status': 'critical', 'severity': 'critical', 'value': value}
                elif value <= warning_threshold:
                    return {'status': 'warning', 'severity': 'warning', 'value': value}
                else:
                    return {'status': 'normal', 'severity': None, 'value': value}
            else:
                # For metrics where higher is worse
                if value >= critical_threshold:
                    return {'status': 'critical', 'severity': 'critical', 'value': value}
                elif value >= warning_threshold:
                    return {'status': 'warning', 'severity': 'warning', 'value': value}
                else:
                    return {'status': 'normal', 'severity': None, 'value': value}
        
        # Check CPU tab
        cpu_status = get_alert_status(latest_metrics.cpu_usage_percent, 'cpu_usage_percent')
        
        # Check Memory tab (use worst of OS memory percentage, page life expectancy, and SQL compilations)
        memory_status = get_alert_status(latest_metrics.memory_percentage_used, 'memory_percentage_used')
        page_life_status = get_alert_status(latest_metrics.page_life_expectancy, 'page_life_expectancy', reverse=True)
        sql_compilations_status = get_alert_status(latest_metrics.sql_compilations_per_sec, 'sql_compilations_per_sec')
        sql_recompilations_status = get_alert_status(latest_metrics.sql_recompilations_per_sec, 'sql_recompilations_per_sec')
        
        # Use the worst status for memory tab
        if (memory_status['status'] == 'critical' or page_life_status['status'] == 'critical' or 
            sql_compilations_status['status'] == 'critical' or sql_recompilations_status['status'] == 'critical'):
            memory_status = {'status': 'critical', 'severity': 'critical', 'value': 'Multiple issues'}
        elif (memory_status['status'] == 'warning' or page_life_status['status'] == 'warning' or 
              sql_compilations_status['status'] == 'warning' or sql_recompilations_status['status'] == 'warning'):
            memory_status = {'status': 'warning', 'severity': 'warning', 'value': 'Multiple issues'}
        
        # Check Disk tab (use worst of read/write latency)
        disk_read_status = get_alert_status(latest_metrics.avg_disk_read_ms, 'avg_disk_read_ms')
        disk_write_status = get_alert_status(latest_metrics.avg_disk_write_ms, 'avg_disk_write_ms')
        
        # Use the worst status for disk
        if disk_read_status['status'] == 'critical' or disk_write_status['status'] == 'critical':
            disk_status = {'status': 'critical', 'severity': 'critical', 'value': max(disk_read_status['value'], disk_write_status['value'])}
        elif disk_read_status['status'] == 'warning' or disk_write_status['status'] == 'warning':
            disk_status = {'status': 'warning', 'severity': 'warning', 'value': max(disk_read_status['value'], disk_write_status['value'])}
        else:
            disk_status = {'status': 'normal', 'severity': None, 'value': max(disk_read_status['value'], disk_write_status['value'])}
        
        # Check Connection tab (connection percentage)
        if latest_metrics.max_connections and latest_metrics.max_connections > 0:
            connection_percentage = (latest_metrics.user_connections / latest_metrics.max_connections) * 100
        else:
            connection_percentage = 0
        connection_status = get_alert_status(connection_percentage, 'user_connections')
        
        # Check Wait tab (use sampled wait time for consistency with display)
        # Get the latest sampled wait time if available, otherwise fall back to total instance wait time
        try:
            from ..models import SampledWaitTime
            latest_sampled = SampledWaitTime.objects.filter(server=server).order_by('-sampled_at').first()
            if latest_sampled and latest_sampled.sampled_at >= timezone.now() - timedelta(hours=1):
                # Use sampled wait time (more relevant for real-time monitoring)
                wait_status = get_alert_status(latest_sampled.wait_time_sec, 'sampled_wait_time_sec')
            else:
                # Fall back to total instance wait time with adjusted thresholds
                wait_status = get_alert_status(latest_metrics.total_instance_wait_time_sec, 'total_instance_wait_time_sec')
        except:
            # Fall back to total instance wait time
            wait_status = get_alert_status(latest_metrics.total_instance_wait_time_sec, 'total_instance_wait_time_sec')
        
        # Check Backup tab (check for recent backup alerts)
        backup_alerts = DatabaseAlert.objects.filter(
            server=server,
            alert_type__in=['backup_failure', 'backup_missing', 'backup_old'],
            status='active',
            created_at__gte=timezone.now() - timedelta(hours=24)
        ).order_by('-created_at').first()
        
        if backup_alerts:
            backup_status = {
                'status': backup_alerts.severity,
                'severity': backup_alerts.severity,
                'value': 1  # Indicates there's an alert
            }
        else:
            backup_status = {'status': 'normal', 'severity': None, 'value': 0}
        
        return JsonResponse({
            'success': True,
            'alerts': {
                'cpu': cpu_status,
                'memory': memory_status,
                'disk': disk_status,
                'backup': backup_status,
                'connection': connection_status,
                'wait': wait_status
            }
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e),
            'message': 'Failed to retrieve alert status'
        }, status=500)


@login_required
def backup_thresholds_api(request):
    """API endpoint to get current backup threshold configuration"""
    # Check permissions - only allow database admins and above
    if not request.user.has_admin_access() and not request.user.has_database_admin_access():
        return JsonResponse({'error': 'Permission denied'}, status=403)
    
    try:
        # Get current threshold configuration
        config = BackupThresholdConfig.get_thresholds()
        
        return JsonResponse({
            'success': True,
            'thresholds': {
                'full_backup_warning_threshold': config.full_backup_warning_threshold,
                'full_backup_critical_threshold': config.full_backup_critical_threshold,
                'log_backup_warning_threshold': config.log_backup_warning_threshold,
                'log_backup_critical_threshold': config.log_backup_critical_threshold,
                'diff_backup_warning_threshold': config.diff_backup_warning_threshold,
                'diff_backup_critical_threshold': config.diff_backup_critical_threshold,
                'simple_backup_warning_threshold': config.simple_backup_warning_threshold,
                'simple_backup_critical_threshold': config.simple_backup_critical_threshold,
                'new_database_threshold': config.new_database_threshold
            }
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e),
            'message': 'Failed to retrieve backup thresholds'
        }, status=500)


@login_required
def update_backup_thresholds_api(request):
    """API endpoint to update backup threshold configuration"""
    if request.method != 'POST':
        return JsonResponse({'error': 'Only POST method allowed'}, status=405)
    
    # Check permissions - only allow database admins and above
    if not request.user.has_admin_access() and not request.user.has_database_admin_access():
        return JsonResponse({'error': 'Permission denied'}, status=403)
    
    try:
        # Parse JSON data
        data = json.loads(request.body)
        
        # Get current configuration
        config = BackupThresholdConfig.get_thresholds()
        
        # Update fields if provided
        if 'full_backup_warning_threshold' in data:
            config.full_backup_warning_threshold = int(data['full_backup_warning_threshold'])
        if 'full_backup_critical_threshold' in data:
            config.full_backup_critical_threshold = int(data['full_backup_critical_threshold'])
        if 'log_backup_warning_threshold' in data:
            config.log_backup_warning_threshold = int(data['log_backup_warning_threshold'])
        if 'log_backup_critical_threshold' in data:
            config.log_backup_critical_threshold = int(data['log_backup_critical_threshold'])
        if 'diff_backup_warning_threshold' in data:
            config.diff_backup_warning_threshold = int(data['diff_backup_warning_threshold'])
        if 'diff_backup_critical_threshold' in data:
            config.diff_backup_critical_threshold = int(data['diff_backup_critical_threshold'])
        if 'simple_backup_warning_threshold' in data:
            config.simple_backup_warning_threshold = int(data['simple_backup_warning_threshold'])
        if 'simple_backup_critical_threshold' in data:
            config.simple_backup_critical_threshold = int(data['simple_backup_critical_threshold'])
        if 'new_database_threshold' in data:
            config.new_database_threshold = int(data['new_database_threshold'])
        
        # Validate thresholds (warning should be less than critical)
        if config.full_backup_warning_threshold >= config.full_backup_critical_threshold:
            return JsonResponse({
                'success': False,
                'error': 'Full backup warning threshold must be less than critical threshold'
            }, status=400)
        
        if config.log_backup_warning_threshold >= config.log_backup_critical_threshold:
            return JsonResponse({
                'success': False,
                'error': 'Log backup warning threshold must be less than critical threshold'
            }, status=400)
        
        if config.diff_backup_warning_threshold >= config.diff_backup_critical_threshold:
            return JsonResponse({
                'success': False,
                'error': 'Differential backup warning threshold must be less than critical threshold'
            }, status=400)
        
        if config.simple_backup_warning_threshold >= config.simple_backup_critical_threshold:
            return JsonResponse({
                'success': False,
                'error': 'SIMPLE backup warning threshold must be less than critical threshold'
            }, status=400)
        
        # Save the configuration
        config.save()
        
        return JsonResponse({
            'success': True,
            'message': 'Backup thresholds updated successfully',
            'thresholds': {
                'full_backup_warning_threshold': config.full_backup_warning_threshold,
                'full_backup_critical_threshold': config.full_backup_critical_threshold,
                'log_backup_warning_threshold': config.log_backup_warning_threshold,
                'log_backup_critical_threshold': config.log_backup_critical_threshold,
                'diff_backup_warning_threshold': config.diff_backup_warning_threshold,
                'diff_backup_critical_threshold': config.diff_backup_critical_threshold,
                'simple_backup_warning_threshold': config.simple_backup_warning_threshold,
                'simple_backup_critical_threshold': config.simple_backup_critical_threshold,
                'new_database_threshold': config.new_database_threshold
            }
        })
        
    except json.JSONDecodeError:
        return JsonResponse({
            'success': False,
            'error': 'Invalid JSON data'
        }, status=400)
    except ValueError as e:
        return JsonResponse({
            'success': False,
            'error': f'Invalid value: {str(e)}'
        }, status=400)
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e),
            'message': 'Failed to update backup thresholds'
        }, status=500) 

@login_required
def get_connection_thresholds(request, server_id):
    """API endpoint to get connection monitoring thresholds"""
    server = get_object_or_404(DatabaseServer, id=server_id)
    
    # Check permissions
    if not request.user.has_admin_access() and not request.user.has_database_admin_access():
        return JsonResponse({'error': 'Permission denied'}, status=403)
    
    # For database admins, check if they're assigned to this server
    if request.user.has_database_admin_access() and not request.user.has_admin_access():
        if request.user not in server.assigned_admins.all():
            return JsonResponse({'error': 'Permission denied'}, status=403)

    # Get thresholds from database or use defaults
    default_thresholds = {
        'devices': {'warning': 50, 'critical': 80},
        'users': {'warning': 100, 'critical': 150},
        'sessions': {'warning': 200, 'critical': 300}
    }
    
    thresholds = {}
    for threshold_type, defaults in default_thresholds.items():
        config = ConnectionThresholdConfig.objects.filter(
            server=server,
            threshold_type=threshold_type
        ).first()
        
        if config:
            thresholds[threshold_type] = {
                'warning': config.warning_threshold,
                'critical': config.critical_threshold
            }
        else:
            thresholds[threshold_type] = defaults
    
    return JsonResponse({'thresholds': thresholds})

@login_required
def save_connection_thresholds(request, server_id):
    """API endpoint to save connection monitoring thresholds"""
    if request.method != 'POST':
        return JsonResponse({'error': 'Method not allowed'}, status=405)
    
    server = get_object_or_404(DatabaseServer, id=server_id)
    
    # Check permissions
    if not request.user.has_admin_access() and not request.user.has_database_admin_access():
        return JsonResponse({'error': 'Permission denied'}, status=403)
    
    # For database admins, check if they're assigned to this server
    if request.user.has_database_admin_access() and not request.user.has_admin_access():
        if request.user not in server.assigned_admins.all():
            return JsonResponse({'error': 'Permission denied'}, status=403)

    try:
        data = json.loads(request.body)
        threshold_type = data.get('type')
        warning = int(data.get('warning'))
        critical = int(data.get('critical'))
        
        if not threshold_type or warning is None or critical is None:
            return JsonResponse({'error': 'Missing required fields'}, status=400)
        
        if warning >= critical:
            return JsonResponse({
                'error': 'Invalid thresholds',
                'message': 'Warning threshold must be less than critical threshold'
            }, status=400)
        
        # Update or create threshold configuration
        config, created = ConnectionThresholdConfig.objects.update_or_create(
            server=server,
            threshold_type=threshold_type,
            defaults={
                'warning_threshold': warning,
                'critical_threshold': critical
            }
        )
        
        return JsonResponse({
            'success': True,
            'thresholds': {
                'warning': config.warning_threshold,
                'critical': config.critical_threshold
            }
        })
        
    except (json.JSONDecodeError, ValueError, KeyError) as e:
        return JsonResponse({
            'error': 'Invalid request data',
            'message': str(e)
        }, status=400)
    except ValidationError as e:
        return JsonResponse({
            'error': 'Validation error',
            'message': str(e)
        }, status=400) 

@login_required
def memory_consumption_details_api(request, server_id):
    """API endpoint for getting memory consumption details at a specific timestamp"""
    print(f"Memory Consumption Details API called for server_id: {server_id}")
    
    server = get_object_or_404(DatabaseServer, id=server_id)
    print(f"Found server: {server.name}")
    
    # Check permissions
    if not request.user.has_admin_access() and not request.user.has_database_admin_access():
        print(f"Permission denied for user: {request.user.username}")
        return JsonResponse({'error': 'Permission denied'}, status=403)
    
    # For database admins, check if they're assigned to this server
    if request.user.has_database_admin_access() and not request.user.has_admin_access():
        if request.user not in server.assigned_admins.all():
            print(f"Database admin not assigned to server: {request.user.username}")
            return JsonResponse({'error': 'Permission denied'}, status=403)
    
    # Get timestamp from request
    timestamp_str = request.GET.get('timestamp')
    if not timestamp_str:
        return JsonResponse({'error': 'Timestamp parameter is required'}, status=400)
    
    try:
        # Parse timestamp (expecting ISO format)
        from datetime import datetime
        import pytz
        
        # Handle different timestamp formats
        if timestamp_str.endswith('+05:30'):
            # IST timestamp format
            timestamp = datetime.fromisoformat(timestamp_str.replace('+05:30', '+05:30'))
        else:
            # Try parsing as ISO format
            timestamp = datetime.fromisoformat(timestamp_str)
        
        # Convert to UTC for database query
        ist_tz = pytz.timezone('Asia/Kolkata')
        utc_tz = pytz.UTC
        
        if timestamp.tzinfo is None:
            # Assume IST if no timezone info
            timestamp = ist_tz.localize(timestamp)
        
        utc_timestamp = timestamp.astimezone(utc_tz)
        
        print(f"Looking for memory data at timestamp: {utc_timestamp}")
        
        # Find the closest metric record to the requested timestamp
        from django.db.models import Q
        from ..models import SQLServerMetrics
        
        # Look for metrics within 5 minutes of the requested timestamp
        time_threshold = timedelta(minutes=5)
        metrics = SQLServerMetrics.objects.filter(
            server=server,
            timestamp__gte=utc_timestamp - time_threshold,
            timestamp__lte=utc_timestamp + time_threshold
        ).order_by('timestamp')
        
        if not metrics.exists():
            return JsonResponse({
                'success': False,
                'error': 'No memory data found for the specified timestamp'
            })
        
        # Get the closest metric
        closest_metric = None
        min_time_diff = float('inf')
        
        for metric in metrics:
            time_diff = abs((metric.timestamp - utc_timestamp).total_seconds())
            if time_diff < min_time_diff:
                min_time_diff = time_diff
                closest_metric = metric
        
        if not closest_metric:
            return JsonResponse({
                'success': False,
                'error': 'No memory data found for the specified timestamp'
            })
        
        print(f"Found closest metric at: {closest_metric.timestamp}")
        
        # Get memory consumption details from the database
        try:
            from ..utils import SQLServerConnector
            connector = SQLServerConnector(server)
            conn = connector._get_connection()
            cursor = conn.cursor()
            
            # Query to get memory consumption by SQL Server processes
            memory_query = """
            SELECT 
                s.session_id,
                s.login_name,
                s.host_name,
                s.program_name,
                s.database_id,
                DB_NAME(s.database_id) AS database_name,
                s.status,
                s.cpu_time,
                s.memory_usage,
                s.total_elapsed_time,
                s.reads,
                s.writes,
                s.logical_reads,
                s.row_count,
                ISNULL(r.wait_type, 'None') AS wait_type,
                ISNULL(r.wait_time, 0) AS wait_time,
                ISNULL(r.command, 'Unknown') AS command,
                ISNULL(SUBSTRING(st.text, 1, 200), 'N/A') AS sql_text
            FROM sys.dm_exec_sessions s
            LEFT JOIN sys.dm_exec_requests r ON s.session_id = r.session_id
            LEFT JOIN sys.dm_exec_sql_text(r.sql_handle) st
            WHERE s.session_id > 50  -- Exclude system sessions
                AND s.session_id != @@SPID  -- Exclude current session
                AND s.memory_usage > 0  -- Only show sessions with memory usage
            ORDER BY s.memory_usage DESC
            """
            
            try:
                cursor.execute(memory_query)
                memory_results = cursor.fetchall()
            except Exception as query_error:
                print(f"Primary query failed: {query_error}")
                # Fallback to simpler query with only basic columns
                fallback_query = """
                SELECT 
                    s.session_id,
                    s.login_name,
                    s.host_name,
                    s.program_name,
                    s.database_id,
                    DB_NAME(s.database_id) AS database_name,
                    s.status,
                    s.cpu_time,
                    s.memory_usage,
                    s.total_elapsed_time,
                    s.reads,
                    s.writes,
                    s.logical_reads,
                    s.row_count,
                    'None' AS wait_type,
                    0 AS wait_time,
                    'Unknown' AS command,
                    'N/A' AS sql_text
                FROM sys.dm_exec_sessions s
                WHERE s.session_id > 50
                    AND s.session_id != @@SPID
                    AND s.memory_usage > 0
                ORDER BY s.memory_usage DESC
                """
                cursor.execute(fallback_query)
                memory_results = cursor.fetchall()
            
            # Process memory consumption data
            memory_consumption = []
            total_memory_usage = 0
            
            for row in memory_results:
                session_id = row[0]
                login_name = row[1]
                host_name = row[2]
                program_name = row[3]
                database_id = row[4]
                database_name = row[5]
                status = row[6]
                cpu_time = row[7]
                memory_usage = row[8]
                total_elapsed_time = row[9]
                reads = row[10]
                writes = row[11]
                logical_reads = row[12]
                row_count = row[13]
                wait_type = row[14]
                wait_time = row[15]
                command = row[16]
                sql_text = row[17]
                
                if memory_usage and memory_usage > 0:
                    total_memory_usage += memory_usage
                    
                    memory_consumption.append({
                        'session_id': session_id,
                        'login_name': login_name or 'Unknown',
                        'host_name': host_name or 'Unknown',
                        'program_name': program_name or 'Unknown',
                        'database_name': database_name or 'Unknown',
                        'status': status,
                        'cpu_time': cpu_time or 0,
                        'memory_usage': memory_usage,
                        'total_elapsed_time': total_elapsed_time or 0,
                        'reads': reads or 0,
                        'writes': writes or 0,
                        'logical_reads': logical_reads or 0,
                        'row_count': row_count or 0,
                        'wait_type': wait_type or 'None',
                        'wait_time': wait_time or 0,
                        'command': command or 'Unknown',
                        'sql_text': sql_text[:200] + '...' if len(sql_text) > 200 else sql_text
                    })
            
            cursor.close()
            conn.close()
            
            # Get system memory metrics
            system_memory = {
                'total_memory_mb': closest_metric.total_memory_mb or 0,
                'available_memory_mb': closest_metric.available_physical_memory_mb or 0,
                'used_memory_mb': (closest_metric.total_memory_mb or 0) - (closest_metric.available_physical_memory_mb or 0),
                'memory_percentage_used': closest_metric.memory_percentage_used or 0,
                'buffer_cache_size_mb': closest_metric.buffer_cache_size_mb or 0,
                'plan_cache_size_mb': closest_metric.plan_cache_size_mb or 0,
                'sql_server_memory_mb': closest_metric.memory_usage_mb or 0
            }
            
            # Calculate memory percentages
            if system_memory['total_memory_mb'] > 0:
                system_memory['used_percentage'] = (system_memory['used_memory_mb'] / system_memory['total_memory_mb']) * 100
                system_memory['available_percentage'] = (system_memory['available_memory_mb'] / system_memory['total_memory_mb']) * 100
            else:
                system_memory['used_percentage'] = 0
                system_memory['available_percentage'] = 0
            
            return JsonResponse({
                'success': True,
                'timestamp': closest_metric.timestamp.isoformat(),
                'system_memory': system_memory,
                'sql_processes': memory_consumption[:20],  # Top 20 memory consumers
                'total_sql_memory_usage': total_memory_usage,
                'process_count': len(memory_consumption)
            })
            
        except Exception as e:
            print(f"Error querying memory details: {e}")
            error_message = str(e)
            
            # Provide more specific error messages
            if "Invalid column name" in error_message:
                error_message = "Database schema issue - some columns may not be available in this SQL Server version"
            elif "permission" in error_message.lower():
                error_message = "Permission denied - insufficient privileges to access session information"
            elif "timeout" in error_message.lower():
                error_message = "Query timeout - server may be under heavy load"
            
            return JsonResponse({
                'success': False,
                'error': f'Error retrieving memory details: {error_message}'
            })
            
    except Exception as e:
        print(f"Error in memory consumption details API: {e}")
        return JsonResponse({
            'success': False,
            'error': f'Error processing request: {str(e)}'
        })


@login_required
def execute_query_api(request, server_id):
    """API endpoint to execute custom SQL queries"""
    try:
        server = get_object_or_404(DatabaseServer, id=server_id)
        
        # Check permissions
        if not request.user.has_admin_access() and not request.user.has_database_admin_access():
            return JsonResponse({'error': 'Permission denied'}, status=403)
        
        # For database admins, check if they're assigned to this server
        if request.user.has_database_admin_access() and not request.user.has_admin_access():
            if request.user not in server.assigned_admins.all():
                return JsonResponse({'error': 'Permission denied'}, status=403)
        
        # Get the query from request body
        data = json.loads(request.body)
        query = data.get('query', '').strip()
        
        if not query:
            return JsonResponse({
                'success': False,
                'error': 'No query provided'
            })
        
        # Validate query (basic security check)
        if not query.upper().startswith('SELECT'):
            return JsonResponse({
                'success': False,
                'error': 'Only SELECT queries are allowed'
            })
        
        # Connect to the database and execute query
        connector = SQLServerConnector(server)
        conn = connector._get_connection()
        
        if not conn:
            return JsonResponse({
                'success': False,
                'error': 'Could not connect to database'
            })
        
        cursor = conn.cursor()
        cursor.execute(query)
        
        # Get column names
        columns = [column[0] for column in cursor.description]
        
        # Get results
        results = []
        for row in cursor.fetchall():
            result_row = []
            for value in row:
                # Convert datetime objects to string
                if hasattr(value, 'isoformat'):
                    result_row.append(value.isoformat())
                elif isinstance(value, bytes):
                    # Convert bytes to hex string for display
                    result_row.append(value.hex())
                else:
                    result_row.append(value)
            results.append(result_row)
        
        cursor.close()
        conn.close()
        
        return JsonResponse({
            'success': True,
            'results': results,
            'columns': columns,
            'row_count': len(results)
        })
        
    except Exception as e:
        print(f"Error executing query: {e}")
        return JsonResponse({
            'success': False,
            'error': f'Error executing query: {str(e)}'
        })

@login_required
def top_processes_api(request, server_id):
    """API endpoint to get top 3 processes consuming most CPU resources"""
    print(f"Top processes API called for server_id: {server_id}")
    
    server = get_object_or_404(DatabaseServer, id=server_id)
    print(f"Found server: {server.name}")
    
    # Check permissions
    if not request.user.has_admin_access() and not request.user.has_database_admin_access():
        print(f"Permission denied for user: {request.user.username}")
        return JsonResponse({'error': 'Permission denied'}, status=403)
    
    # For database admins, check if they're assigned to this server
    if request.user.has_database_admin_access() and not request.user.has_admin_access():
        if request.user not in server.assigned_admins.all():
            print(f"Database admin not assigned to server: {request.user.username}")
            return JsonResponse({'error': 'Permission denied'}, status=403)
    
    try:
        connector = SQLServerConnector(server)
        conn = connector._get_connection()
        cursor = conn.cursor()
        
        # First query: Get session status summary
        print("Executing session status summary query...")
        session_summary_query = """
        SELECT 
            COUNT(*) AS total_sessions,
            SUM(CASE WHEN status = 'running' THEN 1 ELSE 0 END) AS running_sessions,
            SUM(CASE WHEN status = 'sleeping' THEN 1 ELSE 0 END) AS sleeping_sessions,
            SUM(CASE WHEN status = 'dormant' THEN 1 ELSE 0 END) AS dormant_sessions,
            SUM(CASE WHEN status = 'suspended' THEN 1 ELSE 0 END) AS suspended_sessions
        FROM sys.dm_exec_sessions
        WHERE is_user_process = 1
        """
        
        cursor.execute(session_summary_query)
        summary_result = cursor.fetchone()
        
        session_summary = {
            'total_sessions': summary_result[0] or 0,
            'running_sessions': summary_result[1] or 0,
            'sleeping_sessions': summary_result[2] or 0,
            'dormant_sessions': summary_result[3] or 0,
            'suspended_sessions': summary_result[4] or 0
        }
        
        # Second query: Get detailed process information with current queries
        print("Executing detailed processes query...")
        detailed_query = """
        SELECT TOP 10
            s.session_id,
            s.login_name,
            ISNULL(s.program_name, 'Unknown') as program_name,
            ISNULL(s.host_name, 'Unknown') as host_name,
            ISNULL(r.status, s.status) as status,
            ISNULL(r.command, 'AWAITING COMMAND') as command,
            ISNULL(t.text, 'No active query') AS query_text,
            ISNULL(r.cpu_time, s.cpu_time) as cpu_time,
            ISNULL(r.logical_reads, s.logical_reads) as logical_reads,
            ISNULL(r.reads, s.reads) as reads,
            ISNULL(r.writes, s.writes) as writes,
            ISNULL(r.total_elapsed_time, 0) as elapsed_time,
            s.last_request_start_time,
            s.last_request_end_time,
            ISNULL(r.wait_type, 'No wait') as wait_type,
            ISNULL(r.wait_time, 0) as wait_time_ms,
            s.memory_usage * 8 as memory_usage_kb
        FROM sys.dm_exec_sessions s
        LEFT JOIN sys.dm_exec_requests r ON s.session_id = r.session_id
        OUTER APPLY sys.dm_exec_sql_text(r.sql_handle) t
        WHERE s.is_user_process = 1
        ORDER BY 
            CASE WHEN r.status = 'running' THEN 1 
                 WHEN r.status = 'runnable' THEN 2
                 WHEN r.status = 'suspended' THEN 3
                 ELSE 4 END,
            ISNULL(r.cpu_time, s.cpu_time) DESC,
            s.session_id
        """
        
        cursor.execute(detailed_query)
        results = cursor.fetchall()
        
        processes = []
        for row in results:
            # Clean and truncate query text
            query_text = row[6] or 'No active query'
            if query_text and len(query_text) > 300:
                query_text = query_text[:300] + '...'
            
            # Format timestamps
            last_start = row[12].strftime('%Y-%m-%d %H:%M:%S') if row[12] else 'Never'
            last_end = row[13].strftime('%Y-%m-%d %H:%M:%S') if row[13] else 'Never'
            
            process = {
                'session_id': row[0],
                'login_name': row[1] or 'Unknown',
                'program_name': row[2],
                'host_name': row[3],
                'status': row[4],
                'command': row[5],
                'query_text': query_text,
                'cpu_time_ms': row[7] or 0,
                'logical_reads': row[8] or 0,
                'reads': row[9] or 0,
                'writes': row[10] or 0,
                'elapsed_time_ms': row[11] or 0,
                'last_request_start': last_start,
                'last_request_end': last_end,
                'wait_type': row[14],
                'wait_time_ms': row[15] or 0,
                'memory_usage_kb': row[16] or 0,
                'is_active': row[4] in ('running', 'runnable', 'suspended') if row[4] else False
            }
            processes.append(process)
        
        cursor.close()
        conn.close()
        
        print(f"Found {len(processes)} processes")
        print(f"Session summary: {session_summary}")
        
        return JsonResponse({
            'success': True,
            'session_summary': session_summary,
            'processes': processes,
            'count': len(processes),
            'timestamp': timezone.now().isoformat(),
            'server_name': server.name
        })
        
    except Exception as e:
        print(f"Error fetching top processes: {e}")
        return JsonResponse({
            'success': False,
            'error': f'Error fetching top processes: {str(e)}'
        })

@login_required
def cpu_spike_analysis_api(request, server_id):
    """API endpoint for CPU spike analysis at specific time points"""
    print(f"CPU spike analysis API called for server_id: {server_id}")
    
    server = get_object_or_404(DatabaseServer, id=server_id)
    print(f"Found server: {server.name}")
    
    # Check permissions
    if not request.user.has_admin_access() and not request.user.has_database_admin_access():
        print(f"Permission denied for user: {request.user.username}")
        return JsonResponse({'error': 'Permission denied'}, status=403)
    
    # For database admins, check if they're assigned to this server
    if request.user.has_database_admin_access() and not request.user.has_admin_access():
        if request.user not in server.assigned_admins.all():
            print(f"Database admin not assigned to server: {request.user.username}")
            return JsonResponse({'error': 'Permission denied'}, status=403)
    
    try:
        connector = SQLServerConnector(server)
        conn = connector._get_connection()
        cursor = conn.cursor()
        
        # Read optional timestamp and minutes from query params
        ts_param = request.GET.get('timestamp')
        minutes = int(request.GET.get('minutes', 30))
        if ts_param:
            try:
                # Parse ISO timestamp
                current_time = timezone.make_aware(timezone.datetime.fromisoformat(ts_param.replace('Z', '+00:00')))
            except Exception:
                current_time = timezone.now()
        else:
            current_time = timezone.now()

        analysis_window = current_time - timedelta(minutes=minutes)
        
        print("Executing CPU spike analysis queries...")
        
        # 1. Top CPU-Consuming Queries
        top_queries_sql = """
        SELECT TOP 10
            qs.sql_handle,
            qs.query_hash,
            qs.total_worker_time / 1000.0 as total_cpu_ms,
            qs.execution_count,
            qs.total_worker_time / qs.execution_count / 1000.0 as avg_cpu_ms,
            qs.total_elapsed_time / 1000.0 as total_elapsed_ms,
            qs.total_logical_reads,
            qs.total_physical_reads,
            qs.last_execution_time,
            st.text as query_text,
            SUBSTRING(st.text, (qs.statement_start_offset/2)+1,
                ((CASE qs.statement_end_offset
                    WHEN -1 THEN DATALENGTH(st.text)
                    ELSE qs.statement_end_offset
                  END - qs.statement_start_offset)/2) + 1) AS statement_text
        FROM sys.dm_exec_query_stats qs
        CROSS APPLY sys.dm_exec_sql_text(qs.sql_handle) st
        WHERE qs.last_execution_time >= DATEADD(minute, -30, GETDATE())
        ORDER BY qs.total_worker_time DESC
        """
        
        cursor.execute(top_queries_sql)
        top_queries = cursor.fetchall()
        
        # 2. Current active sessions with high CPU
        active_sessions_sql = """
        SELECT 
            s.session_id,
            s.login_name,
            s.program_name,
            s.host_name,
            ISNULL(r.status, s.status) as status,
            ISNULL(r.command, 'AWAITING COMMAND') as command,
            ISNULL(r.cpu_time, s.cpu_time) as cpu_time,
            ISNULL(r.reads, s.reads) as reads,
            ISNULL(r.writes, s.writes) as writes,
            ISNULL(r.logical_reads, s.logical_reads) as logical_reads,
            ISNULL(r.wait_type, 'MISCELLANEOUS') as wait_type,
            ISNULL(r.wait_time, 0) as wait_time,
            s.memory_usage * 8 as memory_usage_kb,
            ISNULL(t.text, 'No active query') as current_query,
            r.blocking_session_id,
            r.total_elapsed_time,
            s.last_request_start_time,
            s.last_request_end_time
        FROM sys.dm_exec_sessions s
        LEFT JOIN sys.dm_exec_requests r ON s.session_id = r.session_id
        OUTER APPLY sys.dm_exec_sql_text(r.sql_handle) t
        WHERE s.is_user_process = 1
          AND (s.cpu_time > 100 OR r.cpu_time > 50)  -- Sessions with notable CPU usage
        ORDER BY ISNULL(r.cpu_time, s.cpu_time) DESC
        """
        
        cursor.execute(active_sessions_sql)
        active_sessions = cursor.fetchall()
        
        # 3. Wait statistics for CPU bottlenecks
        wait_stats_sql = """
        SELECT TOP 10
            wait_type,
            waiting_tasks_count,
            wait_time_ms,
            max_wait_time_ms,
            signal_wait_time_ms,
            wait_time_ms - signal_wait_time_ms as resource_wait_time_ms,
            CAST(100.0 * wait_time_ms / SUM(wait_time_ms) OVER() AS DECIMAL(5,2)) as percentage
        FROM sys.dm_os_wait_stats
        WHERE wait_type IN (
            'SOS_SCHEDULER_YIELD', 'THREADPOOL', 'RESOURCE_SEMAPHORE',
            'CXPACKET', 'PAGEIOLATCH_SH', 'PAGEIOLATCH_EX', 'WRITELOG',
            'LCK_M_S', 'LCK_M_X', 'LCK_M_IX'
        )
        AND wait_time_ms > 0
        ORDER BY wait_time_ms DESC
        """
        
        cursor.execute(wait_stats_sql)
        wait_stats = cursor.fetchall()
        
        # 4. Index usage and missing indexes
        missing_indexes_sql = """
        SELECT TOP 5
            migs.avg_total_user_cost * (migs.avg_user_impact / 100.0) * (migs.user_seeks + migs.user_scans) AS improvement_measure,
            'CREATE INDEX [IX_' + OBJECT_NAME(mid.object_id) + '_' + 
                ISNULL(mid.equality_columns,'') + 
                CASE WHEN mid.inequality_columns IS NOT NULL 
                     THEN '_' + mid.inequality_columns 
                     ELSE '' END + '] ON ' + 
                SCHEMA_NAME(o.schema_id) + '.' + OBJECT_NAME(mid.object_id) + 
                ' (' + ISNULL(mid.equality_columns,'') + 
                CASE WHEN mid.inequality_columns IS NOT NULL 
                     THEN CASE WHEN mid.equality_columns IS NOT NULL THEN ',' ELSE '' END + mid.inequality_columns 
                     ELSE '' END + ')' + 
                ISNULL(' INCLUDE (' + mid.included_columns + ')', '') AS create_index_statement,
            migs.avg_user_impact,
            migs.user_seeks + migs.user_scans as total_seeks_scans,
            OBJECT_NAME(mid.object_id) as table_name
        FROM sys.dm_db_missing_index_groups mig
        INNER JOIN sys.dm_db_missing_index_group_stats migs ON migs.group_handle = mig.index_group_handle
        INNER JOIN sys.dm_db_missing_index_details mid ON mig.index_handle = mid.index_handle
        INNER JOIN sys.objects o ON mid.object_id = o.object_id
        WHERE migs.avg_total_user_cost * (migs.avg_user_impact / 100.0) * (migs.user_seeks + migs.user_scans) > 10
        ORDER BY improvement_measure DESC
        """
        
        cursor.execute(missing_indexes_sql)
        missing_indexes = cursor.fetchall()

        # 5. System metrics snapshot near the timestamp (batch requests/sec, compilations/sec, connections, page life expectancy)
        try:
            system_metrics_sql = """
            SELECT
                (SELECT cntr_value FROM sys.dm_os_performance_counters WHERE counter_name = 'Batch Requests/sec' AND instance_name = '_Total') AS batch_requests_sec,
                (SELECT cntr_value FROM sys.dm_os_performance_counters WHERE counter_name = 'SQL Compilations/sec' AND instance_name = '_Total') AS sql_compilations_sec,
                (SELECT COUNT(*) FROM sys.dm_exec_connections) AS active_connections,
                (SELECT TOP 1 cntr_value FROM sys.dm_os_performance_counters WHERE counter_name = 'Page life expectancy') AS page_life_expectancy
            """
            cursor.execute(system_metrics_sql)
            system_metrics_row = cursor.fetchone()
        except Exception as e:
            print('Error fetching system metrics:', e)
            system_metrics_row = None

        # 6. Blocking analysis - find blocking sessions and their blocked sessions near the timestamp
        try:
            blocking_sql = """
            SELECT
                r.session_id AS blocker_spid,
                r.wait_type,
                r.blocking_session_id,
                st.text AS blocker_query
            FROM sys.dm_exec_requests r
            OUTER APPLY sys.dm_exec_sql_text(r.sql_handle) st
            WHERE r.blocking_session_id IS NOT NULL
            """
            cursor.execute(blocking_sql)
            blocking_rows = cursor.fetchall()
        except Exception as e:
            print('Error fetching blocking info:', e)
            blocking_rows = []
        
        # Process results
        query_analysis = []
        for row in top_queries:
            query_analysis.append({
                'query_hash': str(row[1]) if row[1] else 'Unknown',
                'total_cpu_ms': float(row[2]) if row[2] else 0,
                'execution_count': row[3] or 0,
                'avg_cpu_ms': float(row[4]) if row[4] else 0,
                'total_elapsed_ms': float(row[5]) if row[5] else 0,
                'logical_reads': row[6] or 0,
                'physical_reads': row[7] or 0,
                'last_execution': row[8].strftime('%Y-%m-%d %H:%M:%S') if row[8] else 'Unknown',
                'query_text': (row[10] or row[9] or 'Query text not available')[:500] + ('...' if len(row[10] or row[9] or '') > 500 else ''),
                'full_query': row[9] or 'Full query not available'
            })
        
        session_analysis = []
        for row in active_sessions:
            session_analysis.append({
                'session_id': row[0],
                'login_name': row[1] or 'Unknown',
                'program_name': row[2] or 'Unknown',
                'host_name': row[3] or 'Unknown',
                'status': row[4] or 'Unknown',
                'command': row[5],
                'cpu_time_ms': row[6] or 0,
                'reads': row[7] or 0,
                'writes': row[8] or 0,
                'logical_reads': row[9] or 0,
                'wait_type': row[10],
                'wait_time_ms': row[11] or 0,
                'memory_usage_kb': row[12] or 0,
                'current_query': (row[13] or 'No active query')[:300] + ('...' if len(row[13] or '') > 300 else ''),
                'blocking_session': row[14] or None,
                'elapsed_time_ms': row[15] or 0,
                'last_start': row[16].strftime('%Y-%m-%d %H:%M:%S') if row[16] else 'Unknown',
                'last_end': row[17].strftime('%Y-%m-%d %H:%M:%S') if row[17] else 'Unknown'
            })
        
        wait_analysis = []
        for row in wait_stats:
            wait_analysis.append({
                'wait_type': row[0],
                'waiting_tasks': row[1] or 0,
                'wait_time_ms': row[2] or 0,
                'max_wait_ms': row[3] or 0,
                'signal_wait_ms': row[4] or 0,
                'resource_wait_ms': row[5] or 0,
                'percentage': float(row[6]) if row[6] else 0
            })
        
        index_recommendations = []
        for row in missing_indexes:
            index_recommendations.append({
                'improvement_score': float(row[0]) if row[0] else 0,
                'create_statement': row[1] or 'N/A',
                'impact_percentage': float(row[2]) if row[2] else 0,
                'usage_count': row[3] or 0,
                'table_name': row[4] or 'Unknown'
            })

        # Serialize system metrics
        system_metrics = {}
        if system_metrics_row:
            try:
                system_metrics = {
                    'batch_requests_sec': system_metrics_row[0],
                    'sql_compilations_sec': system_metrics_row[1],
                    'active_connections': system_metrics_row[2],
                    'page_life_expectancy': system_metrics_row[3]
                }
            except Exception:
                system_metrics = {}

        # Serialize blocking chains
        blocking_chains = []
        for brow in (blocking_rows or []):
            try:
                blocking_chains.append({
                    'blocker_session': brow[0],
                    'wait_type': brow[1],
                    'blocked_session': brow[2],
                    'blocker_query': (brow[3] or '')[:500]
                })
            except Exception:
                continue

        cursor.close()
        conn.close()

        print(f"Found {len(query_analysis)} top queries, {len(session_analysis)} active sessions")

        return JsonResponse({
            'success': True,
            'analysis': {
                'top_queries': query_analysis,
                'active_sessions': session_analysis,
                'wait_statistics': wait_analysis,
                'index_recommendations': index_recommendations,
                'system_metrics': system_metrics,
                'blocking_chains': blocking_chains,
                'analysis_window_minutes': minutes,
                'timestamp': current_time.isoformat(),
                'server_name': server.name
            }
        })
        
    except Exception as e:
        print(f"Error in CPU spike analysis: {e}")
        return JsonResponse({
            'success': False,
            'error': f'Error analyzing CPU spikes: {str(e)}'
        })