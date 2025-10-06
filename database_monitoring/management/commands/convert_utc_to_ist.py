from django.core.management.base import BaseCommand
from django.utils import timezone
import pytz

from database_monitoring.models import SQLServerMetricHistory, SQLServerMetrics, DatabaseQuery, DatabaseMetrics

class Command(BaseCommand):
    help = 'Convert all UTC timestamps to IST (Asia/Kolkata) and store as naive datetimes'

    def handle(self, *args, **options):
        ist = pytz.timezone('Asia/Kolkata')

        # List all models/fields you want to convert
        models_and_fields = [
            (SQLServerMetricHistory, ['timestamp']),
            (SQLServerMetrics, ['timestamp']),
            (DatabaseQuery, ['first_execution', 'last_execution']),
            (DatabaseMetrics, []),  # Add fields if needed
        ]

        for model, fields in models_and_fields:
            self.stdout.write(f'Processing {model.__name__}...')
            count = 0
            for obj in model.objects.all():
                changed = False
                for field in fields:
                    dt = getattr(obj, field)
                    if dt is not None and timezone.is_aware(dt):
                        # Convert from UTC to IST, then make naive
                        dt_ist = dt.astimezone(ist).replace(tzinfo=None)
                        setattr(obj, field, dt_ist)
                        changed = True
                if changed:
                    obj.save(update_fields=fields)
                    count += 1
            self.stdout.write(self.style.SUCCESS(f'Converted {count} records in {model.__name__}'))

        self.stdout.write(self.style.SUCCESS('All timestamps converted to IST and made naive!')) 