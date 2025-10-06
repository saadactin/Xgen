from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.utils import timezone
from datetime import timedelta
from ..models import (
    DatabaseServer, SQLServerMetrics, MySQLMetrics, PostgreSQLMetrics, MongoDBMetrics,
    DatabaseAlert, DiskSpaceMetrics, DatabaseWaitStats
)
from ..utils import get_latest_metrics_for_server
import json
import logging

logger = logging.getLogger(__name__)

@login_required
def multi_database_detailed_view(request, server_id):
    """Database-type-aware detailed view for any database server"""
    server = get_object_or_404(DatabaseServer, id=server_id)
    db_type = server.database_type.name.lower()
    
    # Debug logging
    logger.info(f"[TEMPLATE DEBUG] Server: {server.name}, DB Type: {db_type}")
    
    # Get latest metrics based on database type
    latest_metric = get_latest_metrics_for_server(server)
    logger.info(f"[TEMPLATE DEBUG] Latest metric found: {latest_metric is not None}")
    
    # Get latest disk metrics (common for all database types)
    latest_disk = DiskSpaceMetrics.objects.filter(server=server).order_by('-timestamp').first()
    
    # Get time range for historical data (last 24 hours)
    time_threshold = timezone.now() - timedelta(hours=24)
    
    # Get historical metrics based on database type
    historical_metrics = get_historical_metrics_for_db_type(server, db_type, time_threshold)
    
    # Get active alerts (common for all database types)
    active_alerts = DatabaseAlert.objects.filter(
        server=server,
        status='active'
    ).order_by('-created_at')
    
    # Get database-specific metrics summary
    metrics_summary = get_metrics_summary_for_db_type(server, latest_metric, db_type)
    logger.info(f"[TEMPLATE DEBUG] Metrics summary generated: {metrics_summary is not None}")
    if metrics_summary:
        logger.info(f"[TEMPLATE DEBUG] Sample metrics: connections={metrics_summary.get('connections')}, memory={metrics_summary.get('memory_usage_mb')}")
    
    context = {
        'server': server,
        'db_type': db_type,
        'latest_metric': latest_metric,
        'latest_disk': latest_disk,
        'historical_metrics': historical_metrics,
        'active_alerts': active_alerts,
        'metrics_summary': metrics_summary,
        'time_threshold': time_threshold,
    }
    
    # Use database-specific template or fallback to generic one
    template_map = {
        'sqlserver': 'database_monitoring/detailed_instance.html',
        'mysql': 'database_monitoring/mysql_detailed_instance.html',
        'postgresql': 'database_monitoring/postgresql_detailed_instance.html',
        'mongodb': 'database_monitoring/mongodb_detailed_instance.html',
    }
    
    template_name = template_map.get(db_type, 'database_monitoring/generic_detailed_instance.html')
    logger.info(f"[TEMPLATE DEBUG] Using template: {template_name}")
    
    return render(request, template_name, context)

def get_historical_metrics_for_db_type(server, db_type, time_threshold):
    """Get historical metrics based on database type"""
    if db_type == 'sqlserver':
        return SQLServerMetrics.objects.filter(
            server=server,
            timestamp__gte=time_threshold
        ).order_by('timestamp')
    elif db_type == 'mysql':
        return MySQLMetrics.objects.filter(
            server=server,
            timestamp__gte=time_threshold
        ).order_by('timestamp')
    elif db_type == 'postgresql':
        return PostgreSQLMetrics.objects.filter(
            server=server,
            timestamp__gte=time_threshold
        ).order_by('timestamp')
    elif db_type == 'mongodb':
        return MongoDBMetrics.objects.filter(
            server=server,
            timestamp__gte=time_threshold
        ).order_by('timestamp')
    else:
        return []

