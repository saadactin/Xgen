"""
Chart Data Service for storing minute-by-minute chart data for drill-down analysis
"""
import logging
from datetime import datetime, timedelta
from django.utils import timezone
from django.db import transaction
from .models import (
    DatabaseServer, ChartDataPoint, QuerySnapshot, MetricsSnapshot,
    SQLServerMetrics, DatabaseQuery
)
from .monitoring_service import DatabaseMonitoringService

logger = logging.getLogger(__name__)

class ChartDataService:
    """
    Service for storing and retrieving chart data for drill-down functionality
    """
    
    def __init__(self):
        self.monitoring_service = DatabaseMonitoringService()
    
    def round_to_minute(self, dt):
        """Round datetime to the nearest minute"""
        return dt.replace(second=0, microsecond=0)
    
    @transaction.atomic
    def store_chart_data_for_server(self, server_id):
        """
        Store all chart data for a server at the current minute
        """
        try:
            server = DatabaseServer.objects.get(id=server_id)
            current_time = timezone.now()
            minute_mark = self.round_to_minute(current_time)
            
            logger.info(f"📊 Storing chart data for server {server.name} at {minute_mark}")
            
            # Get current metrics
            metrics_data = self._collect_current_metrics(server)
            if not metrics_data:
                logger.warning(f"⚠️ No metrics data available for server {server.name}")
                return False
            
            # Store chart data points for each chart type
            self._store_performance_metrics(server, minute_mark, metrics_data)
            self._store_io_latency_data(server, minute_mark, metrics_data)
            self._store_memory_distribution_data(server, minute_mark, metrics_data)
            self._store_page_life_expectancy_data(server, minute_mark, metrics_data)
            
            # Store query snapshots
            self._store_query_snapshots(server, minute_mark)
            
            # Store complete metrics snapshot
            self._store_metrics_snapshot(server, minute_mark, metrics_data)
            
            logger.info(f"✅ Successfully stored chart data for {server.name}")
            return True
            
        except DatabaseServer.DoesNotExist:
            logger.error(f"❌ Server {server_id} not found")
            return False
        except Exception as e:
            logger.error(f"❌ Error storing chart data for server {server_id}: {e}")
            return False
    
    def _collect_current_metrics(self, server):
        """Collect current metrics for the server"""
        try:
            latest_metrics = SQLServerMetrics.objects.filter(
                server=server
            ).order_by('-timestamp').first()
            
            if not latest_metrics:
                return None
            
            return {
                'sql_metrics': latest_metrics,
                'timestamp': latest_metrics.timestamp
            }
        except Exception as e:
            logger.error(f"❌ Error collecting metrics for {server.name}: {e}")
            return None
    
    def _store_performance_metrics(self, server, minute_mark, metrics_data):
        """Store performance metrics chart data"""
        sql_metrics = metrics_data['sql_metrics']
        
        # CPU Usage
        ChartDataPoint.objects.create(
            server=server,
            chart_type='performance',
            chart_label='CPU Usage',
            value=sql_metrics.cpu_usage_percent,
            unit='%',
            minute_mark=minute_mark,
            metadata={
                'logical_processors': sql_metrics.logical_processors,
                'batch_requests_per_sec': sql_metrics.batch_requests_per_sec
            }
        )
        
        # Memory Usage Percentage
        memory_percent = (sql_metrics.memory_usage_mb / sql_metrics.total_memory_mb) * 100 if sql_metrics.total_memory_mb > 0 else 0
        ChartDataPoint.objects.create(
            server=server,
            chart_type='performance',
            chart_label='Memory Usage',
            value=memory_percent,
            unit='%',
            minute_mark=minute_mark,
            metadata={
                'memory_usage_mb': sql_metrics.memory_usage_mb,
                'total_memory_mb': sql_metrics.total_memory_mb
            }
        )
        
        # User Connections
        ChartDataPoint.objects.create(
            server=server,
            chart_type='performance',
            chart_label='User Connections',
            value=sql_metrics.user_connections,
            unit='connections',
            minute_mark=minute_mark,
            metadata={
                'max_connections': sql_metrics.max_connections,
                'blocked_processes': sql_metrics.blocked_processes
            }
        )
        
        # Buffer Cache Hit Ratio
        ChartDataPoint.objects.create(
            server=server,
            chart_type='performance',
            chart_label='Buffer Cache Hit Ratio',
            value=sql_metrics.buffer_cache_hit_ratio,
            unit='%',
            minute_mark=minute_mark,
            metadata={
                'page_life_expectancy': sql_metrics.page_life_expectancy
            }
        )
    
    def _store_io_latency_data(self, server, minute_mark, metrics_data):
        """Store I/O latency chart data"""
        sql_metrics = metrics_data['sql_metrics']
        
        # Read Latency
        ChartDataPoint.objects.create(
            server=server,
            chart_type='io_latency',
            chart_label='Average Read Latency',
            value=sql_metrics.avg_disk_read_ms,
            unit='ms',
            minute_mark=minute_mark,
            metadata={
                'page_reads_per_sec': sql_metrics.page_reads_per_sec
            }
        )
        
        # Write Latency
        ChartDataPoint.objects.create(
            server=server,
            chart_type='io_latency',
            chart_label='Average Write Latency',
            value=sql_metrics.avg_disk_write_ms,
            unit='ms',
            minute_mark=minute_mark,
            metadata={
                'page_writes_per_sec': sql_metrics.page_writes_per_sec,
                'log_flushes_per_sec': sql_metrics.log_flushes_per_sec
            }
        )
    
    def _store_memory_distribution_data(self, server, minute_mark, metrics_data):
        """Store memory distribution data"""
        sql_metrics = metrics_data['sql_metrics']
        
        # Buffer Pool (estimated)
        buffer_pool_mb = sql_metrics.memory_usage_mb * 0.7  # Rough estimate
        ChartDataPoint.objects.create(
            server=server,
            chart_type='memory_distribution',
            chart_label='Buffer Pool',
            value=buffer_pool_mb,
            unit='MB',
            minute_mark=minute_mark,
            metadata={
                'buffer_cache_hit_ratio': sql_metrics.buffer_cache_hit_ratio
            }
        )
        
        # Plan Cache (estimated)
        plan_cache_mb = sql_metrics.memory_usage_mb * 0.15
        ChartDataPoint.objects.create(
            server=server,
            chart_type='memory_distribution',
            chart_label='Plan Cache',
            value=plan_cache_mb,
            unit='MB',
            minute_mark=minute_mark
        )
        
        # Connection Memory (estimated)
        connection_memory_mb = sql_metrics.user_connections * 0.5
        ChartDataPoint.objects.create(
            server=server,
            chart_type='memory_distribution',
            chart_label='Connection Memory',
            value=connection_memory_mb,
            unit='MB',
            minute_mark=minute_mark,
            metadata={
                'user_connections': sql_metrics.user_connections
            }
        )
    
    def _store_page_life_expectancy_data(self, server, minute_mark, metrics_data):
        """Store page life expectancy data"""
        sql_metrics = metrics_data['sql_metrics']
        
        ChartDataPoint.objects.create(
            server=server,
            chart_type='page_life_expectancy',
            chart_label='Page Life Expectancy',
            value=sql_metrics.page_life_expectancy,
            unit='seconds',
            minute_mark=minute_mark,
            metadata={
                'buffer_cache_hit_ratio': sql_metrics.buffer_cache_hit_ratio,
                'page_reads_per_sec': sql_metrics.page_reads_per_sec,
                'page_writes_per_sec': sql_metrics.page_writes_per_sec
            }
        )
    
    def _store_query_snapshots(self, server, minute_mark):
        """Store current query snapshots"""
        try:
            # Get recent queries (last 5 minutes)
            recent_queries = DatabaseQuery.objects.filter(
                server=server,
                last_execution__gte=minute_mark - timedelta(minutes=5)
            ).order_by('-total_cpu_ms')[:20]
            
            for query in recent_queries:
                QuerySnapshot.objects.create(
                    server=server,
                    query_text=query.query_text,
                    query_hash=query.query_hash,
                    database_name=query.database.name if query.database else '',
                    execution_count=query.execution_count,
                    avg_duration_ms=query.avg_duration_ms,
                    max_duration_ms=query.max_duration_ms,
                    total_cpu_ms=query.total_cpu_ms,
                    total_physical_reads=0,  # Would need to be collected separately
                    total_logical_reads=query.total_reads,
                    total_logical_writes=query.total_writes,
                    username=query.username,
                    application_name=query.application_name,
                    host_name=query.host_name,
                    snapshot_time=minute_mark,
                    minute_mark=minute_mark
                )
        except Exception as e:
            logger.error(f"❌ Error storing query snapshots: {e}")
    
    def _store_metrics_snapshot(self, server, minute_mark, metrics_data):
        """Store complete metrics snapshot"""
        sql_metrics = metrics_data['sql_metrics']
        
        MetricsSnapshot.objects.create(
            server=server,
            cpu_usage_percent=sql_metrics.cpu_usage_percent,
            memory_usage_mb=sql_metrics.memory_usage_mb,
            memory_usage_percent=(sql_metrics.memory_usage_mb / sql_metrics.total_memory_mb) * 100 if sql_metrics.total_memory_mb > 0 else 0,
            user_connections=sql_metrics.user_connections,
            blocked_processes=sql_metrics.blocked_processes,
            page_reads_per_sec=sql_metrics.page_reads_per_sec,
            page_writes_per_sec=sql_metrics.page_writes_per_sec,
            avg_disk_read_ms=sql_metrics.avg_disk_read_ms,
            avg_disk_write_ms=sql_metrics.avg_disk_write_ms,
            buffer_cache_hit_ratio=sql_metrics.buffer_cache_hit_ratio,
            page_life_expectancy=sql_metrics.page_life_expectancy,
            buffer_pool_mb=sql_metrics.memory_usage_mb * 0.7,
            plan_cache_mb=sql_metrics.memory_usage_mb * 0.15,
            connection_memory_mb=sql_metrics.user_connections * 0.5,
            snapshot_time=minute_mark,
            minute_mark=minute_mark
        )
    
    def get_chart_data_for_timerange(self, server_id, chart_type, hours=24):
        """
        Get chart data points for a specific time range
        """
        try:
            server = DatabaseServer.objects.get(id=server_id)
            start_time = timezone.now() - timedelta(hours=hours)
            
            chart_points = ChartDataPoint.objects.filter(
                server=server,
                chart_type=chart_type,
                minute_mark__gte=start_time
            ).order_by('minute_mark')
            
            return chart_points
        except Exception as e:
            logger.error(f"❌ Error getting chart data: {e}")
            return []
    
    def get_drill_down_data(self, server_id, chart_type, minute_mark):
        """
        Get detailed drill-down data for a specific minute
        """
        try:
            server = DatabaseServer.objects.get(id=server_id)
            
            # Get chart data points for this minute
            chart_points = ChartDataPoint.objects.filter(
                server=server,
                chart_type=chart_type,
                minute_mark=minute_mark
            )
            
            # Get query snapshots for this minute
            query_snapshots = QuerySnapshot.objects.filter(
                server=server,
                minute_mark=minute_mark
            ).order_by('-total_cpu_ms')
            
            # Get metrics snapshot for this minute
            metrics_snapshot = MetricsSnapshot.objects.filter(
                server=server,
                minute_mark=minute_mark
            ).first()
            
            return {
                'chart_points': chart_points,
                'queries': query_snapshots,
                'metrics': metrics_snapshot,
                'minute_mark': minute_mark
            }
        except Exception as e:
            logger.error(f"❌ Error getting drill-down data: {e}")
            return None
    
    def cleanup_old_data(self, days_to_keep=7):
        """
        Clean up old chart data to prevent database bloat
        """
        try:
            cutoff_time = timezone.now() - timedelta(days=days_to_keep)
            
            # Delete old chart data points
            deleted_charts = ChartDataPoint.objects.filter(minute_mark__lt=cutoff_time).delete()
            
            # Delete old query snapshots
            deleted_queries = QuerySnapshot.objects.filter(minute_mark__lt=cutoff_time).delete()
            
            # Delete old metrics snapshots
            deleted_metrics = MetricsSnapshot.objects.filter(minute_mark__lt=cutoff_time).delete()
            
            logger.info(f"🧹 Cleaned up old data: {deleted_charts[0]} chart points, {deleted_queries[0]} query snapshots, {deleted_metrics[0]} metrics snapshots")
            
        except Exception as e:
            logger.error(f"❌ Error cleaning up old data: {e}") 