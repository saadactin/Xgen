from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import timedelta
from database_monitoring.alert_generator import AlertGenerator
from database_monitoring.models import DatabaseServer, SQLServerMetrics

class Command(BaseCommand):
    help = 'Generate alerts for all servers based on their latest metrics'

    def add_arguments(self, parser):
        parser.add_argument(
            '--server-id',
            type=int,
            help='Generate alerts for specific server ID only'
        )
        parser.add_argument(
            '--force',
            action='store_true',
            help='Force alert generation even if metrics are old'
        )
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Show what alerts would be generated without creating them'
        )

    def handle(self, *args, **options):
        server_id = options.get('server_id')
        force = options.get('force')
        dry_run = options.get('dry_run')
        
        if dry_run:
            self.stdout.write(self.style.WARNING('DRY RUN MODE - No alerts will be created'))
        
        # Get servers to process
        if server_id:
            try:
                servers = [DatabaseServer.objects.get(id=server_id)]
                self.stdout.write(f'Processing server ID {server_id}')
            except DatabaseServer.DoesNotExist:
                self.stdout.write(self.style.ERROR(f'Server with ID {server_id} not found'))
                return
        else:
            servers = DatabaseServer.objects.filter(is_active=True)
            self.stdout.write(f'Processing {servers.count()} active servers')
        
        alert_generator = AlertGenerator()
        total_alerts = 0
        
        for server in servers:
            self.stdout.write(f'\n📊 Processing {server.name}...')
            
            # Get latest metrics
            latest_metrics = SQLServerMetrics.objects.filter(
                server=server
            ).order_by('-timestamp').first()
            
            if not latest_metrics:
                self.stdout.write(self.style.WARNING(f'  ❌ No metrics found for {server.name}'))
                continue
            
            # Check if metrics are recent (within last 30 minutes unless forced)
            metrics_age = timezone.now() - latest_metrics.timestamp
            if not force and metrics_age > timedelta(minutes=30):
                self.stdout.write(
                    self.style.WARNING(
                        f'  ⚠️  Metrics are {metrics_age.total_seconds() / 60:.1f} minutes old for {server.name}'
                    )
                )
                if not dry_run:
                    self.stdout.write('  💡 Use --force to generate alerts anyway')
                continue
            
            self.stdout.write(f'  📅 Latest metrics: {latest_metrics.timestamp} ({metrics_age.total_seconds() / 60:.1f} minutes ago)')
            
            # Show current metric values
            self.stdout.write(f'  📈 Current values:')
            self.stdout.write(f'     CPU: {latest_metrics.cpu_usage_percent}%')
            if hasattr(latest_metrics, 'memory_percentage_used') and latest_metrics.memory_percentage_used:
                self.stdout.write(f'     Memory: {latest_metrics.memory_percentage_used}%')
            self.stdout.write(f'     Connections: {latest_metrics.user_connections}/{latest_metrics.max_connections}')
            self.stdout.write(f'     Buffer Cache: {latest_metrics.buffer_cache_hit_ratio}%')
            
            if not dry_run:
                # Generate alerts
                try:
                    alerts_created = alert_generator.generate_alerts_for_metrics(latest_metrics)
                    if alerts_created:
                        self.stdout.write(
                            self.style.SUCCESS(f'  ✅ Generated {len(alerts_created)} alerts')
                        )
                        for alert in alerts_created:
                            self.stdout.write(f'     - {alert.severity.upper()}: {alert.title}')
                        total_alerts += len(alerts_created)
                    else:
                        self.stdout.write(self.style.SUCCESS('  ✅ No alerts needed'))
                except Exception as e:
                    self.stdout.write(
                        self.style.ERROR(f'  ❌ Error generating alerts: {str(e)}')
                    )
            else:
                # Dry run - show what would be generated
                self.stdout.write('  🔍 Checking thresholds...')
                
                # Check CPU
                if latest_metrics.cpu_usage_percent >= 90:
                    self.stdout.write(f'     🚨 Would create CRITICAL CPU alert ({latest_metrics.cpu_usage_percent}%)')
                elif latest_metrics.cpu_usage_percent >= 80:
                    self.stdout.write(f'     ⚠️  Would create HIGH CPU alert ({latest_metrics.cpu_usage_percent}%)')
                
                # Check memory
                if hasattr(latest_metrics, 'memory_percentage_used') and latest_metrics.memory_percentage_used:
                    if latest_metrics.memory_percentage_used >= 95:
                        self.stdout.write(f'     🚨 Would create CRITICAL Memory alert ({latest_metrics.memory_percentage_used}%)')
                    elif latest_metrics.memory_percentage_used >= 85:
                        self.stdout.write(f'     ⚠️  Would create HIGH Memory alert ({latest_metrics.memory_percentage_used}%)')
                
                # Check connections
                connection_percent = (latest_metrics.user_connections / latest_metrics.max_connections) * 100
                if connection_percent >= 90:
                    self.stdout.write(f'     🚨 Would create CRITICAL Connection alert ({connection_percent:.1f}%)')
                elif connection_percent >= 80:
                    self.stdout.write(f'     ⚠️  Would create MEDIUM Connection alert ({connection_percent:.1f}%)')
                
                # Check buffer cache
                if latest_metrics.buffer_cache_hit_ratio <= 90:
                    self.stdout.write(f'     🚨 Would create CRITICAL Buffer Cache alert ({latest_metrics.buffer_cache_hit_ratio}%)')
                elif latest_metrics.buffer_cache_hit_ratio <= 95:
                    self.stdout.write(f'     ⚠️  Would create MEDIUM Buffer Cache alert ({latest_metrics.buffer_cache_hit_ratio}%)')
        
        if not dry_run:
            self.stdout.write(f'\n✅ Alert generation completed!')
            self.stdout.write(f'📊 Total alerts generated: {total_alerts}')
        else:
            self.stdout.write(f'\n🔍 Dry run completed!')
            self.stdout.write(f'💡 Run without --dry-run to actually generate alerts')
        
        # Show current alert summary
        from database_monitoring.models import DatabaseAlert
        active_alerts = DatabaseAlert.objects.filter(status='active')
        self.stdout.write(f'\n📋 Current Active Alerts: {active_alerts.count()}')
        
        if active_alerts.exists():
            for severity in ['critical', 'high', 'medium', 'low']:
                count = active_alerts.filter(severity=severity).count()
                if count > 0:
                    self.stdout.write(f'   {severity.upper()}: {count}') 