from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import csrf_exempt
from django.utils import timezone
import json
from ..models import DatabaseServer, DatabaseType, DatabaseInstance
from ..forms import DatabaseServerForm
from ..utils import SQLServerConnector, test_server_connection
from ..monitoring_service import DatabaseMonitoringService
from monitoring.models import User

# Form is now imported from forms.py

@login_required
def add_database_server(request):
    """
    Add a new database server for monitoring
    """
    if not request.user.has_admin_access() and not request.user.has_database_admin_access():
        messages.error(request, 'Access denied. Administrator privileges required.')
        return redirect('monitoring:dashboard')
    
    if request.method == 'POST':
        form = DatabaseServerForm(request.POST, user=request.user)
        if form.is_valid():
            server = form.save(commit=False)
            server.created_by = request.user
            server.save()
            form.save_m2m()  # Save many-to-many relationships
            
            # If user is database admin, assign them to this server
            if request.user.has_database_admin_access() and not request.user.has_admin_access():
                server.assigned_admins.add(request.user)
            
            # Automatically test connection and set server status
            try:
                # Test the connection
                monitoring_service = DatabaseMonitoringService()
                connection_success = monitoring_service._check_server_status(server)
                
                if connection_success:
                    messages.success(request, f'Database server "{server.name}" added successfully and is ONLINE!')
                else:
                    messages.warning(request, f'Database server "{server.name}" added successfully but appears to be OFFLINE. Please check the connection details.')
                    
            except Exception as e:
                # If connection test fails, set status to error and show warning
                server.status = 'error'
                server.last_monitored = timezone.now()
                server.save(update_fields=['status', 'last_monitored'])
                messages.warning(request, f'Database server "{server.name}" added successfully but connection test failed: {str(e)}')
            
            return redirect('database_monitoring:sqlserver_detail', server_id=server.id)
    else:
        form = DatabaseServerForm(user=request.user)
    
    context = {
        'form': form,
        'title': 'Add Database Server'
    }
    
    return render(request, 'database_monitoring/server_form.html', context)

@login_required
def edit_database_server(request, server_id):
    """
    Edit an existing database server
    """
    server = get_object_or_404(DatabaseServer, id=server_id)
    
    # Check permissions
    if not request.user.has_admin_access():
        if request.user.has_database_admin_access() and request.user not in server.assigned_admins.all():
            messages.error(request, 'Access denied. You are not assigned to this server.')
            return redirect('database_monitoring:server_list')
        elif not request.user.has_database_admin_access():
            messages.error(request, 'Access denied. Administrator privileges required.')
            return redirect('monitoring:dashboard')
    
    if request.method == 'POST':
        form = DatabaseServerForm(request.POST, instance=server, user=request.user)
        if form.is_valid():
            # Check if connection details changed
            connection_fields = ['hostname', 'port', 'username', 'password', 'database_type']
            connection_changed = any(
                form.initial.get(field) != form.cleaned_data.get(field) 
                for field in connection_fields
                if field in form.cleaned_data
            )
            
            server = form.save()
            
            # If connection details changed, automatically test the connection
            if connection_changed:
                try:
                    # Test the connection
                    monitoring_service = DatabaseMonitoringService()
                    connection_success = monitoring_service._check_server_status(server)
                    
                    if connection_success:
                        messages.success(request, f'Database server "{server.name}" updated successfully and is ONLINE!')
                    else:
                        messages.warning(request, f'Database server "{server.name}" updated successfully but appears to be OFFLINE. Please check the connection details.')
                        
                except Exception as e:
                    # If connection test fails, set status to error and show warning
                    server.status = 'error'
                    server.last_monitored = timezone.now()
                    server.save(update_fields=['status', 'last_monitored'])
                    messages.warning(request, f'Database server "{server.name}" updated successfully but connection test failed: {str(e)}')
            else:
                messages.success(request, f'Database server "{server.name}" updated successfully!')
            
            return redirect('database_monitoring:sqlserver_detail', server_id=server.id)
    else:
        form = DatabaseServerForm(instance=server, user=request.user)
    
    context = {
        'form': form,
        'server': server,
        'title': f'Edit {server.name}'
    }
    
    return render(request, 'database_monitoring/server_form.html', context)

