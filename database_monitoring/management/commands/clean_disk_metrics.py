from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import timedelta
from database_monitoring.models import DiskSpaceMetrics
import logging

logger = logging.getLogger(__name__)

class Command(BaseCommand):
    help = 'Clean up old disk space metrics data'

    def add_arguments(self, parser):
        parser.add_argument(
            '--days',
            type=int,
            default=7,
            help='Keep data from the last N days (default: 7)'
        )
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Show what would be deleted without actually deleting'
        )

    def handle(self, *args, **options):
        days = options['days']
        dry_run = options['dry_run']
        
        cutoff_date = timezone.now() - timedelta(days=days)
        
        # Get metrics to be deleted
        old_metrics = DiskSpaceMetrics.objects.filter(timestamp__lt=cutoff_date)
        count = old_metrics.count()
        
        if dry_run:
            self.stdout.write(
                self.style.WARNING(
                    f'Would delete {count} disk metrics records older than {cutoff_date}'
                )
            )
            return
        
        # Delete old metrics
        deleted_count, _ = old_metrics.delete()
        
        self.stdout.write(
            self.style.SUCCESS(
                f'Successfully deleted {deleted_count} disk metrics records older than {cutoff_date}'
            )
        ) 