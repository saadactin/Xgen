from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import timedelta
from database_monitoring.models import DatabaseAlert, DatabaseServer, DatabaseInstance
import random

class Command(BaseCommand):
    help = 'Create sample database alerts for testing'

    def add_arguments(self, parser):
        parser.add_argument(
            '--count',
            type=int,
            default=10,
            help='Number of sample alerts to create'
        )

    def handle(self, *args, **options):
        count = options['count']
        
        # Get active servers
        servers = list(DatabaseServer.objects.filter(is_active=True))
        
        if not servers:
            self.stdout.write(
                self.style.ERROR('No active database servers found. Please add servers first.')
            )
            return
        
        databases = list(DatabaseInstance.objects.filter(server__in=servers))
        
        # Alert templates
        alert_templates = [
            {
                'alert_type': 'high_cpu',
                'title': 'High CPU Usage Detected',
                'description': 'CPU usage has exceeded the threshold of {threshold}% for more than 5 minutes.',
                'severity': 'high',
                'threshold_range': (80, 95),
                'current_range': (85, 98)
            },
            {
                'alert_type': 'memory_pressure',
                'title': 'Memory Pressure Alert',
                'description': 'Memory usage is critically high at {current}%. System may experience performance issues.',
                'severity': 'critical',
                'threshold_range': (85, 90),
                'current_range': (90, 98)
            },
            {
                'alert_type': 'connection_limit',
                'title': 'Connection Limit Approaching',
                'description': 'Current connections ({current}) are approaching the maximum limit of {threshold}.',
                'severity': 'medium',
                'threshold_range': (80, 100),
                'current_range': (85, 95)
            },
            {
                'alert_type': 'buffer_cache_low',
                'title': 'Buffer Cache Hit Ratio Low',
                'description': 'Buffer cache hit ratio has dropped to {current}%, below the recommended threshold of {threshold}%.',
                'severity': 'medium',
                'threshold_range': (90, 95),
                'current_range': (75, 89)
            },
            {
                'alert_type': 'disk_space',
                'title': 'Low Disk Space Warning',
                'description': 'Disk space for database files is running low. Only {remaining}% free space remaining.',
                'severity': 'high',
                'threshold_range': (10, 15),
                'current_range': (5, 12)
            },
            {
                'alert_type': 'deadlock',
                'title': 'Deadlock Detected',
                'description': 'Database deadlocks have been detected. Multiple queries are blocking each other.',
                'severity': 'critical',
                'threshold_range': (1, 5),
                'current_range': (2, 8)
            },
            {
                'alert_type': 'long_running_query',
                'title': 'Long Running Query Detected',
                'description': 'A query has been running for more than {threshold} minutes, potentially blocking other operations.',
                'severity': 'medium',
                'threshold_range': (15, 30),
                'current_range': (20, 45)
            },
            {
                'alert_type': 'backup_failure',
                'title': 'Backup Failure',
                'description': 'Scheduled backup has failed. Database backup integrity may be compromised.',
                'severity': 'critical',
                'threshold_range': (1, 1),
                'current_range': (1, 1)
            },
            {
                'alert_type': 'log_growth',
                'title': 'Transaction Log Growth',
                'description': 'Transaction log file has grown significantly to {current}MB, exceeding normal threshold.',
                'severity': 'medium',
                'threshold_range': (1000, 2000),
                'current_range': (1500, 3000)
            },
            {
                'alert_type': 'index_fragmentation',
                'title': 'High Index Fragmentation',
                'description': 'Index fragmentation level has reached {current}%, affecting query performance.',
                'severity': 'low',
                'threshold_range': (30, 40),
                'current_range': (35, 60)
            }
        ]
        
        created_count = 0
        
        for i in range(count):
            # Select random server and template
            server = random.choice(servers)
            template = random.choice(alert_templates)
            
            # Generate threshold and current values
            threshold = random.uniform(*template['threshold_range'])
            current = random.uniform(*template['current_range'])
            
            # Select random database (optional)
            database = None
            if databases and random.choice([True, False]):
                server_databases = [db for db in databases if db.server == server]
                if server_databases:
                    database = random.choice(server_databases)
            
            # Generate description with values
            description = template['description'].format(
                threshold=f"{threshold:.1f}",
                current=f"{current:.1f}",
                remaining=f"{current:.1f}"
            )
            
            # Random status distribution
            status_choices = ['active', 'acknowledged', 'resolved']
            status_weights = [0.6, 0.3, 0.1]  # 60% active, 30% acknowledged, 10% resolved
            status = random.choices(status_choices, weights=status_weights)[0]
            
            # Create alert
            alert = DatabaseAlert.objects.create(
                server=server,
                database=database,
                alert_type=template['alert_type'],
                severity=template['severity'],
                status=status,
                title=template['title'],
                description=description,
                threshold_value=threshold,
                current_value=current,
                created_at=timezone.now() - timedelta(
                    minutes=random.randint(0, 1440)  # Random time within last 24 hours
                )
            )
            
            # If acknowledged or resolved, set additional fields
            if status in ['acknowledged', 'resolved']:
                # Find a user to assign (if available)
                from django.contrib.auth import get_user_model
                User = get_user_model()
                users = list(User.objects.filter(is_active=True))
                
                if users:
                    user = random.choice(users)
                    
                    if status == 'acknowledged':
                        alert.acknowledged_by = user
                        alert.acknowledged_at = alert.created_at + timedelta(
                            minutes=random.randint(5, 60)
                        )
                    
                    elif status == 'resolved':
                        alert.acknowledged_by = user
                        alert.acknowledged_at = alert.created_at + timedelta(
                            minutes=random.randint(5, 30)
                        )
                        alert.resolved_by = user
                        alert.resolved_at = alert.acknowledged_at + timedelta(
                            minutes=random.randint(10, 120)
                        )
                        alert.resolution_notes = f"Resolved {template['alert_type']} issue through system optimization."
                    
                    alert.save()
            
            created_count += 1
            
            self.stdout.write(
                f"Created {alert.severity} alert: {alert.title} for {server.name}"
            )
        
        self.stdout.write(
            self.style.SUCCESS(
                f'\nSuccessfully created {created_count} sample database alerts.'
            )
        )
        
        # Show summary
        active_alerts = DatabaseAlert.objects.filter(status='active').count()
        acknowledged_alerts = DatabaseAlert.objects.filter(status='acknowledged').count()
        resolved_alerts = DatabaseAlert.objects.filter(status='resolved').count()
        
        self.stdout.write(
            f'\nAlert Summary:'
        )
        self.stdout.write(f'  Active: {active_alerts}')
        self.stdout.write(f'  Acknowledged: {acknowledged_alerts}')
        self.stdout.write(f'  Resolved: {resolved_alerts}')
        self.stdout.write(f'  Total: {active_alerts + acknowledged_alerts + resolved_alerts}') 