@login_required
def manage_server_admins(request, server_id):
    """
    Manage assigned administrators for a database server
    """
    if not request.user.has_admin_access():
        messages.error(request, 'Access denied. Administrator privileges required.')
        return redirect('dashboard')
    
    server = get_object_or_404(DatabaseServer, id=server_id)
    
    if request.method == 'POST':
        admin_ids = request.POST.getlist('assigned_admins')
        database_admins = User.objects.filter(
            id__in=admin_ids,
            role__in=['admin', 'database_admin']
        )
        
        server.assigned_admins.set(database_admins)
        messages.success(request, f'Administrators updated for "{server.name}"')
        return redirect('database_monitoring:sqlserver_detail', server_id=server.id)
    
    # Get all database admins
    database_admins = User.objects.filter(
        role__in=['admin', 'database_admin'],
        is_active=True
    )
    
    assigned_admin_ids = list(server.assigned_admins.values_list('id', flat=True))
    
    context = {
        'server': server,
        'database_admins': database_admins,
        'assigned_admin_ids': assigned_admin_ids,
    }
    
    return render(request, 'database_monitoring/manage_server_admins.html', context)


@login_required
@csrf_exempt
def test_connection_form(request):
    """
    Test database connection during form entry
    """
    if request.method != 'POST':
        return JsonResponse({'error': 'Method not allowed'}, status=405)
    
    if not request.user.has_admin_access() and not request.user.has_database_admin_access():
        return JsonResponse({'error': 'Permission denied'}, status=403)
    
    try:
        data = json.loads(request.body)
        hostname = data.get('hostname')
        port = data.get('port')
        username = data.get('username')
        password = data.get('password')
        database_type = data.get('database_type')
        
        if not all([hostname, port, username, password]):
            return JsonResponse({
                'success': False,
                'message': 'All connection fields are required'
            })
        
        # Create a temporary server object for testing
        from ..models import DatabaseType
        db_type = get_object_or_404(DatabaseType, id=database_type)
        
        # Test the connection based on database type
        if db_type.name == 'sqlserver':
            try:
                import pyodbc
                
                # Try to find a SQL Server driver
                drivers = [d for d in pyodbc.drivers() if 'SQL Server' in d]
                if not drivers:
                    return JsonResponse({
                        'success': False,
                        'message': 'No SQL Server ODBC driver found. Please install SQL Server ODBC Driver.'
                    })
                
                driver = drivers[0]
                connection_string = f"DRIVER={{{driver}}};SERVER={hostname},{port};DATABASE=master;UID={username};PWD={password};TrustServerCertificate=yes"
                
                conn = pyodbc.connect(connection_string, timeout=10)
                cursor = conn.cursor()
                cursor.execute("SELECT @@VERSION, @@SERVERNAME")
                result = cursor.fetchone()
                version_info = result[0]
                server_name = result[1]
                cursor.close()
                conn.close()
                
                return JsonResponse({
                    'success': True,
                    'message': f'Connection successful!\n\nServer: {server_name}\nVersion: {version_info[:100]}...'
                })
                
            except ImportError:
                # Try pymssql as fallback
                try:
                    import pymssql
                    conn = pymssql.connect(
                        server=hostname,
                        port=port,
                        user=username,
                        password=password,
                        database='master'
                    )
                    cursor = conn.cursor()
                    cursor.execute("SELECT @@VERSION, @@SERVERNAME")
                    result = cursor.fetchone()
                    version_info = result[0]
                    server_name = result[1]
                    cursor.close()
                    conn.close()
                    
                    return JsonResponse({
                        'success': True,
                        'message': f'Connection successful!\n\nServer: {server_name}\nVersion: {version_info[:100]}...'
                    })
                    
                except ImportError:
                    return JsonResponse({
                        'success': False,
                        'message': 'SQL Server drivers not available. Please install pyodbc or pymssql.'
                    })
                    
            except Exception as e:
                return JsonResponse({
                    'success': False,
                    'message': f'Connection failed: {str(e)}'
                })
        else:
            return JsonResponse({
                'success': False,
                'message': f'Connection testing for {db_type.display_name} is not yet implemented.'
            })
            
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'Error testing connection: {str(e)}'
        })


