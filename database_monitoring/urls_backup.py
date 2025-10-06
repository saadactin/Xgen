from django.urls import path
from . import views
from .views import (
    dashboard_views, server_management_views, sqlserver_views, 
    database_views, drill_down_views, alert_views, historical_views,
    ml_views
)

app_name = 'database_monitoring'

urlpatterns = [
    # Dashboard and main views
    path('', dashboard_views.database_dashboard, name='dashboard'),
    path('dashboard/', dashboard_views.database_dashboard, name='dashboard'),
    path('dashboard-metrics-api/', dashboard_views.dashboard_metrics_api, name='dashboard_metrics_api'),
    path('collect-all-metrics-api/', dashboard_views.collect_all_metrics_api, name='collect_all_metrics_api'),
    
    # Historical dashboard
    path('historical/', historical_views.historical_dashboard, name='historical_dashboard'),
    path('historical/<uuid:server_id>/api/', historical_views.historical_metrics_api, name='historical_data_api'),
    
    # Server management
    path('servers/', dashboard_views.server_list, name='server_list'),
    path('servers/add/', server_management_views.add_database_server, name='add_server'),
    path('servers/<uuid:server_id>/edit/', server_management_views.edit_database_server, name='edit_server'),
    path('servers/<uuid:server_id>/delete/', server_management_views.delete_database_server, name='delete_server'),
    path('servers/<uuid:server_id>/test-connection/', server_management_views.test_server_connection, name='test_connection'),
    path('servers/test-connection-form/', server_management_views.test_connection_form, name='test_connection_form'),
    path('servers/<uuid:server_id>/collect-metrics/', sqlserver_views.collect_server_metrics, name='collect_server_metrics'),
    path('servers/<uuid:server_id>/refresh-databases/', server_management_views.refresh_database_list, name='refresh_databases'),

    # SQL Server specific monitoring
    path('sqlserver/<uuid:server_id>/', sqlserver_views.sqlserver_detail, name='sqlserver_detail'),
    path('sqlserver/<uuid:server_id>/metrics/', sqlserver_views.sqlserver_metrics_api, name='sqlserver_metrics_api'),
    path('sqlserver/<uuid:server_id>/disk-space/', sqlserver_views.get_disk_space_data, name='get_disk_space_data'),

    # Database-specific monitoring views
    path('database/<uuid:database_id>/', database_views.database_detail_dashboard, name='database_detail'),
    path('database/<uuid:database_id>/metrics/', database_views.database_metrics_api, name='database_metrics_api'),
    path('database/<uuid:database_id>/metrics-bg/', database_views.database_metrics_api_background, name='database_metrics_api_background'),
    path('database/<uuid:database_id>/collect-metrics/', database_views.collect_database_metrics, name='collect_database_metrics'),
    # Background collection endpoint (no authentication required)
    path('database/<uuid:database_id>/collect-metrics-bg/', database_views.collect_database_metrics_background, name='collect_database_metrics_background'),

    # Performance drill-down
    path('performance-drill-down/<uuid:server_id>/', drill_down_views.performance_drill_down, name='performance_drill_down'),
    path('api/drill-down/<uuid:server_id>/', drill_down_views.real_time_drill_down_api, name='drill_down_api'),
    
    # Debug endpoint
    path('debug/server-queries/<uuid:server_id>/', drill_down_views.debug_server_queries, name='debug_server_queries'),

    # Alert management
    path('alerts/', alert_views.database_alerts, name='alert_list'),
    path('alerts/create/', alert_views.database_alerts, name='create_alert'),
    path('alerts/<int:alert_id>/acknowledge/', alert_views.acknowledge_alert, name='acknowledge_alert'),
    
    # ML Features
    path('ml/', ml_views.ml_insights_dashboard, name='ml_insights_dashboard'),
    path('ml/<uuid:server_id>/', ml_views.ml_dashboard, name='ml_dashboard'),
    path('ml/<uuid:server_id>/business-metrics/', ml_views.business_metrics_api, name='business_metrics_api'),
    path('ml/<uuid:server_id>/forecast/', ml_views.performance_forecast_api, name='performance_forecast_api'),
    path('ml/<uuid:server_id>/anomalies/', ml_views.anomaly_detection_api, name='anomaly_detection_api'),
    path('ml/<uuid:server_id>/query-prediction/', ml_views.query_performance_prediction_api, name='query_performance_prediction_api'),
    path('ml/<uuid:server_id>/query-analysis/', ml_views.query_analysis_api, name='query_analysis_api'),
    path('ml/<uuid:server_id>/capacity-planning/', ml_views.capacity_planning_api, name='capacity_planning_api'),
    path('ml/<uuid:server_id>/train-models/', ml_views.train_ml_models_api, name='train_ml_models_api'),
    path('ml/<uuid:server_id>/model-status/', ml_views.ml_model_status_api, name='ml_model_status_api'),
] 