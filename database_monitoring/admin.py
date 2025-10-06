from django.contrib import admin
from .models import BackupThresholdConfig


@admin.register(BackupThresholdConfig)
class BackupThresholdConfigAdmin(admin.ModelAdmin):
    """Admin interface for backup threshold configuration"""
    list_display = [
        'full_backup_warning_threshold', 'full_backup_critical_threshold',
        'log_backup_warning_threshold', 'log_backup_critical_threshold',
        'simple_backup_warning_threshold', 'simple_backup_critical_threshold',
        'created_at', 'updated_at'
    ]
    
    fieldsets = (
        ('Full Backup Thresholds', {
            'fields': ('full_backup_warning_threshold', 'full_backup_critical_threshold'),
            'description': 'Configure thresholds for full database backups (in days)'
        }),
        ('Log Backup Thresholds', {
            'fields': ('log_backup_warning_threshold', 'log_backup_critical_threshold'),
            'description': 'Configure thresholds for transaction log backups (in hours)'
        }),
        ('Differential Backup Thresholds', {
            'fields': ('diff_backup_warning_threshold', 'diff_backup_critical_threshold'),
            'description': 'Configure thresholds for differential backups (in days)'
        }),
        ('SIMPLE Recovery Model', {
            'fields': ('simple_backup_warning_threshold', 'simple_backup_critical_threshold'),
            'description': 'Configure thresholds for databases with SIMPLE recovery model (in days)'
        }),
        ('New Database Settings', {
            'fields': ('new_database_threshold',),
            'description': 'Grace period for newly created databases (in hours)'
        }),
    )
    
    readonly_fields = ('created_at', 'updated_at')
    
    def has_add_permission(self, request):
        """Only allow one configuration instance"""
        return not BackupThresholdConfig.objects.exists()
    
    def has_delete_permission(self, request, obj=None):
        """Prevent deletion of configuration"""
        return False
