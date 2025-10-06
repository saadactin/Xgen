from django.db import models
from django.contrib.auth import get_user_model
from django.utils import timezone
import uuid
from django.contrib.postgres.fields import JSONField
from django.core.exceptions import ValidationError

User = get_user_model()

class DatabaseType(models.Model):
    """
    Defines supported database types for monitoring
    """
    name = models.CharField(max_length=50, unique=True)  # e.g., 'sqlserver', 'mysql', 'postgresql'
    display_name = models.CharField(max_length=100)  # e.g., 'Microsoft SQL Server'
    version = models.CharField(max_length=20, blank=True)
    driver_class = models.CharField(max_length=200)  # Driver class for connection
    default_port = models.IntegerField()
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'db_monitoring_database_types'
        
    def __str__(self):
        return self.display_name

class DatabaseServer(models.Model):
    """
    Represents a database server instance
    """
    SERVER_STATUS_CHOICES = [
        ('online', 'Online'),
        ('offline', 'Offline'),
        ('maintenance', 'Maintenance'),
        ('error', 'Error'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200)
    hostname = models.CharField(max_length=255)
    port = models.IntegerField()
    database_type = models.ForeignKey(DatabaseType, on_delete=models.CASCADE)
    
    # Connection details
    username = models.CharField(max_length=100)
    password = models.CharField(max_length=200)  # Should be encrypted in production
    connection_string = models.TextField(blank=True)
    
    # Server metadata
    environment = models.CharField(max_length=50, choices=[
        ('production', 'Production'),
        ('staging', 'Staging'),
        ('development', 'Development'),
        ('testing', 'Testing'),
    ])
    location = models.CharField(max_length=100, blank=True)
    description = models.TextField(blank=True)
    
    # Status and monitoring
    status = models.CharField(max_length=20, choices=SERVER_STATUS_CHOICES, default='offline')
    last_monitored = models.DateTimeField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    
    # Ownership and access
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='created_servers')
    assigned_admins = models.ManyToManyField(User, blank=True, related_name='managed_servers')
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'db_monitoring_servers'
        unique_together = ['hostname', 'port']
        
    def __str__(self):
        return f"{self.name} ({self.hostname}:{self.port})"

