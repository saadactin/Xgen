#!/usr/bin/env python3
"""
Fix the connection API to return all data regardless of time filter
"""

def fix_connection_api():
    print("Fixing connection API to return all data...")
    
    # Read the views file
    with open('database_monitoring/views/monitoring_charts_views.py', 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Fix the connected_devices_api function
    old_function = '''@login_required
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
        hours = int(request.GET.get('hours', 1))
    except ValueError:
        return JsonResponse({
            'success': False,
            'error': 'Invalid parameter',
            'message': 'Invalid hours parameter'
        }, status=400)
    
    time_threshold = timezone.now() - timezone.timedelta(hours=hours)
    
    try:
        from database_monitoring.models import SConnectedDevices
        
        records = SConnectedDevices.objects.filter(
            server=server,
            timestamp__gte=time_threshold
        ).order_by('timestamp')
        
        if not records.exists():
            return JsonResponse({
                'success': True,
                'message': f'No data available for the last {hours} hour(s)',
                'timestamps': [],
                'connected_devices': []
            })
        
        timestamps = []
        connected_devices_data = []
        
        for record in records:
            timestamps.append(timezone.localtime(record.timestamp).isoformat())
            connected_devices_data.append(record.connected_devices)
        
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
        }, status=500)'''
    
    new_function = '''@login_required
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
        }, status=500)'''
    
    # Replace the function
    content = content.replace(old_function, new_function)
    
    # Fix the connected_users_api function
    old_users_function = '''@login_required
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
        hours = int(request.GET.get('hours', 1))
    except ValueError:
        return JsonResponse({
            'success': False,
            'error': 'Invalid parameter',
            'message': 'Invalid hours parameter'
        }, status=400)
    
    time_threshold = timezone.now() - timezone.timedelta(hours=hours)
    
    try:
        from database_monitoring.models import SConnectedUsers
        
        records = SConnectedUsers.objects.filter(
            server=server,
            timestamp__gte=time_threshold
        ).order_by('timestamp')
        
        if not records.exists():
            return JsonResponse({
                'success': True,
                'message': f'No data available for the last {hours} hour(s)',
                'timestamps': [],
                'connected_users': []
            })
        
        timestamps = []
        connected_users_data = []
        
        for record in records:
            timestamps.append(timezone.localtime(record.timestamp).isoformat())
            connected_users_data.append(record.connected_users)
        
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
        }, status=500)'''
    
    new_users_function = '''@login_required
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
        }, status=500)'''
    
    # Replace the function
    content = content.replace(old_users_function, new_users_function)
    
    # Fix the user_sessions_api function
    old_sessions_function = '''@login_required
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
        hours = int(request.GET.get('hours', 1))
    except ValueError:
        return JsonResponse({
            'success': False,
            'error': 'Invalid parameter',
            'message': 'Invalid hours parameter'
        }, status=400)
    
    time_threshold = timezone.now() - timezone.timedelta(hours=hours)
    
    try:
        from database_monitoring.models import SUserSession
        
        records = SUserSession.objects.filter(
            server=server,
            timestamp__gte=time_threshold
        ).order_by('timestamp')
        
        if not records.exists():
            return JsonResponse({
                'success': True,
                'message': f'No data available for the last {hours} hour(s)',
                'timestamps': [],
                'user_sessions': []
            })
        
        timestamps = []
        user_sessions_data = []
        
        for record in records:
            timestamps.append(timezone.localtime(record.timestamp).isoformat())
            user_sessions_data.append(record.user_sessions)
        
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
        }, status=500)'''
    
    new_sessions_function = '''@login_required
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
        }, status=500)'''
    
    # Replace the function
    content = content.replace(old_sessions_function, new_sessions_function)
    
    # Fix the system_sessions_api function
    old_system_function = '''@login_required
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
        hours = int(request.GET.get('hours', 1))
    except ValueError:
        return JsonResponse({
            'success': False,
            'error': 'Invalid parameter',
            'message': 'Invalid hours parameter'
        }, status=400)
    
    time_threshold = timezone.now() - timezone.timedelta(hours=hours)
    
    try:
        from database_monitoring.models import SSystemSession
        
        records = SSystemSession.objects.filter(
            server=server,
            timestamp__gte=time_threshold
        ).order_by('timestamp')
        
        if not records.exists():
            return JsonResponse({
                'success': True,
                'message': f'No data available for the last {hours} hour(s)',
                'timestamps': [],
                'system_sessions': []
            })
        
        timestamps = []
        system_sessions_data = []
        
        for record in records:
            timestamps.append(timezone.localtime(record.timestamp).isoformat())
            system_sessions_data.append(record.system_sessions)
        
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
        }, status=500)'''
    
    new_system_function = '''@login_required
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
        }, status=500)'''
    
    # Replace the function
    content = content.replace(old_system_function, new_system_function)
    
    # Write back to file
    with open('database_monitoring/views/monitoring_charts_views.py', 'w', encoding='utf-8') as f:
        f.write(content)
    
    print("Connection API fixed to return all data!")

if __name__ == "__main__":
    fix_connection_api() 