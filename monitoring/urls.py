from django.urls import path
from . import views

urlpatterns = [
    path('', views.login_view, name='login'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('dashboard/', views.dashboard_view, name='dashboard'),
    path('users/', views.user_management_view, name='user_management'),
    path('users/edit/<int:user_id>/', views.edit_user_view, name='edit_user'),
    path('users/toggle-status/<int:user_id>/', views.toggle_user_status, name='toggle_user_status'),
    path('users/change-role/<int:user_id>/', views.change_user_role, name='change_user_role'),
    path('users/bulk-action/', views.bulk_user_action, name='bulk_user_action'),
    path('activity/', views.user_activity_view, name='user_activity'),
    path('alerts/', views.alerts_view, name='alerts'),
    path('alerts/acknowledge/<int:alert_id>/', views.acknowledge_alert, name='acknowledge_alert'),
    path('alerts/api/', views.alerts_api, name='alerts_api'),
    path('system-monitoring/', views.system_monitoring_view, name='system_monitoring'),
    path('api/system-metrics/', views.system_metrics_api, name='system_metrics_api'),
] 