class DatabaseInstance(models.Model):
    """
    Represents individual databases within a server
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    server = models.ForeignKey(DatabaseServer, on_delete=models.CASCADE, related_name='databases')
    name = models.CharField(max_length=200)
    
    # Database specific info
    size_mb = models.FloatField(default=0)
    collation = models.CharField(max_length=100, blank=True)
    owner = models.CharField(max_length=100, blank=True)
    
    # Status
    is_online = models.BooleanField(default=True)
    last_backup = models.DateTimeField(null=True, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'db_monitoring_instances'
        unique_together = ['server', 'name']
        
    def __str__(self):
        return f"{self.server.name}.{self.name}"

class SQLServerMetrics(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    cpu_usage_percent = models.FloatField(default=0)
    memory_usage_mb = models.FloatField(default=0)
    total_memory_mb = models.FloatField(default=0)
    user_connections = models.IntegerField(default=0)
    max_connections = models.IntegerField(default=0)
    blocked_processes = models.IntegerField(default=0)
    batch_requests_per_sec = models.FloatField(default=0)
    page_reads_per_sec = models.FloatField(default=0)
    page_writes_per_sec = models.FloatField(default=0)
    lock_waits_per_sec = models.FloatField(default=0)
    log_flushes_per_sec = models.FloatField(default=0)
    log_flush_wait_time = models.FloatField(default=0)
    buffer_cache_hit_ratio = models.FloatField(default=0)
    page_life_expectancy = models.IntegerField(default=0)
    avg_disk_read_ms = models.FloatField(default=0)
    avg_disk_write_ms = models.FloatField(default=0)
    timestamp = models.DateTimeField(auto_now_add=True)
    server = models.ForeignKey('DatabaseServer', on_delete=models.CASCADE, related_name='sqlserver_metrics')
    logical_processors = models.IntegerField(default=0)
    available_physical_memory_mb = models.FloatField(default=0)
    memory_percentage_used = models.FloatField(default=0)
    round_trip_time_ms = models.FloatField(default=0)
    buffer_cache_size_mb = models.FloatField(default=0)
    log_bytes_flushed_per_sec = models.FloatField(default=0)
    plan_cache_size_mb = models.FloatField(default=0)
    sql_compilations_per_sec = models.FloatField(default=0)
    sql_recompilations_per_sec = models.FloatField(default=0)
    total_instance_wait_time_sec = models.FloatField(default=0)
    avg_io_wait_sec_per_file = models.FloatField(default=0)
    avg_read_io_wait_sec = models.FloatField(default=0)
    avg_write_io_wait_sec = models.FloatField(default=0)
    data_file_size_mb = models.FloatField(default=0)
    data_file_used_mb = models.FloatField(default=0)
    log_file_size_mb = models.FloatField(default=0)
    log_file_used_mb = models.FloatField(default=0)
    tempdb_size_mb = models.FloatField(default=0)
    tempdb_used_mb = models.FloatField(default=0)
    disk_queue_length = models.FloatField(default=0)
    drive_metrics = models.JSONField(default=dict)

    class Meta:
        db_table = 'db_monitoring_sqlserver_metrics'
        indexes = [
            models.Index(fields=['server', '-timestamp']),
            models.Index(fields=['-timestamp']),
        ]

class DatabaseAlert(models.Model):
    """
    Database-specific alerts and notifications
    """
    SEVERITY_CHOICES = [
        ('critical', 'Critical'),
        ('high', 'High'),
        ('medium', 'Medium'),
        ('low', 'Low'),
        ('info', 'Informational'),
    ]
    
    STATUS_CHOICES = [
        ('active', 'Active'),
        ('acknowledged', 'Acknowledged'),
        ('resolved', 'Resolved'),
        ('suppressed', 'Suppressed'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    server = models.ForeignKey(DatabaseServer, on_delete=models.CASCADE, related_name='alerts')
    database = models.ForeignKey(DatabaseInstance, on_delete=models.CASCADE, null=True, blank=True, related_name='alerts')
    
    alert_type = models.CharField(max_length=100)  # e.g., 'high_cpu', 'connection_limit', 'disk_space'
    severity = models.CharField(max_length=20, choices=SEVERITY_CHOICES)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='active')
    
    title = models.CharField(max_length=200)
    description = models.TextField()
    threshold_value = models.FloatField(null=True, blank=True)
    current_value = models.FloatField(null=True, blank=True)
    
    # Resolution tracking
    acknowledged_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='acknowledged_db_alerts')
    acknowledged_at = models.DateTimeField(null=True, blank=True)
    resolved_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='resolved_db_alerts')
    resolved_at = models.DateTimeField(null=True, blank=True)
    resolution_notes = models.TextField(blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'db_monitoring_alerts'
        indexes = [
            models.Index(fields=['server', '-created_at']),
            models.Index(fields=['status', 'severity']),
            models.Index(fields=['-created_at']),
        ]
        
    def __str__(self):
        return f"{self.title} - {self.server.name}"

class DatabaseBackupStatus(models.Model):
    """
    Tracks database backup status and schedules
    """
    BACKUP_TYPE_CHOICES = [
        ('full', 'Full Backup'),
        ('differential', 'Differential'),
        ('transaction_log', 'Transaction Log'),
    ]
    
    STATUS_CHOICES = [
        ('scheduled', 'Scheduled'),
        ('running', 'Running'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
        ('cancelled', 'Cancelled'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    database = models.ForeignKey(DatabaseInstance, on_delete=models.CASCADE, related_name='backups')
    
    backup_type = models.CharField(max_length=20, choices=BACKUP_TYPE_CHOICES)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES)
    
    # Backup details
    file_path = models.CharField(max_length=500, blank=True)
    size_mb = models.FloatField(default=0)
    compression_ratio = models.FloatField(default=0)
    
    # Timing
    scheduled_time = models.DateTimeField()
    start_time = models.DateTimeField(null=True, blank=True)
    end_time = models.DateTimeField(null=True, blank=True)
    duration_seconds = models.IntegerField(default=0)
    
    # Error tracking
    error_message = models.TextField(blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'db_monitoring_backups'
        indexes = [
            models.Index(fields=['database', '-scheduled_time']),
            models.Index(fields=['status']),
        ]


class BackupThresholdConfig(models.Model):
    """
    Configuration for backup status thresholds - global settings for all servers
    """
    # Full backup thresholds
    full_backup_warning_threshold = models.IntegerField(
        default=3, 
        help_text='Days after which to show warning for missing full backup'
    )
    full_backup_critical_threshold = models.IntegerField(
        default=7, 
        help_text='Days after which to show critical for missing full backup'
    )
    
    # Log backup thresholds
    log_backup_warning_threshold = models.IntegerField(
        default=12, 
        help_text='Hours after which to show warning for missing log backup'
    )
    log_backup_critical_threshold = models.IntegerField(
        default=24, 
        help_text='Hours after which to show critical for missing log backup'
    )
    
    # Differential backup thresholds
    diff_backup_warning_threshold = models.IntegerField(
        default=2, 
        help_text='Days after which to show warning for missing differential backup'
    )
    diff_backup_critical_threshold = models.IntegerField(
        default=4, 
        help_text='Days after which to show critical for missing differential backup'
    )
    
    # SIMPLE recovery model specific thresholds
    simple_backup_warning_threshold = models.IntegerField(
        default=3, 
        help_text='Days after which to show warning for missing backup in SIMPLE recovery model'
    )
    simple_backup_critical_threshold = models.IntegerField(
        default=7, 
        help_text='Days after which to show critical for missing backup in SIMPLE recovery model'
    )
    
    # New database grace period
    new_database_threshold = models.IntegerField(
        default=24, 
        help_text="Hours within which a new database won't trigger backup warnings"
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'db_monitoring_backup_thresholds'
        verbose_name = 'Backup Threshold Configuration'
        verbose_name_plural = 'Backup Threshold Configurations'
    
    def __str__(self):
        return f"Backup Thresholds (Full: {self.full_backup_warning_threshold}/{self.full_backup_critical_threshold} days)"
    
    @classmethod
    def get_thresholds(cls):
        """Get current threshold configuration, create default if none exists"""
        config = cls.objects.first()
        if not config:
            config = cls.objects.create()
        return config


class DatabaseQuery(models.Model):
    """
    Tracks long-running and problematic queries
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    server = models.ForeignKey(DatabaseServer, on_delete=models.CASCADE, related_name='queries')
    database = models.ForeignKey(DatabaseInstance, on_delete=models.CASCADE, null=True, blank=True, related_name='queries')
    
    query_text = models.TextField()
    query_hash = models.CharField(max_length=64, db_index=True)
    
    # Performance metrics
    execution_count = models.IntegerField(default=1)
    total_duration_ms = models.FloatField()
    avg_duration_ms = models.FloatField()
    max_duration_ms = models.FloatField()
    
    # Resource usage
    total_cpu_ms = models.FloatField(default=0)
    total_reads = models.BigIntegerField(default=0)  # Changed to BigIntegerField for large SQL Server values
    total_writes = models.BigIntegerField(default=0)  # Changed to BigIntegerField for large SQL Server values
    
    # Metadata
    username = models.CharField(max_length=100, blank=True)
    application_name = models.CharField(max_length=200, blank=True)
    host_name = models.CharField(max_length=200, blank=True)
    
    first_execution = models.DateTimeField()
    last_execution = models.DateTimeField()
    
    class Meta:
        db_table = 'db_monitoring_queries'
        indexes = [
            models.Index(fields=['server', '-last_execution']),
            models.Index(fields=['query_hash']),
            models.Index(fields=['-avg_duration_ms']),
        ]