def get_metrics_summary_for_db_type(server, latest_metric, db_type):
    """Get database-type-specific metrics summary"""
    if not latest_metric:
        return {}
    
    if db_type == 'sqlserver':
        return {
            'cpu_usage': getattr(latest_metric, 'cpu_usage_percent', 0),
            'memory_usage_mb': getattr(latest_metric, 'memory_usage_mb', 0),
            'memory_percentage': getattr(latest_metric, 'memory_percentage_used', 0),
            'connections': getattr(latest_metric, 'user_connections', 0),
            'max_connections': getattr(latest_metric, 'max_connections', 0),
            'buffer_cache_hit_ratio': getattr(latest_metric, 'buffer_cache_hit_ratio', 0),
            'page_life_expectancy': getattr(latest_metric, 'page_life_expectancy', 0),
            'blocked_processes': getattr(latest_metric, 'blocked_processes', 0),
            'database_specific': {
                'batch_requests_per_sec': getattr(latest_metric, 'batch_requests_per_sec', 0),
                'page_reads_per_sec': getattr(latest_metric, 'page_reads_per_sec', 0),
                'page_writes_per_sec': getattr(latest_metric, 'page_writes_per_sec', 0),
                'lock_waits_per_sec': getattr(latest_metric, 'lock_waits_per_sec', 0),
            }
        }
    elif db_type == 'mysql':
        return {
            'cpu_usage': 0,  # MySQL doesn't track system CPU
            'memory_usage_mb': 0,  # MySQL doesn't track system memory
            'memory_percentage': 0,
            'connections': getattr(latest_metric, 'threads_connected', 0),
            'max_connections': getattr(latest_metric, 'max_connections', 0),
            'buffer_cache_hit_ratio': calculate_mysql_buffer_hit_ratio(latest_metric),
            'slow_queries': getattr(latest_metric, 'slow_queries', 0),
            'queries_per_second': getattr(latest_metric, 'queries_per_second', 0),
            'database_specific': {
                'innodb_buffer_pool_pages_data': getattr(latest_metric, 'innodb_buffer_pool_pages_data', 0),
                'innodb_buffer_pool_pages_free': getattr(latest_metric, 'innodb_buffer_pool_pages_free', 0),
                'innodb_row_lock_waits': getattr(latest_metric, 'innodb_row_lock_waits', 0),
                'innodb_row_lock_time_avg': getattr(latest_metric, 'innodb_row_lock_time_avg', 0),
                'replication_lag': getattr(latest_metric, 'slave_lag', None),
                'replication_running': getattr(latest_metric, 'slave_running', False),
                'com_select': getattr(latest_metric, 'com_select', 0),
                'com_insert': getattr(latest_metric, 'com_insert', 0),
                'com_update': getattr(latest_metric, 'com_update', 0),
                'com_delete': getattr(latest_metric, 'com_delete', 0),
            }
        }
    elif db_type == 'postgresql':
        return {
            'cpu_usage': 0,  # PostgreSQL doesn't track system CPU
            'memory_usage_mb': 0,  # PostgreSQL doesn't track system memory  
            'memory_percentage': 0,
            'connections': getattr(latest_metric, 'active_connections', 0),
            'max_connections': getattr(latest_metric, 'max_connections', 0),
            'buffer_cache_hit_ratio': getattr(latest_metric, 'buffer_hit_ratio', 0),
            'locks_waiting': getattr(latest_metric, 'locks_waiting', 0),
            'deadlocks': getattr(latest_metric, 'deadlocks', 0),
            'database_specific': {
                'commits_per_second': getattr(latest_metric, 'commits_per_second', 0),
                'rollbacks_per_second': getattr(latest_metric, 'rollbacks_per_second', 0),
                'checkpoints_timed': getattr(latest_metric, 'checkpoints_timed', 0),
                'checkpoints_req': getattr(latest_metric, 'checkpoints_req', 0),
                'wal_files': getattr(latest_metric, 'wal_files', 0),
                'wal_size_mb': getattr(latest_metric, 'wal_size_mb', 0),
                'replication_slot_count': getattr(latest_metric, 'replication_slot_count', 0),
            }
        }
    elif db_type == 'mongodb':
        total_connections = getattr(latest_metric, 'current_connections', 0) + getattr(latest_metric, 'available_connections', 0)
        # Calculate index hit ratio (MongoDB doesn't have a direct equivalent, so we'll use a placeholder)
        # In a real implementation, you'd calculate this from MongoDB's index stats
        index_hits = getattr(latest_metric, 'index_hits', 0)
        index_misses = getattr(latest_metric, 'index_misses', 0)
        index_hit_ratio = 0
        if (index_hits + index_misses) > 0:
            index_hit_ratio = (index_hits / (index_hits + index_misses)) * 100
        
        return {
            'cpu_usage': 0,  # MongoDB doesn't track system CPU
            'memory_usage_mb': getattr(latest_metric, 'resident_memory_mb', 0),
            'memory_percentage': 0,
            'connections': getattr(latest_metric, 'current_connections', 0),
            'max_connections': total_connections,
            'index_hit_ratio': index_hit_ratio,
            'data_size_mb': getattr(latest_metric, 'data_size_mb', 0),
            'total_size_mb': getattr(latest_metric, 'total_size_mb', 0),
            'database_specific': {
                'insert_operations': getattr(latest_metric, 'insert_operations', 0),
                'query_operations': getattr(latest_metric, 'query_operations', 0),
                'update_operations': getattr(latest_metric, 'update_operations', 0),
                'delete_operations': getattr(latest_metric, 'delete_operations', 0),
                'is_master': getattr(latest_metric, 'is_master', False),
                'is_secondary': getattr(latest_metric, 'is_secondary', False),
                'replication_set_name': getattr(latest_metric, 'replication_set_name', ''),
                'is_shard': getattr(latest_metric, 'is_shard', False),
                'chunks_count': getattr(latest_metric, 'chunks_count', 0),
                'total_created_connections': getattr(latest_metric, 'total_created_connections', 0),
                'virtual_memory_mb': getattr(latest_metric, 'virtual_memory_mb', 0),
                'mapped_memory_mb': getattr(latest_metric, 'mapped_memory_mb', 0),
                'storage_size_mb': getattr(latest_metric, 'storage_size_mb', 0),
                'index_size_mb': getattr(latest_metric, 'index_size_mb', 0),
                'wt_cache_current_bytes': getattr(latest_metric, 'wt_cache_current_bytes', 0),
                'wt_cache_max_bytes': getattr(latest_metric, 'wt_cache_max_bytes', 0),
                'wt_cache_pages_evicted': getattr(latest_metric, 'wt_cache_pages_evicted', 0),
                'documents_inserted': getattr(latest_metric, 'documents_inserted', 0),
                'documents_returned': getattr(latest_metric, 'documents_returned', 0),
                'documents_updated': getattr(latest_metric, 'documents_updated', 0),
                'documents_deleted': getattr(latest_metric, 'documents_deleted', 0),
            }
        }
    else:
        return {}