@login_required
@require_http_methods(["GET"])
def get_database_type_ports(request):
    """
    Get database type to default port mapping for JavaScript
    """
    try:
        database_types = DatabaseType.objects.filter(is_active=True)
        port_mapping = {}
        
        for db_type in database_types:
            port_mapping[str(db_type.id)] = {
                'name': db_type.name,
                'display_name': db_type.display_name,
                'default_port': db_type.default_port
            }
        
        return JsonResponse({
            'success': True,
            'port_mapping': port_mapping
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        }, status=500)


@login_required
def delete_database_server(request, server_id):
    """
    Delete a database server and all its associated data
    """
    server = get_object_or_404(DatabaseServer, id=server_id)
    
    # Check permissions
    if not request.user.has_admin_access():
        messages.error(request, 'Access denied. Only administrators can delete servers.')
        return redirect('database_monitoring:server_list')
    
    if request.method == 'POST':
        server_name = server.name
        
        # Delete associated data
        from ..models import SQLServerMetrics, DatabaseAlert
        SQLServerMetrics.objects.filter(server=server).delete()
        DatabaseInstance.objects.filter(server=server).delete()
        DatabaseAlert.objects.filter(server=server).delete()
        
        # Delete the server
        server.delete()
        
        messages.success(request, f'Database server "{server_name}" and all associated data have been deleted.')
        return redirect('database_monitoring:server_list')
    else:
        messages.error(request, 'Invalid request method.')
        return redirect('database_monitoring:server_list')

@login_required
@require_http_methods(["POST"])
def test_server_connection(request, server_id):
    """
    Test connection to a specific database server
    """
    server = get_object_or_404(DatabaseServer, id=server_id)
    
    # Check permissions
    if not request.user.has_admin_access():
        if request.user.has_database_admin_access() and request.user not in server.assigned_admins.all():
            return JsonResponse({'error': 'Access denied. You are not assigned to this server.'}, status=403)
        elif not request.user.has_database_admin_access():
            return JsonResponse({'error': 'Access denied. Administrator privileges required.'}, status=403)
    
    try:
        # Test the connection
        monitoring_service = DatabaseMonitoringService()
        connection_success = monitoring_service._check_server_status(server)
        
        if connection_success:
            return JsonResponse({
                'success': True,
                'message': f'Connection to {server.name} successful! Server is ONLINE.',
                'status': 'online'
            })
        else:
            return JsonResponse({
                'success': False,
                'message': f'Connection to {server.name} failed. Server appears to be OFFLINE.',
                'status': 'offline'
            })
            
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'Connection test failed: {str(e)}',
            'status': 'error'
        })

@login_required
@require_http_methods(["POST"])
def collect_server_metrics(request, server_id):
    """
    Collect metrics for a specific database server
    """
    server = get_object_or_404(DatabaseServer, id=server_id)
    
    # Check permissions
    if not request.user.has_admin_access():
        if request.user.has_database_admin_access() and request.user not in server.assigned_admins.all():
            return JsonResponse({'error': 'Access denied. You are not assigned to this server.'}, status=403)
        elif not request.user.has_database_admin_access():
            return JsonResponse({'error': 'Access denied. Administrator privileges required.'}, status=403)
    
    try:
        # Import the management command
        from django.core.management import call_command
        from io import StringIO
        import sys
        
        # Capture the output
        out = StringIO()
        
        # Call the management command for this specific server
        call_command('collect_sqlserver_metrics', server_id=server_id, stdout=out, stderr=out)
        
        output = out.getvalue()
        out.close()
        
        # Check if the command was successful
        if '✓ Collected metrics for' in output:
            return JsonResponse({
                'success': True,
                'message': f'Metrics collected successfully for {server.name}!',
                'output': output
            })
        else:
            return JsonResponse({
                'success': False,
                'message': f'Failed to collect metrics for {server.name}. Check server status.',
                'output': output
            })
            
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'Metrics collection failed: {str(e)}',
            'output': str(e)
        })

