"""
Django management command to train ML models for database monitoring

Usage:
python manage.py train_ml_models --server-id 123
python manage.py train_ml_models --all-servers
python manage.py train_ml_models --retrain-existing
"""

from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone
from database_monitoring.models import DatabaseServer
from database_monitoring.ml.ml_service import MLService
import logging

logger = logging.getLogger(__name__)

class Command(BaseCommand):
    help = 'Train ML models for database monitoring'

    def add_arguments(self, parser):
        parser.add_argument(
            '--server-id',
            type=str,
            help='Train models for specific server ID'
        )
        parser.add_argument(
            '--all-servers',
            action='store_true',
            help='Train models for all servers'
        )
        parser.add_argument(
            '--retrain-existing',
            action='store_true',
            help='Retrain existing models even if they are recent'
        )
        parser.add_argument(
            '--model-types',
            nargs='+',
            choices=['forecasting', 'anomaly', 'query', 'all'],
            default=['all'],
            help='Specify which model types to train'
        )

    def handle(self, *args, **options):
        self.stdout.write(
            self.style.SUCCESS('🤖 Starting ML model training...')
        )
        
        ml_service = MLService()
        
        # Determine which servers to process
        servers = self.get_servers_to_process(options)
        
        if not servers:
            raise CommandError('No servers found to process')
        
        self.stdout.write(f'Processing {len(servers)} servers...')
        
        overall_results = {
            'servers_processed': 0,
            'models_trained': 0,
            'errors': 0,
            'details': []
        }
        
        for server in servers:
            self.stdout.write(f'\n📊 Processing server: {server.name} (ID: {server.id})')
            
            try:
                # Initialize/train ML models for this server
                results = ml_service.initialize_ml_for_server(
                    server, 
                    force_retrain=options['retrain_existing']
                )
                
                overall_results['servers_processed'] += 1
                overall_results['models_trained'] += len(results.get('models_trained', []))
                overall_results['errors'] += len(results.get('errors', []))
                overall_results['details'].append(results)
                
                # Display results for this server
                if results.get('models_trained'):
                    self.stdout.write(
                        self.style.SUCCESS(
                            f'  ✅ Trained models: {", ".join(results["models_trained"])}'
                        )
                    )
                
                if results.get('errors'):
                    for error in results['errors']:
                        self.stdout.write(
                            self.style.WARNING(f'  ⚠️ {error}')
                        )
                
            except Exception as e:
                self.stdout.write(
                    self.style.ERROR(f'  ❌ Error processing {server.name}: {str(e)}')
                )
                overall_results['errors'] += 1
        
        # Display final summary
        self.stdout.write('\n' + '='*60)
        self.stdout.write(
            self.style.SUCCESS(
                f'🎯 ML Training Summary:\n'
                f'  • Servers processed: {overall_results["servers_processed"]}\n'
                f'  • Models trained: {overall_results["models_trained"]}\n'
                f'  • Errors encountered: {overall_results["errors"]}'
            )
        )
        
        if overall_results['errors'] > 0:
            self.stdout.write(
                self.style.WARNING(
                    f'\n⚠️ {overall_results["errors"]} errors occurred during training. '
                    'Check logs for details.'
                )
            )
        else:
            self.stdout.write(
                self.style.SUCCESS('\n🎉 All models trained successfully!')
            )

    def get_servers_to_process(self, options):
        """Determine which servers to process based on options"""
        if options['server_id']:
            try:
                server = DatabaseServer.objects.get(id=options['server_id'])
                return [server]
            except DatabaseServer.DoesNotExist:
                raise CommandError(f'Server with ID {options["server_id"]} not found')
        
        elif options['all_servers']:
            servers = DatabaseServer.objects.filter(status='online')
            return list(servers)
        
        else:
            # Interactive mode - ask user to select
            servers = DatabaseServer.objects.filter(status='online')
            
            if not servers:
                raise CommandError('No online servers found')
            
            self.stdout.write('\nAvailable servers:')
            for i, server in enumerate(servers, 1):
                self.stdout.write(f'  {i}. {server.name} ({server.hostname}:{server.port})')
            
            self.stdout.write('\nOptions:')
            self.stdout.write('  • Enter server numbers (comma-separated): 1,2,3')
            self.stdout.write('  • Enter "all" for all servers')
            self.stdout.write('  • Enter "quit" to exit')
            
            choice = input('\nYour choice: ').strip().lower()
            
            if choice == 'quit':
                raise CommandError('Cancelled by user')
            elif choice == 'all':
                return list(servers)
            else:
                try:
                    indices = [int(x.strip()) - 1 for x in choice.split(',')]
                    selected_servers = [servers[i] for i in indices if 0 <= i < len(servers)]
                    if not selected_servers:
                        raise CommandError('No valid servers selected')
                    return selected_servers
                except (ValueError, IndexError):
                    raise CommandError('Invalid selection. Please enter valid server numbers.')
        
        return [] 