def calculate_mysql_buffer_hit_ratio(metric):
    """Calculate MySQL buffer pool hit ratio"""
    if not metric:
        return 0
    
    reads = getattr(metric, 'innodb_buffer_pool_reads', 0)
    read_requests = getattr(metric, 'innodb_buffer_pool_read_requests', 0)
    
    if read_requests > 0:
        return ((read_requests - reads) / read_requests) * 100
    return 0

@login_required
def database_backup_status_api(request, server_id):
    """API endpoint for database backup status - database type aware"""
    server = get_object_or_404(DatabaseServer, id=server_id)
    db_type = server.database_type.name.lower()
    
    try:
        if db_type == 'sqlserver':
            # Use existing SQL Server backup monitoring
            from ..views.monitoring_charts_views import detailed_backup_status_api
            return detailed_backup_status_api(request, server_id)
        else:
            # For non-SQL Server databases, return appropriate message
            backup_info = get_non_sqlserver_backup_info(db_type)
            return JsonResponse({
                'success': True,
                'database_type': db_type,
                'backup_info': backup_info,
                'databases': []
            })
    except Exception as e:
        logger.error(f"Error getting backup status for {server.name} ({db_type}): {str(e)}")
        return JsonResponse({
            'success': False,
            'error': f'Failed to retrieve backup status: {str(e)}',
            'database_type': db_type
        })

def get_non_sqlserver_backup_info(db_type):
    """Get backup information for non-SQL Server databases"""
    backup_info = {
        'mysql': {
            'title': 'MySQL Backup Monitoring',
            'description': 'MySQL backup monitoring uses different tools like mysqldump, MySQL Enterprise Backup, or Percona XtraBackup. This system focuses on performance monitoring.',
            'recommendations': [
                'Use mysqldump for small databases',
                'Consider MySQL Enterprise Backup for large databases',
                'Implement automated backup scripts with cron',
                'Monitor backup logs in /var/log/mysql/',
                'Test restore procedures regularly'
            ]
        },
        'postgresql': {
            'title': 'PostgreSQL Backup Monitoring',
            'description': 'PostgreSQL backup monitoring typically uses pg_dump, pg_basebackup, or continuous archiving with WAL files. This system focuses on performance monitoring.',
            'recommendations': [
                'Use pg_dump for logical backups',
                'Use pg_basebackup for physical backups',
                'Implement Point-in-Time Recovery (PITR)',
                'Monitor WAL archive status',
                'Test restore procedures regularly'
            ]
        },
        'mongodb': {
            'title': 'MongoDB Backup Monitoring', 
            'description': 'MongoDB backup monitoring uses mongodump, MongoDB Ops Manager, or MongoDB Atlas. This system focuses on performance monitoring.',
            'recommendations': [
                'Use mongodump for basic backups',
                'Consider MongoDB Ops Manager for enterprise',
                'Implement replica set for high availability',
                'Use sharding for large datasets',
                'Monitor oplog size and retention'
            ]
        }
    }
    
    return backup_info.get(db_type, {
        'title': f'{db_type.title()} Backup Monitoring',
        'description': f'{db_type.title()} backup monitoring is database-specific. This system focuses on performance monitoring.',
        'recommendations': [
            f'Implement {db_type}-specific backup procedures',
            'Test restore procedures regularly',
            'Monitor backup success/failure',
            'Maintain backup retention policies'
        ]
    })