class DatabaseMetrics(models.Model):
    """
    Database-specific performance metrics for detailed monitoring
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    database = models.ForeignKey(DatabaseInstance, on_delete=models.CASCADE, related_name='metrics')
    server = models.ForeignKey(DatabaseServer, on_delete=models.CASCADE, related_name='database_metrics')
    
    # Session and Connection metrics
    current_sessions = models.IntegerField(default=0)
    active_sessions = models.IntegerField(default=0)
    blocked_sessions = models.IntegerField(default=0)
    sleeping_sessions = models.IntegerField(default=0)
    
    # CPU-related metrics
    cpu_wait_time_ms = models.FloatField(default=0)
    cpu_signal_wait_time_ms = models.FloatField(default=0)
    cpu_scheduler_tasks = models.IntegerField(default=0)
    cpu_runnable_tasks = models.IntegerField(default=0)
    cpu_work_dispatched = models.IntegerField(default=0)
    
    # CPU Batch vs Compilations
    batch_requests_per_sec = models.FloatField(default=0)
    sql_compilations_per_sec = models.FloatField(default=0)
    sql_recompilations_per_sec = models.FloatField(default=0)
    
    # Memory metrics (database level)
    database_size_mb = models.FloatField(default=0)
    data_size_mb = models.FloatField(default=0)
    log_size_mb = models.FloatField(default=0)
    log_used_percent = models.FloatField(default=0)
    
    # Memory distribution
    buffer_pool_size_mb = models.FloatField(default=0)
    plan_cache_size_mb = models.FloatField(default=0)
    connection_memory_mb = models.FloatField(default=0)
    lock_memory_mb = models.FloatField(default=0)
    
    # Page Life Expectancy and Buffer Manager
    page_life_expectancy = models.IntegerField(default=0)
    buffer_cache_hit_ratio = models.FloatField(default=0)
    page_reads_per_sec = models.FloatField(default=0)
    page_writes_per_sec = models.FloatField(default=0)
    lazy_writes_per_sec = models.FloatField(default=0)
    checkpoint_pages_per_sec = models.FloatField(default=0)
    
    # Drive/Storage metrics
    data_file_size_mb = models.FloatField(default=0)
    data_file_used_mb = models.FloatField(default=0)
    log_file_size_mb = models.FloatField(default=0)
    log_file_used_mb = models.FloatField(default=0)
    tempdb_size_mb = models.FloatField(default=0)
    tempdb_used_mb = models.FloatField(default=0)
    
    timestamp = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'db_monitoring_database_metrics'
        indexes = [
            models.Index(fields=['database', '-timestamp']),
            models.Index(fields=['server', '-timestamp']),
            models.Index(fields=['-timestamp']),
        ]

class DatabaseWaitStats(models.Model):
    """
    Database wait statistics for performance analysis
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    database = models.ForeignKey(DatabaseInstance, on_delete=models.CASCADE, related_name='wait_stats')
    server = models.ForeignKey(DatabaseServer, on_delete=models.CASCADE, related_name='database_wait_stats')
    
    wait_type = models.CharField(max_length=100)
    waiting_tasks_count = models.IntegerField(default=0)
    wait_time_ms = models.FloatField(default=0)
    max_wait_time_ms = models.FloatField(default=0)
    signal_wait_time_ms = models.FloatField(default=0)
    
    timestamp = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'db_monitoring_database_wait_stats'
        indexes = [
            models.Index(fields=['database', 'wait_type', '-timestamp']),
            models.Index(fields=['server', '-timestamp']),
        ]

