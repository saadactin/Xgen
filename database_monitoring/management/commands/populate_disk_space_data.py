from django.core.management.base import BaseCommand
from django.utils import timezone
from database_monitoring.models import DatabaseServer, DiskSpaceMetrics
from datetime import timedelta
import random

class Command(BaseCommand):
    help = 'Populate sample disk space data for testing historical views'

    def add_arguments(self, parser):
        parser.add_argument(
            '--server-id',
            type=str,
            help='Specific server ID to populate data for'
        )
        parser.add_argument(
            '--days',
            type=int,
            default=7,
            help='Number of days of data to generate (default: 7)'
        )

    def handle(self, *args, **options):
        server_id = options.get('server_id')
        days = options.get('days')
        
        # Get servers
        if server_id:
            try:
                servers = [DatabaseServer.objects.get(id=server_id)]
            except DatabaseServer.DoesNotExist:
                self.stdout.write(
                    self.style.ERROR(f'Server with ID {server_id} not found')
                )
                return
        else:
            servers = DatabaseServer.objects.filter(is_active=True)
        
        if not servers:
            self.stdout.write(
                self.style.WARNING('No active servers found')
            )
            return
        
        self.stdout.write(
            self.style.SUCCESS(f'Generating {days} days of disk space data for {len(servers)} server(s)')
        )
        
        # Sample drive configurations
        drive_configs = [
            {'drive': 'C:', 'total_gb': 500, 'is_system': True, 'is_db': False},
            {'drive': 'D:', 'total_gb': 1000, 'is_system': False, 'is_db': True},
            {'drive': 'E:', 'total_gb': 2000, 'is_system': False, 'is_db': False},
        ]
        
        # Generate data for each server
        for server in servers:
            self.stdout.write(f'Generating data for server: {server.name}')
            
            # Generate data for each drive
            for drive_config in drive_configs:
                drive = drive_config['drive']
                total_gb = drive_config['total_gb']
                
                # Generate historical data points
                for day in range(days):
                    for hour in range(24):
                        # Create timestamp
                        timestamp = timezone.now() - timedelta(days=day, hours=hour)
                        
                        # Generate realistic usage patterns
                        base_usage = random.uniform(60, 85)  # Base usage between 60-85%
                        
                        # Add some variation based on time of day
                        if 9 <= hour <= 17:  # Business hours
                            usage_variation = random.uniform(-5, 10)
                        else:  # Off hours
                            usage_variation = random.uniform(-10, 5)
                        
                        used_percent = max(10, min(95, base_usage + usage_variation))
                        free_percent = 100 - used_percent
                        
                        # Calculate GB values
                        used_gb = (total_gb * used_percent) / 100
                        available_gb = total_gb - used_gb
                        
                        # Create disk space metrics record
                        DiskSpaceMetrics.objects.create(
                            server=server,
                            drive_letter=drive,
                            volume_mount_point=drive,
                            file_system_type='NTFS',
                            total_space_gb=total_gb,
                            available_space_gb=available_gb,
                            used_space_gb=used_gb,
                            used_percent=used_percent,
                            free_percent=free_percent,
                            is_system_drive=drive_config['is_system'],
                            is_database_drive=drive_config['is_db'],
                            timestamp=timestamp
                        )
                
                self.stdout.write(f'  - Generated data for drive {drive}')
        
        total_records = DiskSpaceMetrics.objects.count()
        self.stdout.write(
 