# Chart APIs - DISABLED

## URLs to Comment Out (database_monitoring/urls.py):

Comment out these lines:
- path('sqlserver/<uuid:server_id>/connection-monitoring/', monitoring_charts_views.connection_monitoring_api, name='connection_monitoring_api'),
- path('sqlserver/<uuid:server_id>/cpu-monitoring/', monitoring_charts_views.cpu_monitoring_api, name='cpu_monitoring_api'),
- path('sqlserver/<uuid:server_id>/disk-monitoring/', monitoring_charts_views.disk_monitoring_api, name='disk_monitoring_api'),
- path('sqlserver/<uuid:server_id>/buffer-cache-metrics/', monitoring_charts_views.buffer_cache_metrics_api, name='buffer_cache_metrics_api'),
- path('sqlserver/<uuid:server_id>/log-activity-metrics/', monitoring_charts_views.log_activity_metrics_api, name='log_activity_metrics_api'),
- path('sqlserver/<uuid:server_id>/page-reads-metrics/', monitoring_charts_views.page_reads_metrics_api, name='page_reads_metrics_api'),
- path('sqlserver/<uuid:server_id>/os-memory-utilization/', monitoring_charts_views.os_memory_utilization_api, name='os_memory_utilization_api'),
- path('sqlserver/<uuid:server_id>/page-life-expectancy/', monitoring_charts_views.page_life_expectancy_api, name='page_life_expectancy_api'),
- path('sqlserver/<uuid:server_id>/plan-cache-size/', monitoring_charts_views.plan_cache_size_api, name='plan_cache_size_api'),
- path('sqlserver/<uuid:server_id>/sql-compilations/', monitoring_charts_views.sql_compilations_api, name='sql_compilations_api'),
- path('sqlserver/<uuid:server_id>/sql-recompilations/', monitoring_charts_views.sql_recompilations_api, name='sql_recompilations_api'),
- path('sqlserver/<uuid:server_id>/total-instance-wait-time/', monitoring_charts_views.total_instance_wait_time_api, name='total_instance_wait_time_api'),
- path('sqlserver/<uuid:server_id>/sampled-wait-time/', monitoring_charts_views.sampled_wait_time_api, name='sampled_wait_time_api'),

## Status:
- All chart data removed from database
- APIs need to be disabled
- Frontend needs to be updated
- Collection logic needs to be disabled