class DatabaseBlockingInfo(models.Model):
    """
    Database blocking and locking information
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    database = models.ForeignKey(DatabaseInstance, on_delete=models.CASCADE, related_name='blocking_info')
    server = models.ForeignKey(DatabaseServer, on_delete=models.CASCADE, related_name='database_blocking_info')
    
    # Blocking session info
    blocking_session_id = models.IntegerField()
    blocked_session_id = models.IntegerField()
    wait_type = models.CharField(max_length=100)
    wait_time_ms = models.FloatField(default=0)
    wait_resource = models.CharField(max_length=200, blank=True)
    
    # Query information
    blocking_query = models.TextField(blank=True)
    blocked_query = models.TextField(blank=True)
    
    # User and application info
    blocking_user = models.CharField(max_length=100, blank=True)
    blocked_user = models.CharField(max_length=100, blank=True)
    blocking_app = models.CharField(max_length=200, blank=True)
    blocked_app = models.CharField(max_length=200, blank=True)
    
    # Host information
    blocking_host = models.CharField(max_length=200, blank=True)
    blocked_host = models.CharField(max_length=200, blank=True)
    
    timestamp = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'db_monitoring_database_blocking'
        indexes = [
            models.Index(fields=['database', '-timestamp']),
            models.Index(fields=['server', '-timestamp']),
            models.Index(fields=['blocking_session_id', 'blocked_session_id']),
        ]


# ERP URL Monitoring Models

class MonitoringLocation(models.Model):
    """
    Represents physical locations where monitoring agents are deployed
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=100)  # e.g., 'Mumbai Office', 'New York DC'
    city = models.CharField(max_length=100)
    country = models.CharField(max_length=100)
    region = models.CharField(max_length=100, blank=True)  # e.g., 'Asia-Pacific', 'North America'
    
    # Geographic coordinates for map display
    latitude = models.FloatField(null=True, blank=True)
    longitude = models.FloatField(null=True, blank=True)
    
    # Agent configuration
    agent_version = models.CharField(max_length=20, blank=True)
    os_type = models.CharField(max_length=20, choices=[
        ('windows', 'Windows'),
        ('linux', 'Linux'),
        ('macos', 'macOS'),
    ], default='windows')
    
    # Status tracking
    is_active = models.BooleanField(default=True)
    last_heartbeat = models.DateTimeField(null=True, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'erp_monitoring_locations'
        
    def __str__(self):
        return f"{self.name} ({self.city}, {self.country})"

class URLMonitoringTarget(models.Model):
    """
    Defines URLs to be monitored and their configurations
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200)  # e.g., 'ERP Dashboard', 'Sales Report Page'
    url = models.URLField(max_length=500)
    description = models.TextField(blank=True)
    
    # Monitoring configuration
    method = models.CharField(max_length=10, choices=[
        ('GET', 'GET'),
        ('POST', 'POST'),
        ('PUT', 'PUT'),
        ('HEAD', 'HEAD'),
    ], default='GET')
    
    # Authentication if needed
    auth_required = models.BooleanField(default=False)
    auth_headers = models.JSONField(default=dict, blank=True)  # Store headers as JSON
    
    # Expected response validation
    expected_status_code = models.IntegerField(default=200)
    expected_content_pattern = models.CharField(max_length=500, blank=True)  # Regex pattern
    
    # Categorization
    category = models.CharField(max_length=100, choices=[
        ('dashboard', 'Dashboard'),
        ('report', 'Report'),
        ('form', 'Form'),
        ('api', 'API Endpoint'),
        ('login', 'Login Page'),
        ('critical', 'Critical Page'),
        ('other', 'Other'),
    ], default='other')
    
    priority = models.CharField(max_length=20, choices=[
        ('critical', 'Critical'),
        ('high', 'High'),
        ('medium', 'Medium'),
        ('low', 'Low'),
    ], default='medium')
    
    # Status
    is_active = models.BooleanField(default=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'erp_monitoring_targets'
        
    def __str__(self):
        return f"{self.name} - {self.url}"

class URLBaseline(models.Model):
    """
    Stores baseline response times for URL/location combinations
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    target = models.ForeignKey(URLMonitoringTarget, on_delete=models.CASCADE, related_name='baselines')
    location = models.ForeignKey(MonitoringLocation, on_delete=models.CASCADE, related_name='url_baselines')
    
    # Baseline values (in milliseconds)
    baseline_response_time_ms = models.FloatField()
    warning_threshold_ms = models.FloatField()  # Usually baseline * 1.5
    critical_threshold_ms = models.FloatField()  # Usually baseline * 2.0
    
    # Baseline metadata
    confidence_level = models.FloatField(default=0.95)  # Statistical confidence
    sample_size = models.IntegerField(default=0)  # Number of samples used to calculate baseline
    
    # Auto-update settings
    auto_update = models.BooleanField(default=True)
    last_updated = models.DateTimeField(auto_now=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'erp_monitoring_baselines'
        unique_together = ['target', 'location']
        
    def __str__(self):
        return f"{self.target.name} @ {self.location.name}: {self.baseline_response_time_ms}ms"

class URLPerformanceData(models.Model):
    """
    Stores actual performance measurements from monitoring agents
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    target = models.ForeignKey(URLMonitoringTarget, on_delete=models.CASCADE, related_name='performance_data')
    location = models.ForeignKey(MonitoringLocation, on_delete=models.CASCADE, related_name='url_performance_data')
    
    # Performance metrics
    response_time_ms = models.FloatField()
    status_code = models.IntegerField()
    
    # Additional timing metrics
    dns_lookup_time_ms = models.FloatField(default=0)
    tcp_connection_time_ms = models.FloatField(default=0)
    ssl_handshake_time_ms = models.FloatField(default=0)
    time_to_first_byte_ms = models.FloatField(default=0)
    content_download_time_ms = models.FloatField(default=0)
    
    # Response details
    response_size_bytes = models.IntegerField(default=0)
    content_type = models.CharField(max_length=100, blank=True)
    
    # Error tracking
    error_message = models.TextField(blank=True)
    timeout_occurred = models.BooleanField(default=False)
    
    # Status relative to baseline
    baseline = models.ForeignKey(URLBaseline, on_delete=models.SET_NULL, null=True, blank=True, related_name='measurements')
    status = models.CharField(max_length=20, choices=[
        ('normal', 'Normal'),
        ('warning', 'Warning'),
        ('critical', 'Critical'),
        ('error', 'Error'),
    ], default='normal')
    
    timestamp = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'erp_monitoring_performance_data'
        indexes = [
            models.Index(fields=['target', 'location', '-timestamp']),
            models.Index(fields=['status', '-timestamp']),
            models.Index(fields=['-timestamp']),
        ]
        
    def __str__(self):
        return f"{self.target.name} @ {self.location.name}: {self.response_time_ms}ms ({self.status})"

class URLAlert(models.Model):
    """
    Alerts generated based on URL performance thresholds
    """
    SEVERITY_CHOICES = [
        ('critical', 'Critical'),
        ('high', 'High'),
        ('medium', 'Medium'),
        ('low', 'Low'),
        ('info', 'Informational'),
    ]
    
    STATUS_CHOICES = [
        ('active', 'Active'),
        ('acknowledged', 'Acknowledged'),
        ('resolved', 'Resolved'),
        ('suppressed', 'Suppressed'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    target = models.ForeignKey(URLMonitoringTarget, on_delete=models.CASCADE, related_name='alerts')
    location = models.ForeignKey(MonitoringLocation, on_delete=models.CASCADE, related_name='url_alerts')
    baseline = models.ForeignKey(URLBaseline, on_delete=models.SET_NULL, null=True, blank=True, related_name='alerts')
    
    alert_type = models.CharField(max_length=100)  # e.g., 'response_time_high', 'status_code_error', 'timeout'
    severity = models.CharField(max_length=20, choices=SEVERITY_CHOICES)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='active')
    
    title = models.CharField(max_length=200)
    description = models.TextField()
    
    # Threshold information
    threshold_value = models.FloatField(null=True, blank=True)
    actual_value = models.FloatField(null=True, blank=True)
    
    # Reference to triggering measurement
    triggering_measurement = models.ForeignKey(URLPerformanceData, on_delete=models.SET_NULL, null=True, blank=True, related_name='triggered_alerts')
    
    # Resolution tracking
    acknowledged_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='acknowledged_url_alerts')
    acknowledged_at = models.DateTimeField(null=True, blank=True)
    resolved_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='resolved_url_alerts')
    resolved_at = models.DateTimeField(null=True, blank=True)
    resolution_notes = models.TextField(blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'erp_monitoring_alerts'
        indexes = [
            models.Index(fields=['target', 'location', '-created_at']),
            models.Index(fields=['status', 'severity']),
            models.Index(fields=['-created_at']),
        ]
        
    def __str__(self):
        return f"{self.title} - {self.target.name} @ {self.location.name}"

class DiskSpaceMetrics(models.Model):
    """
    Historical disk space metrics for servers
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    server = models.ForeignKey(DatabaseServer, on_delete=models.CASCADE, related_name='disk_space_metrics')
    
    # Disk information
    drive_letter = models.CharField(max_length=10)  # e.g., 'C:', 'D:'
    volume_mount_point = models.CharField(max_length=255, blank=True)  # e.g., '/data', '/backup'
    file_system_type = models.CharField(max_length=50, blank=True)  # e.g., 'NTFS', 'ext4'
    
    # Space metrics (in GB)
    total_space_gb = models.FloatField()
    available_space_gb = models.FloatField()
    used_space_gb = models.FloatField()
    
    # Percentage metrics
    used_percent = models.FloatField()
    free_percent = models.FloatField()
    
    # Additional metadata
    is_system_drive = models.BooleanField(default=False)
    is_database_drive = models.BooleanField(default=False)
    
    timestamp = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'db_monitoring_disk_space_metrics'
        indexes = [
            models.Index(fields=['server', 'drive_letter', '-timestamp']),
            models.Index(fields=['server', '-timestamp']),
            models.Index(fields=['-timestamp']),
        ]
        
    def __str__(self):
        return f"{self.server.name} - {self.drive_letter} ({self.used_percent:.1f}% used)"

class SQLServerMetricHistory(models.Model):
    server = models.ForeignKey('DatabaseServer', on_delete=models.CASCADE, related_name='metric_history')
    timestamp = models.DateTimeField(db_index=True)
    metrics = models.JSONField()

    class Meta:
        indexes = [
            models.Index(fields=['server', 'timestamp']),
        ]
        ordering = ['-timestamp']

    def __str__(self):
        return f"{self.server} @ {self.timestamp}: {self.metrics}"

class SQLStatementStats(models.Model):
    server = models.ForeignKey(DatabaseServer, on_delete=models.CASCADE, related_name='sql_statement_stats')
    sql_hash = models.CharField(max_length=64)
    avg_elapsed_time_sec = models.FloatField()
    query_text = models.TextField()
    collected_at = models.DateTimeField(db_index=True)

    class Meta:
        indexes = [
            models.Index(fields=['server', 'collected_at']),
        ]
        verbose_name = 'SQL Statement Stat'
        verbose_name_plural = 'SQL Statement Stats'

    def __str__(self):
        return f"{self.server.name} | {self.sql_hash} | {self.collected_at}"


class SQLAverageWaitStats(models.Model):
    """
    Stores average wait time data for specific SQL hashes, collected every 10 minutes
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    server = models.ForeignKey(DatabaseServer, on_delete=models.CASCADE, related_name='sql_average_wait_stats')
    sql_hash = models.CharField(max_length=64, db_index=True)
    
    # Wait time metrics
    avg_wait_time_sec = models.FloatField(default=0)
    total_wait_time_ms = models.FloatField(default=0)
    execution_count = models.IntegerField(default=0)
    
    # Additional metrics from the query
    avg_cpu_time_ms = models.FloatField(default=0)
    avg_logical_reads = models.FloatField(default=0)
    avg_elapsed_time_sec = models.FloatField(default=0)
    total_elapsed_time_ms = models.FloatField(default=0)
    
    # Query information
    query_text = models.TextField(blank=True)
    wait_type = models.CharField(max_length=100, blank=True)
    current_wait_time_sec = models.FloatField(default=0)
    session_id = models.IntegerField(null=True, blank=True)
    session_status = models.CharField(max_length=50, blank=True)
    
    # Percentage metrics
    percent_of_total_wait = models.FloatField(default=0)
    percent_of_total_time = models.FloatField(default=0)
    
    # Collection timestamp (every 10 minutes)
    collected_at = models.DateTimeField(db_index=True)
    
    class Meta:
        db_table = 'db_monitoring_sql_average_wait_stats'
        indexes = [
            models.Index(fields=['server', 'sql_hash', '-collected_at']),
            models.Index(fields=['server', '-collected_at']),
            models.Index(fields=['sql_hash', '-collected_at']),
        ]
        verbose_name = 'SQL Average Wait Stat'
        verbose_name_plural = 'SQL Average Wait Stats'
        
    def __str__(self):
        return f"{self.server.name} | {self.sql_hash} | {self.avg_wait_time_sec:.2f}s | {self.collected_at}"

class SQLProgramStats(models.Model):
    """
    Stores program CPU time data collected every 10 minutes
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    server = models.ForeignKey(DatabaseServer, on_delete=models.CASCADE, related_name='sql_program_stats')
    
    # Program information
    program_name = models.CharField(max_length=200, db_index=True)
    session_id = models.IntegerField()
    login_name = models.CharField(max_length=100, blank=True)
    host_name = models.CharField(max_length=200, blank=True)
    
    # Performance metrics
    cpu_time_ms = models.FloatField(default=0)
    cpu_time_sec = models.FloatField(default=0)
    memory_kb = models.FloatField(default=0)
    
    # Session information
    status = models.CharField(max_length=50, blank=True)
    last_request_start_time = models.DateTimeField(null=True, blank=True)
    last_request_end_time = models.DateTimeField(null=True, blank=True)
    client_interface_name = models.CharField(max_length=100, blank=True)
    
    # Collection timestamp (every 10 minutes)
    collected_at = models.DateTimeField(db_index=True)
    
    class Meta:
        db_table = 'db_monitoring_sql_program_stats'
        indexes = [
            models.Index(fields=['server', 'program_name', '-collected_at']),
            models.Index(fields=['server', '-collected_at']),
            models.Index(fields=['program_name', '-collected_at']),
        ]
        verbose_name = 'SQL Program Stat'
        verbose_name_plural = 'SQL Program Stats'
        
    def __str__(self):
        return f"{self.server.name} | {self.program_name} | {self.cpu_time_sec:.2f}s | {self.collected_at}"

class SQLUserWaitStats(models.Model):
    """
    Stores user wait time data collected every 10 minutes
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    server = models.ForeignKey(DatabaseServer, on_delete=models.CASCADE, related_name='sql_user_wait_stats')
    
    # User information
    login_name = models.CharField(max_length=100, db_index=True)
    wait_type = models.CharField(max_length=100, db_index=True)
    
    # Wait time metrics
    session_count = models.IntegerField(default=0)
    max_wait_time_ms = models.FloatField(default=0)
    total_wait_time_ms = models.FloatField(default=0)
    avg_wait_time_ms = models.FloatField(default=0)
    
    # Collection timestamp (every 10 minutes)
    collected_at = models.DateTimeField(db_index=True)
    
    class Meta:
        db_table = 'db_monitoring_sql_user_wait_stats'
        indexes = [
            models.Index(fields=['server', 'login_name', '-collected_at']),
            models.Index(fields=['server', 'wait_type', '-collected_at']),
            models.Index(fields=['server', '-collected_at']),
        ]
        verbose_name = 'SQL User Wait Stat'
        verbose_name_plural = 'SQL User Wait Stats'
        
    def __str__(self):
        return f"{self.server.name} | {self.login_name} | {self.wait_type} | {self.avg_wait_time_ms:.2f}ms | {self.collected_at}"

class SQLDriveIOStats(models.Model):
    """
    Stores drive I/O statistics collected every 10 minutes
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    server = models.ForeignKey(DatabaseServer, on_delete=models.CASCADE, related_name='sql_drive_io_stats')
    
    # Drive information
    drive_letter = models.CharField(max_length=10, db_index=True)  # e.g., 'C:', 'D:'
    database_name = models.CharField(max_length=200, blank=True)
    physical_name = models.CharField(max_length=500, blank=True)
    
    # I/O metrics
    num_of_reads = models.BigIntegerField(default=0)
    num_of_writes = models.BigIntegerField(default=0)
    io_stall_read_ms = models.FloatField(default=0)
    io_stall_write_ms = models.FloatField(default=0)
    total_io_stall_ms = models.FloatField(default=0)
    read_latency_ms = models.FloatField(default=0)  # Average read latency per drive
    write_latency_ms = models.FloatField(default=0)  # Average write latency per drive
    
    # Collection timestamp (every 10 minutes)
    collected_at = models.DateTimeField(db_index=True)
    
    class Meta:
        db_table = 'db_monitoring_sql_drive_io_stats'
        indexes = [
            models.Index(fields=['server', 'drive_letter', '-collected_at']),
            models.Index(fields=['server', '-collected_at']),
            models.Index(fields=['drive_letter', '-collected_at']),
        ]
        verbose_name = 'SQL Drive I/O Stat'
        verbose_name_plural = 'SQL Drive I/O Stats'
        
    def __str__(self):
        return f"{self.server.name} | {self.drive_letter} | {self.total_io_stall_ms:.2f}ms | {self.collected_at}"

class SampledWaitTime(models.Model):
    """
    Stores each 1-second sampled wait time for a server (for real-time and historical charting)
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    server = models.ForeignKey(DatabaseServer, on_delete=models.CASCADE, related_name='sampled_wait_times')
    wait_time_sec = models.FloatField()
    sampled_at = models.DateTimeField(db_index=True)

    class Meta:
        db_table = 'db_monitoring_sampled_wait_time'
        indexes = [
            models.Index(fields=['server', '-sampled_at']),
        ]
        verbose_name = 'Sampled Wait Time'
        verbose_name_plural = 'Sampled Wait Times'

    def __str__(self):
        return f"{self.server.name} | {self.wait_time_sec:.3f}s | {self.sampled_at}"

class ConnectionThresholdConfig(models.Model):
    server = models.ForeignKey(DatabaseServer, on_delete=models.CASCADE, related_name='connection_thresholds')
    threshold_type = models.CharField(max_length=20, choices=[
        ('devices', 'Connected Devices'),
        ('users', 'Connected Users'),
        ('sessions', 'Sessions')
    ])
    warning_threshold = models.IntegerField()
    critical_threshold = models.IntegerField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('server', 'threshold_type')
        verbose_name = 'Connection Threshold Configuration'
        verbose_name_plural = 'Connection Threshold Configurations'

    def __str__(self):
        return f"{self.server.name} - {self.get_threshold_type_display()}"

    def clean(self):
        if self.warning_threshold >= self.critical_threshold:
            raise ValidationError('Warning threshold must be less than critical threshold')

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)


# Connection Monitoring Models
class SConnectedDevices(models.Model):
    """
    Stores connected devices count (distinct host machines)
    """
    id = models.BigAutoField(primary_key=True)
    server = models.ForeignKey(DatabaseServer, on_delete=models.CASCADE)
    connected_devices = models.IntegerField()
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 's_connected_devices'
        ordering = ['-timestamp']
        verbose_name = 'Connected Devices'
        verbose_name_plural = 'Connected Devices'

    def __str__(self):
        return f"{self.server.name} - {self.connected_devices} devices at {self.timestamp}"


class SConnectedUsers(models.Model):
    """
    Stores connected users count (distinct login names)
    """
    id = models.BigAutoField(primary_key=True)
    server = models.ForeignKey(DatabaseServer, on_delete=models.CASCADE)
    connected_users = models.IntegerField()
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 's_connected_users'
        ordering = ['-timestamp']
        verbose_name = 'Connected Users'
        verbose_name_plural = 'Connected Users'

    def __str__(self):
        return f"{self.server.name} - {self.connected_users} users at {self.timestamp}"


class SUserSession(models.Model):
    """
    Stores user sessions count (active user sessions)
    """
    id = models.BigAutoField(primary_key=True)
    server = models.ForeignKey(DatabaseServer, on_delete=models.CASCADE)
    user_sessions = models.IntegerField()
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 's_user_session'
        ordering = ['-timestamp']
        verbose_name = 'User Sessions'
        verbose_name_plural = 'User Sessions'

    def __str__(self):
        return f"{self.server.name} - {self.user_sessions} user sessions at {self.timestamp}"


class SSystemSession(models.Model):
    """
    Stores system sessions count (total sessions including system)
    """
    id = models.BigAutoField(primary_key=True)
    server = models.ForeignKey(DatabaseServer, on_delete=models.CASCADE)
    system_sessions = models.IntegerField()
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 's_system_session'
        ordering = ['-timestamp']
        verbose_name = 'System Sessions'
        verbose_name_plural = 'System Sessions'

    def __str__(self):
        return f"System Sessions - {self.system_sessions} ({self.server.hostname})"


class SQLHashData(models.Model):
    """
    Stores SQL hash data with SQL text for the SQL Hash Monitor
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    server = models.ForeignKey(DatabaseServer, on_delete=models.CASCADE, related_name='sql_hash_data')
    sql_hash = models.CharField(max_length=64, db_index=True)
    
    # Database info
    database_id = models.IntegerField(null=True, blank=True)
    database_name = models.CharField(max_length=200, blank=True)
    
    # Performance metrics
    total_wait_time_ms = models.BigIntegerField(default=0)
    total_cpu_time = models.BigIntegerField(default=0)
    total_logical_reads = models.BigIntegerField(default=0)
    total_elapsed_time_ms = models.BigIntegerField(default=0)
    execution_count = models.IntegerField(default=0)
    
    # Wait time calculations
    avg_wait_time_sec = models.FloatField(default=0)
    avg_cpu_time_ms = models.FloatField(default=0)
    avg_elapsed_time_sec = models.FloatField(default=0)
    
    # Percentage metrics
    percent_of_total_wait = models.FloatField(default=0)
    percent_of_total_time = models.FloatField(default=0)
    
    # Session info
    session_id = models.IntegerField(null=True, blank=True)
    session_status = models.CharField(max_length=50, blank=True)
    wait_type = models.CharField(max_length=100, blank=True)
    program_name = models.CharField(max_length=200, blank=True)
    
    # SQL Text (the main purpose of this table)
    sql_text = models.TextField(blank=True)
    
    # Collection timestamp
    collected_at = models.DateTimeField(db_index=True)
    
    class Meta:
        db_table = 'sql_hash_data'
        indexes = [
            models.Index(fields=['server', 'collected_at']),
            models.Index(fields=['sql_hash', 'collected_at']),
            models.Index(fields=['server', 'sql_hash']),
        ]
        ordering = ['-collected_at']
        verbose_name = 'SQL Hash Data'
        verbose_name_plural = 'SQL Hash Data'
    
    def __str__(self):
        return f"SQL Hash Data - {self.sql_hash} ({self.server.hostname})"


class SQLHashDetailedData(models.Model):
    """
    Stores detailed SQL hash data from PostgreSQL with comprehensive metrics
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    server = models.ForeignKey(DatabaseServer, on_delete=models.CASCADE, related_name='sql_hash_detailed_data')
    sql_hash = models.CharField(max_length=64, db_index=True)
    
    # Execution metrics
    execution_count = models.BigIntegerField(default=0)
    total_cpu_time_ms = models.BigIntegerField(default=0)
    avg_cpu_time_ms = models.FloatField(default=0)
    total_logical_reads = models.BigIntegerField(default=0)
    total_elapsed_time_ms = models.BigIntegerField(default=0)
    avg_elapsed_time_sec = models.FloatField(default=0)
    
    # Wait time metrics
    total_wait_time_ms = models.BigIntegerField(default=0)
    avg_wait_time_sec = models.FloatField(default=0)
    wait_time_sec = models.FloatField(default=0)
    percent_of_total_wait_time = models.FloatField(default=0)
    
    # Response time metrics
    total_response_time_ms = models.BigIntegerField(default=0)
    percent_of_total_time = models.FloatField(default=0)
    avg_response_time_sec = models.FloatField(default=0)
    
    # Session information
    session_id = models.IntegerField(null=True, blank=True)
    session_status = models.CharField(max_length=50, blank=True)
    current_wait_type = models.CharField(max_length=100, blank=True)
    
    # Database information
    database_name = models.CharField(max_length=200, blank=True)
    
    # Wait and blocking information
    wait_type = models.CharField(max_length=100, blank=True)
    wait_resource = models.TextField(blank=True)
    blocking_session_id = models.IntegerField(null=True, blank=True)
    
    # Memory and resource usage
    memory_usage = models.IntegerField(default=0)
    
    # SQL Text and Execution Plan
    sample_query_text = models.TextField(blank=True)
    query_plan = models.TextField(blank=True)
    
    # Collection timestamp
    collected_at = models.DateTimeField(db_index=True)
    
    class Meta:
        db_table = 'sql_hash_detailed_data'
        indexes = [
            models.Index(fields=['server', 'collected_at']),
            models.Index(fields=['sql_hash', 'collected_at']),
            models.Index(fields=['server', 'sql_hash']),
            models.Index(fields=['total_wait_time_ms']),
            models.Index(fields=['execution_count']),
        ]
        ordering = ['-collected_at']
        verbose_name = 'SQL Hash Detailed Data'
        verbose_name_plural = 'SQL Hash Detailed Data'
    
    def __str__(self):
        return f"SQL Hash Detailed Data - {self.sql_hash} ({self.server.hostname})"


class SQLHashSessionDetails(models.Model):
    """
    Stores detailed session information for SQL hashes for historical analysis
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    server = models.ForeignKey(DatabaseServer, on_delete=models.CASCADE, related_name='sql_hash_sessions')
    sql_hash = models.CharField(max_length=64, db_index=True)
    
    # Key Identifiers
    session_id = models.IntegerField()
    database_id = models.IntegerField(null=True, blank=True)
    database_name = models.CharField(max_length=200, blank=True)
    
    # Wait Info
    wait_type = models.CharField(max_length=100, blank=True)
    wait_resource = models.TextField(blank=True)
    wait_time_ms = models.BigIntegerField(default=0)
    percent_of_total_wait_time = models.FloatField(default=0)
    blocking_session_id = models.IntegerField(null=True, blank=True)
    
    # Session and Request Info
    login_name = models.CharField(max_length=100, blank=True)
    host_name = models.CharField(max_length=200, blank=True)
    program_name = models.CharField(max_length=200, blank=True)
    session_status = models.CharField(max_length=50, blank=True)
    request_status = models.CharField(max_length=50, blank=True)
    command = models.CharField(max_length=100, blank=True)
    cpu_time = models.BigIntegerField(default=0)
    total_elapsed_time = models.BigIntegerField(default=0)
    reads = models.BigIntegerField(default=0)
    writes = models.BigIntegerField(default=0)
    logical_reads = models.BigIntegerField(default=0)
    open_transaction_count = models.IntegerField(default=0)
    last_request_start_time = models.DateTimeField(null=True, blank=True)
    last_request_end_time = models.DateTimeField(null=True, blank=True)
    memory_usage = models.IntegerField(default=0)
    
    # SQL Text and Execution Plan
    full_sql_text = models.TextField(blank=True)
    query_plan = models.TextField(blank=True)
    
    # Capture timestamp
    capture_time = models.DateTimeField(auto_now_add=True, db_index=True)
    
    class Meta:
        db_table = 'sql_hash_session_details'
        indexes = [
            models.Index(fields=['server', 'sql_hash', 'capture_time']),
            models.Index(fields=['sql_hash', 'capture_time']),
            models.Index(fields=['session_id', 'capture_time']),
        ]
        ordering = ['-capture_time']
        verbose_name = 'SQL Hash Session Detail'
        verbose_name_plural = 'SQL Hash Session Details'
    
    def __str__(self):
        return f"{self.sql_hash} | Session {self.session_id} | {self.capture_time}"


class SQLHashTimeSeries(models.Model):
    """
    Stores time series data for SQL hash metrics for historical analysis and charting
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    server = models.ForeignKey(DatabaseServer, on_delete=models.CASCADE, related_name='sql_hash_time_series')
    sql_hash = models.CharField(max_length=64, db_index=True)
    
    # Database info
    database_id = models.IntegerField(null=True, blank=True)
    database_name = models.CharField(max_length=200, blank=True)
    
    # Aggregated metrics
    total_wait_time_ms = models.BigIntegerField(default=0)
    active_sessions = models.IntegerField(default=0)
    avg_wait_time_ms = models.FloatField(default=0)
    total_cpu_time = models.BigIntegerField(default=0)
    total_logical_reads = models.BigIntegerField(default=0)
    max_elapsed_time = models.BigIntegerField(default=0)
    
    # Additional info
    primary_wait_type = models.CharField(max_length=100, blank=True)
    program_name = models.CharField(max_length=200, blank=True)
    
    # Timestamp for the data point
    collected_at = models.DateTimeField(db_index=True)
    
    class Meta:
        db_table = 'sql_hash_time_series'
        indexes = [
            models.Index(fields=['server', 'collected_at']),
            models.Index(fields=['sql_hash', 'collected_at']),
        ]
        ordering = ['-collected_at']
        verbose_name = 'SQL Hash Time Series'
        verbose_name_plural = 'SQL Hash Time Series'
    
    def __str__(self):
        return f"{self.sql_hash} | {self.active_sessions} sessions | {self.collected_at}"


# Multi-Database Type Support Models

class MySQLMetrics(models.Model):
    """
    MySQL-specific performance metrics
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    server = models.ForeignKey(DatabaseServer, on_delete=models.CASCADE, related_name='mysql_metrics')
    
    # Server Status Metrics
    threads_connected = models.IntegerField(default=0)
    threads_running = models.IntegerField(default=0)
    max_connections = models.IntegerField(default=0)
    aborted_connects = models.IntegerField(default=0)
    
    # Query Performance
    queries_per_second = models.FloatField(default=0)
    slow_queries = models.IntegerField(default=0)
    com_select = models.IntegerField(default=0)
    com_insert = models.IntegerField(default=0)
    com_update = models.IntegerField(default=0)
    com_delete = models.IntegerField(default=0)
    
    # InnoDB Buffer Pool
    innodb_buffer_pool_size = models.BigIntegerField(default=0)
    innodb_buffer_pool_pages_data = models.IntegerField(default=0)
    innodb_buffer_pool_pages_free = models.IntegerField(default=0)
    innodb_buffer_pool_pages_dirty = models.IntegerField(default=0)
    innodb_buffer_pool_read_requests = models.BigIntegerField(default=0)
    innodb_buffer_pool_reads = models.BigIntegerField(default=0)
    
    # Disk I/O
    innodb_data_reads = models.BigIntegerField(default=0)
    innodb_data_writes = models.BigIntegerField(default=0)
    innodb_data_read = models.BigIntegerField(default=0)  # Bytes
    innodb_data_written = models.BigIntegerField(default=0)  # Bytes
    
    # Locking
    innodb_row_lock_waits = models.IntegerField(default=0)
    innodb_row_lock_time = models.FloatField(default=0)  # milliseconds
    innodb_row_lock_time_avg = models.FloatField(default=0)
    
    # Memory Usage
    key_buffer_size = models.BigIntegerField(default=0)
    query_cache_size = models.BigIntegerField(default=0)
    tmp_table_size = models.BigIntegerField(default=0)
    
    # Replication (if applicable)
    slave_lag = models.FloatField(default=0, null=True, blank=True)
    slave_running = models.BooleanField(default=False)
    
    timestamp = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'db_monitoring_mysql_metrics'
        indexes = [
            models.Index(fields=['server', '-timestamp']),
            models.Index(fields=['-timestamp']),
        ]


class PostgreSQLMetrics(models.Model):
    """
    PostgreSQL-specific performance metrics
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    server = models.ForeignKey(DatabaseServer, on_delete=models.CASCADE, related_name='postgresql_metrics')
    
    # Connection Stats
    total_connections = models.IntegerField(default=0)
    active_connections = models.IntegerField(default=0)
    idle_connections = models.IntegerField(default=0)
    idle_in_transaction = models.IntegerField(default=0)
    max_connections = models.IntegerField(default=0)
    
    # Database Activity
    commits_per_second = models.FloatField(default=0)
    rollbacks_per_second = models.FloatField(default=0)
    disk_blocks_read = models.BigIntegerField(default=0)
    disk_blocks_hit = models.BigIntegerField(default=0)
    buffer_hit_ratio = models.FloatField(default=0)
    
    # Query Performance
    tup_returned = models.BigIntegerField(default=0)
    tup_fetched = models.BigIntegerField(default=0)
    tup_inserted = models.BigIntegerField(default=0)
    tup_updated = models.BigIntegerField(default=0)
    tup_deleted = models.BigIntegerField(default=0)
    
    # Background Writer Stats
    checkpoints_timed = models.IntegerField(default=0)
    checkpoints_req = models.IntegerField(default=0)
    checkpoint_write_time = models.FloatField(default=0)
    checkpoint_sync_time = models.FloatField(default=0)
    buffers_checkpoint = models.BigIntegerField(default=0)
    buffers_clean = models.BigIntegerField(default=0)
    buffers_backend = models.BigIntegerField(default=0)
    
    # Lock Statistics
    locks_granted = models.IntegerField(default=0)
    locks_waiting = models.IntegerField(default=0)
    deadlocks = models.IntegerField(default=0)
    
    # WAL (Write-Ahead Logging)
    wal_files = models.IntegerField(default=0)
    wal_size_mb = models.FloatField(default=0)
    wal_write_time = models.FloatField(default=0)
    wal_sync_time = models.FloatField(default=0)
    
    # Vacuum and Analyze
    last_vacuum = models.DateTimeField(null=True, blank=True)
    last_analyze = models.DateTimeField(null=True, blank=True)
    
    # Replication (if applicable)
    replication_lag_mb = models.FloatField(default=0, null=True, blank=True)
    replication_slot_count = models.IntegerField(default=0)
    
    timestamp = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'db_monitoring_postgresql_metrics'
        indexes = [
            models.Index(fields=['server', '-timestamp']),
            models.Index(fields=['-timestamp']),
        ]


class MongoDBMetrics(models.Model):
    """
    MongoDB-specific performance metrics
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    server = models.ForeignKey(DatabaseServer, on_delete=models.CASCADE, related_name='mongodb_metrics')
    
    # Connection Stats
    current_connections = models.IntegerField(default=0)
    available_connections = models.IntegerField(default=0)
    total_created_connections = models.IntegerField(default=0)
    
    # Memory Usage
    resident_memory_mb = models.FloatField(default=0)
    virtual_memory_mb = models.FloatField(default=0)
    mapped_memory_mb = models.FloatField(default=0)
    
    # Operations
    insert_operations = models.BigIntegerField(default=0)
    query_operations = models.BigIntegerField(default=0)
    update_operations = models.BigIntegerField(default=0)
    delete_operations = models.BigIntegerField(default=0)
    getmore_operations = models.BigIntegerField(default=0)
    command_operations = models.BigIntegerField(default=0)
    
    # Document Metrics
    documents_inserted = models.BigIntegerField(default=0)
    documents_returned = models.BigIntegerField(default=0)
    documents_updated = models.BigIntegerField(default=0)
    documents_deleted = models.BigIntegerField(default=0)
    
    # Index Usage
    index_hits = models.BigIntegerField(default=0)
    index_misses = models.BigIntegerField(default=0)
    index_hit_ratio = models.FloatField(default=0)
    
    # Storage
    data_size_mb = models.FloatField(default=0)
    storage_size_mb = models.FloatField(default=0)
    index_size_mb = models.FloatField(default=0)
    total_size_mb = models.FloatField(default=0)
    
    # WiredTiger Cache (if using WiredTiger)
    wt_cache_bytes_read_into = models.BigIntegerField(default=0)
    wt_cache_bytes_written_from = models.BigIntegerField(default=0)
    wt_cache_current_bytes = models.BigIntegerField(default=0)
    wt_cache_max_bytes = models.BigIntegerField(default=0)
    wt_cache_pages_evicted = models.IntegerField(default=0)
    
    # Replication (if replica set)
    replication_lag_ms = models.FloatField(default=0, null=True, blank=True)
    is_master = models.BooleanField(default=False)
    is_secondary = models.BooleanField(default=False)
    replication_set_name = models.CharField(max_length=200, blank=True)
    
    # Sharding (if sharded)
    is_shard = models.BooleanField(default=False)
    chunks_count = models.IntegerField(default=0)
    
    # Lock Stats
    global_lock_ratio = models.FloatField(default=0)
    database_lock_ratio = models.FloatField(default=0)
    
    timestamp = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'db_monitoring_mongodb_metrics'
        indexes = [
            models.Index(fields=['server', '-timestamp']),
            models.Index(fields=['-timestamp']),
        ]
