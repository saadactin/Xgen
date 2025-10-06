from django.urls import path
from . import views
from .views import (
    dashboard_views, server_management_views, sqlserver_views, 
    database_views, drill_down_views, alert_views, historical_views,
    ml_views, erp_views, monitoring_charts_views, detailed_instance_views,
    sql_hash_analysis_views, multi_database_views
)

app_name = 'database_monitoring'

urlpatterns = [
    # Dashboard and main views
    path('', dashboard_views.database_dashboard, name='dashboard'),
    path('dashboard/', dashboard_views.database_dashboard, name='dashboard'),
    path('dashboard-metrics-api/', database_views.dashboard_metrics_api, name='dashboard_metrics_api'),
    path('collect-all-metrics-api/', dashboard_views.collect_all_metrics_api, name='collect_all_metrics_api'),
    
    # Historical dashboard
    path('historical/', historical_views.historical_dashboard, name='historical_dashboard'),
    path('historical/api/', historical_views.historical_dashboard_api, name='historical_dashboard_api'),
    path('historical/<uuid:server_id>/', historical_views.server_historical_detail, name='server_historical_detail'),
    path('historical/<uuid:server_id>/dashboard/', historical_views.server_historical_dashboard, name='server_historical_dashboard'),
    path('historical/<uuid:server_id>/api/', historical_views.historical_metrics_api, name='historical_metrics_api'),
    path('historical/<uuid:server_id>/dashboard-api/', historical_views.server_historical_dashboard_api, name='server_historical_dashboard_api'),
    path('historical/<uuid:server_id>/export/', historical_views.export_historical_data, name='export_historical_data'),
    
    # Disk Space Historical
    path('disk-space/<uuid:server_id>/historical/', dashboard_views.disk_space_historical, name='disk_space_historical'),
    path('disk-space/<uuid:server_id>/historical/api/', dashboard_views.disk_space_historical_api, name='disk_space_historical_api'),
    
    # Server management
    path('servers/', dashboard_views.server_list, name='server_list'),
    path('servers/add/', server_management_views.add_database_server, name='add_server'),
    path('servers/<uuid:server_id>/edit/', server_management_views.edit_database_server, name='edit_server'),
    path('servers/<uuid:server_id>/delete/', server_management_views.delete_database_server, name='delete_server'),
    path('servers/<uuid:server_id>/test-connection/', server_management_views.test_server_connection, name='test_connection'),
    path('servers/test-connection-form/', server_management_views.test_connection_form, name='test_connection_form'),
    path('servers/database-type-ports/', server_management_views.get_database_type_ports, name='database_type_ports'),
    path('servers/search/', server_management_views.server_search_api, name='server_search_api'),
    path('servers/<uuid:server_id>/collect-metrics/', sqlserver_views.collect_server_metrics, name='collect_server_metrics'),
    path('servers/<uuid:server_id>/refresh-databases/', server_management_views.refresh_database_list, name='refresh_databases'),

    # SQL Server specific monitoring
    path('sqlserver/<uuid:server_id>/', sqlserver_views.sqlserver_detail, name='sqlserver_detail'),
    path('detailed-instance/<uuid:server_id>/', multi_database_views.multi_database_detailed_view, name='detailed_instance'),
    
    # SQL Hash Analysis URLs
    path('sql-hash-analysis/<uuid:server_id>/<str:sql_hash>/', sql_hash_analysis_views.sql_hash_analysis_view, name='sql_hash_analysis'),
    path('sql-hash-analysis/<uuid:server_id>/<str:sql_hash>/<str:period>/', sql_hash_analysis_views.sql_hash_analysis_view, name='sql_hash_analysis_with_period'),
    
    # SQL Hash Drill-Down URLs
    path('sql-hash-drill-down/<uuid:server_id>/<str:sql_hash>/', detailed_instance_views.sql_hash_drill_down_view, name='sql_hash_drill_down'),
    
    # SQL Hash Analysis API endpoints
    path('api/sql-hash/<uuid:server_id>/<str:sql_hash>/<str:period>/wait-stats/', sql_hash_analysis_views.sql_hash_wait_stats_api, name='sql_hash_wait_stats_api_with_period'),
    path('api/sql-hash/<uuid:server_id>/<str:sql_hash>/wait-stats/', sql_hash_analysis_views.sql_hash_wait_stats_api, name='sql_hash_wait_stats_api'),
    path('api/sql-hash/<uuid:server_id>/<str:sql_hash>/query-advisor/', sql_hash_analysis_views.sql_hash_query_advisor_api, name='sql_hash_query_advisor_api'),
    path('api/sql-hash/<uuid:server_id>/<str:sql_hash>/table-tuning/', sql_hash_analysis_views.sql_hash_table_tuning_api, name='sql_hash_table_tuning_api'),
    path('api/sql-hash/<uuid:server_id>/<str:sql_hash>/statistics/', sql_hash_analysis_views.sql_hash_statistics_api, name='sql_hash_statistics_api'),
    path('api/sql-hash/<uuid:server_id>/<str:sql_hash>/blocking/', sql_hash_analysis_views.sql_hash_blocking_api, name='sql_hash_blocking_api'),
    path('api/sql-hash/<uuid:server_id>/<str:sql_hash>/plan/', sql_hash_analysis_views.sql_hash_plan_api, name='sql_hash_plan_api'),
    path('api/sql-hash/<uuid:server_id>/<str:sql_hash>/text/', sql_hash_analysis_views.sql_hash_text_api, name='sql_hash_text_api'),
    
    # Detailed Instance Tab APIs
    path('sql-tab-data/<uuid:server_id>/', detailed_instance_views.sql_tab_data, name='sql_tab_data'),
    path('wait-tab-data/<uuid:server_id>/', detailed_instance_views.wait_tab_data, name='wait_tab_data'),
    path('wait-stats-detailed/<uuid:server_id>/', detailed_instance_views.wait_stats_detailed, name='wait_stats_detailed'),
    path('wait-stats-time-series/<uuid:server_id>/', detailed_instance_views.wait_stats_time_series, name='wait_stats_time_series'),
    path('manual-collect-wait-stats/<uuid:server_id>/', detailed_instance_views.manual_collect_wait_stats, name='manual_collect_wait_stats'),
    path('average-wait-tab-data/<uuid:server_id>/', detailed_instance_views.average_wait_tab_data, name='average_wait_tab_data'),
    path('average-wait-distribution-data/<uuid:server_id>/', detailed_instance_views.average_wait_distribution_data, name='average_wait_distribution_data'),
    path('average-wait-distribution-chart-data/<uuid:server_id>/', detailed_instance_views.average_wait_distribution_chart_data, name='average_wait_distribution_chart_data'),
    path('average-wait-time-series-simple/<uuid:server_id>/', detailed_instance_views.average_wait_time_series_with_simple_query, name='average_wait_time_series_simple'),
    path('average-wait-time-series-data/<uuid:server_id>/', detailed_instance_views.average_wait_time_series_data, name='average_wait_time_series_data'),
    path('program-time-series-data/<uuid:server_id>/', detailed_instance_views.program_time_series_data, name='program_time_series_data'),
    path('user-wait-time-series-data/<uuid:server_id>/', detailed_instance_views.user_wait_time_series_data, name='user_wait_time_series_data'),
    path('user-wait-stats-chart-data/<uuid:server_id>/', detailed_instance_views.user_wait_stats_chart_data, name='user_wait_stats_chart_data'),
    path('program-tab-data/<uuid:server_id>/', detailed_instance_views.program_tab_data, name='program_tab_data'),
    path('databases-tab-data/<uuid:server_id>/', detailed_instance_views.databases_tab_data, name='databases_tab_data'),
    path('machines-tab-data/<uuid:server_id>/', detailed_instance_views.machines_tab_data, name='machines_tab_data'),
    path('db-users-tab-data/<uuid:server_id>/', detailed_instance_views.db_users_tab_data, name='db_users_tab_data'),
    path('files-tab-data/<uuid:server_id>/', detailed_instance_views.files_tab_data, name='files_tab_data'),
    path('drives-tab-data/<uuid:server_id>/', detailed_instance_views.drives_tab_data, name='drives_tab_data'),
    path('drive-io-time-series-data/<uuid:server_id>/', detailed_instance_views.drive_io_time_series_data, name='drive_io_time_series_data'),
    path('plan-tab-data/<uuid:server_id>/', detailed_instance_views.plan_tab_data, name='plan_tab_data'),
    path('top-sql-statements-data/<uuid:server_id>/', detailed_instance_views.top_sql_statements_data, name='top_sql_statements_data'),
    path('sqlserver/<uuid:server_id>/metrics/', sqlserver_views.sqlserver_metrics_api, name='sqlserver_metrics_api'),
    path('sqlserver/<uuid:server_id>/disk-space/', sqlserver_views.get_disk_space_data, name='get_disk_space_data'),
    path('sqlserver/<uuid:server_id>/read-write-latency/', sqlserver_views.get_read_write_latency_data, name='get_read_write_latency_data'),
    path('sqlserver/<uuid:server_id>/read-write-latency-historical/', sqlserver_views.get_read_write_latency_historical_data, name='get_read_write_latency_historical_data'),
    path('sqlserver/<uuid:server_id>/latency-historical/', sqlserver_views.latency_historical_dashboard, name='latency_historical_dashboard'),
    path('sqlserver/<uuid:server_id>/database-growth/', database_views.database_growth_history_api, name='database_growth_history_api'),
    path('sqlserver/<uuid:server_id>/deadlock-monitoring/', sqlserver_views.server_deadlock_monitoring_api, name='server_deadlock_monitoring_api'),
    path('sqlserver/<uuid:server_id>/blocking-info/', sqlserver_views.server_blocking_info_api, name='server_blocking_info_api'),
    path('sqlserver/<uuid:server_id>/network-io-wait-stats/', sqlserver_views.network_io_wait_stats_api, name='network_io_wait_stats_api'),
    path('sqlserver/<uuid:server_id>/database-memory/', sqlserver_views.database_memory_api, name='database_memory_api'),
    path('sqlserver/<uuid:server_id>/connection-counts/', sqlserver_views.connection_counts_api, name='connection_counts_api'),

    # Monitoring Charts APIs
    path('sqlserver/<uuid:server_id>/backup-monitoring/', monitoring_charts_views.backup_monitoring_api, name='backup_monitoring_api'),
    path('server/<uuid:server_id>/backup-status/', multi_database_views.database_backup_status_api, name='database_backup_status_api'),
    path('sqlserver/<uuid:server_id>/active-backup-jobs/', monitoring_charts_views.active_backup_jobs_api, name='active_backup_jobs_api'),
    path('sqlserver/<uuid:server_id>/detailed-backup-status/', monitoring_charts_views.detailed_backup_status_api, name='detailed_backup_status_api'),
    path('sqlserver/<uuid:server_id>/connection-monitoring/', monitoring_charts_views.connection_monitoring_api, name='connection_monitoring_api'),
    
    # New Connection Data APIs - Direct from Database Tables
    path('sqlserver/<uuid:server_id>/connected-devices/', monitoring_charts_views.connected_devices_api, name='connected_devices_api'),
    path('sqlserver/<uuid:server_id>/connected-users/', monitoring_charts_views.connected_users_api, name='connected_users_api'),
    path('sqlserver/<uuid:server_id>/user-sessions/', monitoring_charts_views.user_sessions_api, name='user_sessions_api'),
    path('sqlserver/<uuid:server_id>/system-sessions/', monitoring_charts_views.system_sessions_api, name='system_sessions_api'),
    
    path('sqlserver/<uuid:server_id>/cpu-monitoring/', monitoring_charts_views.cpu_monitoring_api, name='cpu_monitoring_api'),
    path('sqlserver/<uuid:server_id>/top-processes/', monitoring_charts_views.top_processes_api, name='top_processes_api'),
    path('sqlserver/<uuid:server_id>/cpu-spike-analysis/', monitoring_charts_views.cpu_spike_analysis_api, name='cpu_spike_analysis_api'),
    path('sqlserver/<uuid:server_id>/disk-monitoring/', monitoring_charts_views.disk_monitoring_api, name='disk_monitoring_api'),
    path('sqlserver/<uuid:server_id>/buffer-cache-metrics/', monitoring_charts_views.buffer_cache_metrics_api, name='buffer_cache_metrics_api'),
    path('sqlserver/<uuid:server_id>/log-activity-metrics/', monitoring_charts_views.log_activity_metrics_api, name='log_activity_metrics_api'),
    path('sqlserver/<uuid:server_id>/page-reads-metrics/', monitoring_charts_views.page_reads_metrics_api, name='page_reads_metrics_api'),
    path('sqlserver/<uuid:server_id>/os-memory-utilization/', monitoring_charts_views.os_memory_utilization_api, name='os_memory_utilization_api'),
    path('sqlserver/<uuid:server_id>/memory-consumption-details/', monitoring_charts_views.memory_consumption_details_api, name='memory_consumption_details_api'),
    path('sqlserver/<uuid:server_id>/page-life-expectancy/', monitoring_charts_views.page_life_expectancy_api, name='page_life_expectancy_api'),
    path('sqlserver/<uuid:server_id>/plan-cache-size/', monitoring_charts_views.plan_cache_size_api, name='plan_cache_size_api'),
    path('sqlserver/<uuid:server_id>/sql-compilations/', monitoring_charts_views.sql_compilations_api, name='sql_compilations_api'),
    path('sqlserver/<uuid:server_id>/sql-recompilations/', monitoring_charts_views.sql_recompilations_api, name='sql_recompilations_api'),
    path('sqlserver/<uuid:server_id>/total-instance-wait-time/', monitoring_charts_views.total_instance_wait_time_api, name='total_instance_wait_time_api'),
    path('sqlserver/<uuid:server_id>/sampled-wait-time/', monitoring_charts_views.sampled_wait_time_api, name='sampled_wait_time_api'),
    path('sqlserver/<uuid:server_id>/tab-alert-status/', monitoring_charts_views.tab_alert_status_api, name='tab_alert_status_api'),
    
    # Backup threshold configuration APIs
    path('backup-thresholds/', monitoring_charts_views.backup_thresholds_api, name='backup_thresholds_api'),
    path('backup-thresholds/update/', monitoring_charts_views.update_backup_thresholds_api, name='update_backup_thresholds_api'),
    path('server/<uuid:server_id>/connection-thresholds/', monitoring_charts_views.get_connection_thresholds, name='get_connection_thresholds'),
    path('server/<uuid:server_id>/connection-thresholds/save/', monitoring_charts_views.save_connection_thresholds, name='save_connection_thresholds'),
    
    # Execute query API
    path('sqlserver/<uuid:server_id>/execute-query/', monitoring_charts_views.execute_query_api, name='execute_query_api'),

    # Database-specific monitoring views
    path('database/<uuid:database_id>/', database_views.database_detail_dashboard, name='database_detail'),
    path('database/<uuid:database_id>/metrics/', database_views.database_metrics_api, name='database_metrics_api'),
    path('database/<uuid:database_id>/metrics-bg/', database_views.database_metrics_api_background, name='database_metrics_api_background'),
    path('database/<uuid:database_id>/collect-metrics/', database_views.collect_database_metrics, name='collect_database_metrics'),
    # Background collection endpoint (no authentication required)
    path('database/<uuid:database_id>/collect-metrics-bg/', database_views.collect_database_metrics_background, name='collect_database_metrics_background'),
    
    # New enhanced database monitoring charts
    path('database/<uuid:database_id>/disk-io-usage/', database_views.disk_io_usage_api, name='disk_io_usage_api'),
    path('database/<uuid:database_id>/query-store-wait-stats/', database_views.query_store_wait_stats_api, name='query_store_wait_stats_api'),
    path('database/<uuid:database_id>/wait-stats-with-category/', database_views.wait_stats_with_category_api, name='wait_stats_with_category_api'),
    path('database/<uuid:database_id>/index-fragmentation/', database_views.index_fragmentation_api, name='index_fragmentation_api'),
    path('database/<uuid:database_id>/disk-space/', database_views.disk_space_api, name='disk_space_api'),
    path('database/<uuid:database_id>/deadlock-monitoring/', database_views.deadlock_monitoring_api, name='deadlock_monitoring_api'),
    path('database/<uuid:database_id>/file-sizes/', database_views.database_file_sizes_api, name='database_file_sizes_api'),
    path('database/<uuid:database_id>/file-sizes-bg/', database_views.database_file_sizes_api_background, name='database_file_sizes_api_background'),
    path('database/<uuid:database_id>/stale-stats/', database_views.stale_stats_api, name='stale_stats_api'),
    path('database/<uuid:database_id>/execution-trend/', database_views.execution_trend_api, name='execution_trend_api'),
    path('database/<uuid:database_id>/parameter-sniffing/', database_views.parameter_sniffing_api, name='parameter_sniffing_api'),
    path('database/<uuid:database_id>/plan-change/', database_views.plan_change_api, name='plan_change_api'),
    path('database/<uuid:database_id>/trivial-plan/', database_views.trivial_plan_api, name='trivial_plan_api'),

    # Performance drill-down
    path('performance-drill-down/<uuid:server_id>/', drill_down_views.performance_drill_down, name='performance_drill_down'),
    path('api/drill-down/<uuid:server_id>/', drill_down_views.real_time_drill_down_api, name='drill_down_api'),
    
    # Debug endpoints
    path('debug/server-queries/<uuid:server_id>/', drill_down_views.debug_server_queries, name='debug_server_queries'),
    path('debug/cpu-metrics/<uuid:server_id>/', drill_down_views.debug_cpu_metrics, name='debug_cpu_metrics'),
    path('debug_server_json/<uuid:server_id>/', historical_views.debug_server_json, name='debug_server_json'),
    path('debug_metrics_json/<uuid:server_id>/', historical_views.debug_metrics_json, name='debug_metrics_json'),
    path('debug_template_json/<uuid:server_id>/', historical_views.debug_template_json, name='debug_template_json'),

    # Alert management
    path('alerts/', alert_views.database_alerts, name='alert_list'),
    path('alerts/api/', alert_views.live_alerts_api, name='live_alerts_api'),
    path('alerts/create/', alert_views.database_alerts, name='create_alert'),
    path('alerts/clear-all/', alert_views.clear_all_alerts, name='clear_all_alerts'),
    path('alerts/<uuid:alert_id>/acknowledge/', alert_views.acknowledge_alert, name='acknowledge_alert'),
    path('alerts/<uuid:alert_id>/resolve/', alert_views.resolve_alert, name='resolve_alert'),
    
    # ML Features
    path('ml/', ml_views.ml_insights_dashboard, name='ml_insights_dashboard'),
    path('ml/<uuid:server_id>/', ml_views.ml_dashboard, name='ml_dashboard'),

    path('ml/<uuid:server_id>/business-metrics/', ml_views.business_metrics_api, name='business_metrics_api'),
    path('ml/<uuid:server_id>/technical-metrics/', ml_views.technical_metrics_api, name='technical_metrics_api'),
    path('ml/<uuid:server_id>/forecast/', ml_views.performance_forecast_api, name='performance_forecast_api'),
    path('ml/<uuid:server_id>/performance-forecast/', ml_views.performance_forecast_api, name='performance_forecast_api_alt'),
    path('ml/<uuid:server_id>/anomalies/', ml_views.anomaly_detection_api, name='anomaly_detection_api'),
    path('ml/<uuid:server_id>/anomaly-detection/', ml_views.anomaly_detection_api, name='anomaly_detection_api_alt'),
    path('ml/<uuid:server_id>/query-prediction/', ml_views.query_performance_prediction_api, name='query_performance_prediction_api'),
    path('ml/<uuid:server_id>/query-analysis/', ml_views.query_analysis_api, name='query_analysis_api'),
    path('ml/<uuid:server_id>/capacity-planning/', ml_views.capacity_planning_api, name='capacity_planning_api'),
    path('ml/<uuid:server_id>/train-models/', ml_views.train_ml_models_api, name='train_ml_models_api'),
    path('ml/<uuid:server_id>/model-validation/', ml_views.model_validation_api, name='model_validation_api'),
    path('ml/<uuid:server_id>/actual-vs-predicted/', ml_views.actual_vs_predicted_api, name='actual_vs_predicted_api'),
    path('ml/<uuid:server_id>/future-predictions/', ml_views.comprehensive_future_predictions_api, name='comprehensive_future_predictions_api'),
    path('ml/<uuid:server_id>/model-performance/', ml_views.model_performance_api, name='model_performance_api'),
    path('ml/<uuid:server_id>/model-status/', ml_views.ml_model_status_api, name='model_status_api'),
    path('ml/<uuid:server_id>/clear-cache/', ml_views.clear_model_cache_api, name='clear_model_cache_api'),
    path('ml/<uuid:server_id>/export-metrics/', ml_views.export_model_metrics_api, name='export_model_metrics_api'),
    
    # Advanced AI Endpoints
    path('ml/<uuid:server_id>/advanced-predictions/', ml_views.advanced_predictions_api, name='advanced_predictions_api'),
    path('ml/<uuid:server_id>/train-advanced-models/', ml_views.train_advanced_models_api, name='train_advanced_models_api'),
    path('ml/<uuid:server_id>/ai-insights/', ml_views.ai_insights_api, name='ai_insights_api'),
    path('ml/<uuid:server_id>/enhanced-future-predictions/', ml_views.enhanced_future_predictions_api, name='enhanced_future_predictions_api'),
    path('ml/<uuid:server_id>/peak-analysis/', ml_views.peak_analysis_api, name='peak_analysis_api'),
    
    # Database Performance ML Predictions
    path('ml/<uuid:server_id>/io-performance-predictions/', ml_views.io_performance_predictions_api, name='io_performance_predictions_api'),
    path('ml/<uuid:server_id>/memory-performance-predictions/', ml_views.memory_performance_predictions_api, name='memory_performance_predictions_api'),
    path('ml/<uuid:server_id>/database-performance-alerts/', ml_views.database_performance_alerts_api, name='database_performance_alerts_api'),
    
    # New Trend Analysis APIs
    path('ml/<uuid:server_id>/session-connection-forecast/', ml_views.session_connection_forecast_api, name='session_connection_forecast_api'),
    path('ml/<uuid:server_id>/database-growth-trends/', ml_views.database_growth_trends_api, name='database_growth_trends_api'),
    
    # ML-Based Recommendations APIs
    path('ml/<uuid:server_id>/query-optimization-suggestions/', ml_views.query_optimization_suggestions_api, name='query_optimization_suggestions_api'),
    path('ml/<uuid:server_id>/index-usage-patterns/', ml_views.index_usage_patterns_api, name='index_usage_patterns_api'),
    path('ml/<uuid:server_id>/auto-tuning-suggestions/', ml_views.auto_tuning_suggestions_api, name='auto_tuning_suggestions_api'),
    path('ml/<uuid:server_id>/algorithm-analysis/', ml_views.algorithm_analysis_api, name='algorithm_analysis_api'),
    
    # ERP Monitoring
    path('erp/', erp_views.erp_monitoring_dashboard, name='erp_monitoring_dashboard'),
    path('erp/locations/', erp_views.location_management, name='location_management'),
    path('erp/targets/', erp_views.target_management, name='target_management'),
    path('erp/baselines/', erp_views.baseline_management, name='baseline_management'),
    
    # ERP API Endpoints
    path('api/erp/heartbeat/', erp_views.agent_heartbeat_api, name='agent_heartbeat_api'),
    path('api/erp/performance/', erp_views.performance_data_api, name='performance_data_api'),
    path('api/erp/dashboard/', erp_views.dashboard_api, name='erp_dashboard_api'),
    path('api/erp/performance-history/', erp_views.performance_history_api, name='performance_history_api'),
    path('api/erp/targets/', erp_views.targets_list_api, name='targets_list_api'),
    path('api/erp/test-target/', erp_views.test_target_api, name='test_target_api'),
    path('api/erp/targets/create/', erp_views.create_target_api, name='create_target_api'),
    path('api/erp/alerts/<uuid:alert_id>/acknowledge/', erp_views.acknowledge_alert_api, name='acknowledge_url_alert'),
    path('api/erp/alerts/<uuid:alert_id>/resolve/', erp_views.resolve_alert_api, name='resolve_url_alert'),
    path('interval-details/<uuid:server_id>/', detailed_instance_views.interval_details_api, name='interval_details_api'),
    
    # Live SQL Hash Monitoring
    path('live-sql-hash-data/<uuid:server_id>/', detailed_instance_views.live_sql_hash_data_api, name='live_sql_hash_data_api'),
    path('sql-hash-details/<uuid:server_id>/<str:sql_hash>/', detailed_instance_views.sql_hash_details_api, name='sql_hash_details_api'),
    path('sql-hash-available/<uuid:server_id>/', detailed_instance_views.sql_hash_available_api, name='sql_hash_available_api'),
    path('sql-hash-historical/<uuid:server_id>/', detailed_instance_views.sql_hash_historical_data_api, name='sql_hash_historical_data_api'),
    path('sql-hash-at-time/<uuid:server_id>/', detailed_instance_views.sql_hash_at_time_api, name='sql_hash_at_time_api'),
    
    # Query Detail Pages for ML Recommendations
    path('queries/<int:query_id>/', detailed_instance_views.query_detail_view, name='query_detail'),
    path('hash-details/<str:sql_hash>/', detailed_instance_views.hash_detail_view, name='hash_detail'),
    path('sql-hash/<str:sql_hash>/', detailed_instance_views.sql_hash_detail_view, name='sql_hash_detail'),
] 