@login_required
def refresh_database_list(request, server_id):
    """
    Refresh the list of databases for a server
    """
    if not request.user.has_database_admin_access():
        return JsonResponse({'error': 'Access denied'}, status=403)
    
    server = get_object_or_404(DatabaseServer, id=server_id)
    
    # Check access
    if request.user.role == 'database_admin' and request.user not in server.assigned_admins.all():
        return JsonResponse({'error': 'Access denied'}, status=403)
    
    try:
        if server.database_type.name == 'sqlserver':
            import pyodbc
            
            connection_string = (
                f"DRIVER={{ODBC Driver 17 for SQL Server}};"
                f"SERVER={server.hostname},{server.port};"
                f"UID={server.username};"
                f"PWD={server.password};"
                f"Encrypt=yes;"
                f"TrustServerCertificate=yes;"
            )
            
            conn = pyodbc.connect(connection_string, timeout=10)
            cursor = conn.cursor()
            
            # Get database list with sizes
            cursor.execute("""
                SELECT 
                    d.name,
                    CAST(SUM(mf.size * 8.0 / 1024) AS DECIMAL(10,2)) as size_mb,
                    d.collation_name,
                    SUSER_SNAME(d.owner_sid) as owner
                FROM sys.databases d
                LEFT JOIN sys.master_files mf ON d.database_id = mf.database_id
                WHERE d.state = 0  -- ONLINE
                AND d.name NOT IN ('master', 'tempdb', 'model', 'msdb')
                GROUP BY d.name, d.collation_name, d.owner_sid
            """)
            
            databases_from_server = cursor.fetchall()
            cursor.close()
            conn.close()
            
            # Update database instances
            updated_count = 0
            created_count = 0
            
            for db_info in databases_from_server:
                db_name, size_mb, collation, owner = db_info
                
                db_instance, created = DatabaseInstance.objects.get_or_create(
                    server=server,
                    name=db_name,
                    defaults={
                        'size_mb': size_mb or 0,
                        'collation': collation or '',
                        'owner': owner or '',
                        'is_online': True
                    }
                )
                
                if not created:
                    db_instance.size_mb = size_mb or 0
                    db_instance.collation = collation or ''
                    db_instance.owner = owner or ''
                    db_instance.is_online = True
                    db_instance.save()
                    updated_count += 1
                else:
                    created_count += 1
            
            return JsonResponse({
                'success': True,
                'message': f'Database list refreshed. Created: {created_count}, Updated: {updated_count}',
                'created_count': created_count,
                'updated_count': updated_count
            })
            
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'Failed to refresh database list: {str(e)}'
        })

@login_required
@require_http_methods(["DELETE"])
def delete_database_server(request, server_id):
    """
    Delete a database server (admin only)
    """
    if not request.user.has_admin_access():
        return JsonResponse({'error': 'Access denied'}, status=403)
    
    server = get_object_or_404(DatabaseServer, id=server_id)
    server_name = server.name
    
    try:
        server.delete()
        return JsonResponse({
            'success': True,
            'message': f'Database server "{server_name}" deleted successfully'
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'Failed to delete server: {str(e)}'
        })

@login_required
def server_search_api(request):
    """API endpoint to search for servers by name"""
    if request.method != 'POST':
        return JsonResponse({'error': 'Method not allowed'}, status=405)
    
    if not request.user.has_database_admin_access():
        return JsonResponse({'error': 'Permission denied'}, status=403)
    
    try:
        data = json.loads(request.body)
        server_name = data.get('server_name', '').strip()
        
        if not server_name:
            return JsonResponse({'success': False, 'message': 'Server name required'})
        
        # Get servers based on user role
        if request.user.role == 'database_admin':
            servers = DatabaseServer.objects.filter(assigned_admins=request.user, is_active=True)
        else:
            servers = DatabaseServer.objects.filter(is_active=True)
        
        # Search for server by name (case-insensitive)
        server = servers.filter(name__icontains=server_name).first()
        
        if server:
            return JsonResponse({
                'success': True, 
                'server_id': str(server.id),
                'server_name': server.name
            })
        else:
            return JsonResponse({
                'success': False, 
                'message': f'Server "{server_name}" not found'
            })
            
    except json.JSONDecodeError:
        return JsonResponse({'error': 'Invalid JSON'}, status=400)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500) 