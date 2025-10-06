from django.core.management.base import BaseCommand
from django.utils import timezone
from monitoring.models import User, Alert, SystemMetrics, UserActivity
import random

class Command(BaseCommand):
    help = 'Populate the database with sample data for testing'

    def handle(self, *args, **options):
        self.stdout.write('Creating sample data...')
        
        # Create sample users
        self.create_sample_users()
        
        # Create sample alerts
        self.create_sample_alerts()
        
        # Create sample system metrics
        self.create_sample_metrics()
        
        # Create sample user activities
        self.create_sample_activities()
        
        self.stdout.write(
            self.style.SUCCESS('Successfully created sample data!')
        )

    def create_sample_users(self):
        # Sample users with different roles
        users_data = [
            {
                'username': 'manager1',
                'email': 'manager1@company.com',
                'first_name': 'John',
                'last_name': 'Manager',
                'role': 'manager',
                'department': 'IT Operations',
                'phone_number': '+1-555-0101'
            },
            {
                'username': 'operator1',
                'email': 'operator1@company.com',
                'first_name': 'Sarah',
                'last_name': 'Smith',
                'role': 'operator',
                'department': 'Network Operations',
                'phone_number': '+1-555-0102'
            },
            {
                'username': 'operator2',
                'email': 'operator2@company.com',
                'first_name': 'Mike',
                'last_name': 'Johnson',
                'role': 'operator',
                'department': 'System Administration',
                'phone_number': '+1-555-0103'
            },
            {
                'username': 'viewer1',
                'email': 'viewer1@company.com',
                'first_name': 'Lisa',
                'last_name': 'Davis',
                'role': 'viewer',
                'department': 'Reporting',
                'phone_number': '+1-555-0104'
            },
            {
                'username': 'viewer2',
                'email': 'viewer2@company.com',
                'first_name': 'Tom',
                'last_name': 'Wilson',
                'role': 'viewer',
                'department': 'Business Intelligence',
                'phone_number': '+1-555-0105'
            }
        ]
        
        for user_data in users_data:
            if not User.objects.filter(username=user_data['username']).exists():
                user = User.objects.create_user(
                    username=user_data['username'],
                    email=user_data['email'],
                    password='password123',
                    first_name=user_data['first_name'],
                    last_name=user_data['last_name'],
                    role=user_data['role'],
                    department=user_data['department'],
                    phone_number=user_data['phone_number']
                )
                self.stdout.write(f'Created user: {user.username} ({user.role})')

    def create_sample_alerts(self):
        alert_data = [
            {
                'title': 'High CPU Usage on Web Server',
                'message': 'CPU usage has exceeded 85% for the past 10 minutes on web-server-01',
                'level': 'warning',
                'server_name': 'web-server-01'
            },
            {
                'title': 'Disk Space Critical on Database Server',
                'message': 'Disk usage is at 95% capacity on db-server-01. Immediate action required.',
                'level': 'critical',
                'server_name': 'db-server-01'
            },
            {
                'title': 'Memory Usage High on Application Server',
                'message': 'Memory usage has reached 80% on app-server-02',
                'level': 'warning',
                'server_name': 'app-server-02'
            },
            {
                'title': 'Network Latency Detected',
                'message': 'High network latency detected on router-gateway-01',
                'level': 'error',
                'server_name': 'router-gateway-01'
            },
            {
                'title': 'Backup Process Completed',
                'message': 'Daily backup process completed successfully',
                'level': 'info',
                'server_name': 'backup-server-01'
            },
            {
                'title': 'SSL Certificate Expiring Soon',
                'message': 'SSL certificate for web-server-02 will expire in 7 days',
                'level': 'warning',
                'server_name': 'web-server-02'
            }
        ]
        
        for alert in alert_data:
            if not Alert.objects.filter(title=alert['title']).exists():
                Alert.objects.create(**alert)
                self.stdout.write(f'Created alert: {alert["title"]}')

    def create_sample_metrics(self):
        servers = ['web-server-01', 'web-server-02', 'db-server-01', 'app-server-01', 'app-server-02']
        
        # Create metrics for the past 24 hours
        for i in range(24):
            timestamp = timezone.now() - timezone.timedelta(hours=i)
            
            for server in servers:
                cpu_usage = random.uniform(20, 90)
                memory_usage = random.uniform(30, 85)
                disk_usage = random.uniform(40, 95)
                network_in = random.uniform(100, 1000)
                network_out = random.uniform(50, 800)
                
                SystemMetrics.objects.create(
                    server_name=server,
                    cpu_usage=cpu_usage,
                    memory_usage=memory_usage,
                    disk_usage=disk_usage,
                    network_in=network_in,
                    network_out=network_out,
                    timestamp=timestamp
                )
        
        self.stdout.write(f'Created {24 * len(servers)} system metrics records')

    def create_sample_activities(self):
        # Get some users for activities
        users = User.objects.all()[:3]
        
        activities = [
            'User logged in',
            'User logged out',
            'Viewed system dashboard',
            'Acknowledged alert: High CPU Usage',
            'Created new user account',
            'Updated user permissions',
            'Viewed system metrics',
            'Exported system report'
        ]
        
        for user in users:
            for i in range(5):
                timestamp = timezone.now() - timezone.timedelta(hours=random.randint(1, 48))
                activity = random.choice(activities)
                
                UserActivity.objects.create(
                    user=user,
                    action=activity,
                    ip_address=f'192.168.1.{random.randint(1, 254)}',
                    user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
                    timestamp=timestamp
                )
        
        self.stdout.write(f'Created user activity records') 