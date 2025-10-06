from django.core.management.base import BaseCommand
from django.core.management import call_command
import time
import logging

logger = logging.getLogger(__name__)

class Command(BaseCommand):
    help = 'Run continuous metric collection every 10 minutes'

    def add_arguments(self, parser):
        parser.add_argument(
            '--interval',
            type=int,
            default=600,  # 10 minutes in seconds
            help='Collection interval in seconds (default: 600)'
        )

    def handle(self, *args, **options):
        interval = options['interval']
        
        self.stdout.write(
            self.style.SUCCESS(f'Starting continuous metric collection every {interval} seconds...')
        )
        
        try:
            while True:
                self.stdout.write(f'Collecting metrics at {time.strftime("%Y-%m-%d %H:%M:%S")}...')
                
                try:
                    call_command('collect_sqlserver_metrics')
                    self.stdout.write(
                        self.style.SUCCESS('✓ Metrics collected successfully')
                    )
                except Exception as e:
                    self.stdout.write(
                        self.style.ERROR(f'✗ Error collecting metrics: {e}')
                    )
                
                self.stdout.write(f'Sleeping for {interval} seconds...')
                time.sleep(interval)
                
        except KeyboardInterrupt:
            self.stdout.write(
                self.style.WARNING('\nStopping continuous metric collection...')
            ) 