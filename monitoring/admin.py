from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.utils import timezone
from .models import User, SystemMetrics, Alert, UserActivity

@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ('username', 'email', 'role', 'department', 'is_active', 'last_login', 'created_at')
    list_filter = ('role', 'is_active', 'is_staff', 'department', 'created_at')
    search_fields = ('username', 'email', 'first_name', 'last_name')
    ordering = ('-created_at',)
    
    fieldsets = BaseUserAdmin.fieldsets + (
        ('Additional Info', {
            'fields': ('role', 'department', 'phone_number', 'profile_picture', 'is_active_session', 'last_activity')
        }),
    )
    
    add_fieldsets = BaseUserAdmin.add_fieldsets + (
        ('Additional Info', {
            'fields': ('role', 'department', 'phone_number', 'email')
        }),
    )

@admin.register(SystemMetrics)
class SystemMetricsAdmin(admin.ModelAdmin):
    list_display = ('server_name', 'cpu_usage', 'memory_usage', 'disk_usage', 'timestamp', 'is_active')
    list_filter = ('server_name', 'is_active', 'timestamp')
    search_fields = ('server_name',)
    ordering = ('-timestamp',)
    readonly_fields = ('timestamp',)

@admin.register(Alert)
class AlertAdmin(admin.ModelAdmin):
    list_display = ('title', 'level', 'server_name', 'is_acknowledged', 'acknowledged_by', 'created_at')
    list_filter = ('level', 'is_acknowledged', 'server_name', 'created_at')
    search_fields = ('title', 'message', 'server_name')
    ordering = ('-created_at',)
    readonly_fields = ('created_at', 'acknowledged_at')
    
    def save_model(self, request, obj, form, change):
        if obj.is_acknowledged and not obj.acknowledged_by:
            obj.acknowledged_by = request.user
            obj.acknowledged_at = timezone.now()
        super().save_model(request, obj, form, change)

@admin.register(UserActivity)
class UserActivityAdmin(admin.ModelAdmin):
    list_display = ('user', 'action', 'ip_address', 'timestamp')
    list_filter = ('user', 'timestamp')
    search_fields = ('user__username', 'action', 'ip_address')
    ordering = ('-timestamp',)
    readonly_fields = ('timestamp',)
