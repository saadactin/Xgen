from django.core.management.base import BaseCommand
from django.utils import timezone
from django.db import transaction
from monitoring.models import SystemMetrics, Alert, User
from database_monitoring.models import DatabaseServer, DatabaseAlert
import psutil
import os
from datetime import datetime, timedelta

class Command(BaseCommand):
    help = 'Monitor disk usage and create alerts for low disk space'

    def add_arguments(self, parser):
        parser.add_argument(
            '--threshold',
            type=float,
            default=85.0,
            help='Disk usage threshold percentage (default: 85.0)'
        )
        parser.add_argument(
            '--critical-threshold',
            type=float,
            default=95.0,
            help='Critical disk usage threshold percentage (default: 95.0)'
        )
        parser.add_argument(
            '--check-interval',
            type=int,
            default=300,
            help='Check interval in seconds (default: 300)'
        )

    def handle(self, *args, **options):
        threshold = options['threshold']
        critical_threshold = options['critical_threshold']
        check_interval = options['check_interval']

        self.stdout.write(
            self.style.SUCCESS(
                f'Starting disk usage monitoring with thresholds: Warning={threshold}%, Critical={critical_threshold}%'
            )
        )

        try:
            self.monitor_disk_usage(threshold, critical_threshold)
            self.stdout.write(
                self.style.SUCCESS('Disk usage monitoring completed successfully')
            )
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'Error during disk usage monitoring: {e}')
            )

    def monitor_disk_usage(self, warning_threshold, critical_threshold):
        """Monitor disk usage and create alerts"""
        
        # Get all disk partitions
        disk_partitions = psutil.disk_partitions()
        
        for partition in disk_partitions:
            try:
                # Skip certain filesystem types
                if partition.fstype in ['tmpfs', 'devtmpfs', 'sysfs', 'proc']:
                    continue
                
                # Get disk usage for this partition
                disk_usage = psutil.disk_usage(partition.mountpoint)
                usage_percent = (disk_usage.used / disk_usage.total) * 100
                
                # Create system metrics record
                self.create_system_metrics(partition.device, partition.mountpoint, usage_percent)
                
                # Check if we need to create alerts
                if usage_percent >= critical_threshold:
                    self.create_disk_alert(
                        partition.device, 
                        partition.mountpoint, 
                        usage_percent, 
                        'critical',
                        f"Critical disk usage on {partition.mountpoint} ({partition.device})"
                    )
                elif usage_percent >= warning_threshold:
                    self.create_disk_alert(
                        partition.device, 
                        partition.mountpoint, 
                        usage_percent, 
                        'warning',
                        f"High disk usage on {partition.mountpoint} ({partition.device})"
                    )
                
                self.stdout.write(
                    f"Partition: {partition.mountpoint} ({partition.device}) - "
                    f"Usage: {usage_percent:.1f}% "
                    f"({self.format_bytes(disk_usage.used)} / {self.format_bytes(disk_usage.total)})"
                )
                
            except PermissionError:
                self.stdout.write(
                    self.style.WARNING(f"Permission denied accessing {partition.mountpoint}")
                )
            except Exception as e:
                self.stdout.write(
                    self.style.ERROR(f"Error monitoring {partition.mountpoint}: {e}")
                )

    def create_system_metrics(self, device, mountpoint, disk_usage_percent):
        """Create system metrics record for disk usage"""
        try:
            # Get other system metrics
            cpu_percent = psutil.cpu_percent(interval=0.1)
            memory = psutil.virtual_memory()
            
            # Create or update system metrics
            SystemMetrics.objects.create(
                server_name=f"{os.uname().nodename}-{mountpoint.replace('/', '_')}",
                cpu_usage=cpu_percent,
                memory_usage=memory.percent,
                disk_usage=disk_usage_percent,
                network_in=0,  # We'll focus on disk usage for now
                network_out=0,
                is_active=True
            )
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f"Error creating system metrics: {e}")
            )

    def create_disk_alert(self, device, mountpoint, usage_percent, level, title):
        """Create disk usage alert"""
        try:
            # Check if we already have a recent alert for this partition
            recent_alert = Alert.objects.filter(
                title__icontains=mountpoint,
                level=level,
                resolved_at__isnull=True,
                created_at__gte=timezone.now() - timedelta(hours=1)
            ).first()
            
            if recent_alert:
                # Update existing alert
                recent_alert.message = f"Disk usage on {mountpoint} ({device}) is at {usage_percent:.1f}%. "
                if level == 'critical':
                    recent_alert.message += "IMMEDIATE ACTION REQUIRED!"
                else:
                    recent_alert.message += "Consider cleaning up disk space."
                recent_alert.save()
                self.stdout.write(
                    self.style.WARNING(f"Updated existing {level} alert for {mountpoint}")
                )
            else:
                # Create new alert
                message = f"Disk usage on {mountpoint} ({device}) is at {usage_percent:.1f}%. "
                if level == 'critical':
                    message += "IMMEDIATE ACTION REQUIRED! Server may become unresponsive."
                else:
                    message += "Consider cleaning up disk space to prevent issues."
                
                Alert.objects.create(
                    title=title,
                    message=message,
                    level=level,
                    server_name=f"{os.uname().nodename}-{mountpoint.replace('/', '_')}"
                )
                
                self.stdout.write(
                    self.style.ERROR(f"Created {level} alert for {mountpoint} ({usage_percent:.1f}%)")
                )
                
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f"Error creating disk alert: {e}")
            )

    def format_bytes(self, bytes_value):
        """Format bytes to human readable format"""
        for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
            if bytes_value < 1024.0:
                return f"{bytes_value:.1f} {unit}"
            bytes_value /= 1024.0
        return f"{bytes_value:.1f} PB" 