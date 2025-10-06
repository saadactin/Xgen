#!/usr/bin/env python3
"""
Management command to clean incompatible ML models and force retraining
"""
import os
import glob
import logging
from django.core.management.base import BaseCommand
from django.conf import settings

from database_monitoring.models import DatabaseServer
from database_monitoring.ml.ml_service import MLService

logger = logging.getLogger(__name__)

class Command(BaseCommand):
    help = 'Clean incompatible ML models and force retraining'

    def add_arguments(self, parser):
        parser.add_argument(
            '--server-id',
            type=str,
            help='Specific server ID to clean models for',
        )
        parser.add_argument(
            '--force',
            action='store_true',
            help='Force deletion of all models without confirmation',
        )

    def handle(self, *args, **options):
        """Clean incompatible models and retrain"""
        self.stdout.write(
            self.style.WARNING('🧹 Cleaning incompatible ML models...')
        )
        
        # Get ML models directory
        ml_models_path = os.path.join(settings.BASE_DIR, 'ml_models')
        if not os.path.exists(ml_models_path):
            self.stdout.write(
                self.style.ERROR('❌ ML models directory not found')
            )
            return
        
        # Find all .joblib files
        pattern = os.path.join(ml_models_path, '**', '*.joblib')
        model_files = glob.glob(pattern, recursive=True)
        
        if not model_files:
            self.stdout.write(
                self.style.SUCCESS('✅ No model files found to clean')
            )
            return
        
        # Show files to be deleted
        self.stdout.write(f'\n📂 Found {len(model_files)} model files:')
        for file in model_files:
            rel_path = os.path.relpath(file, settings.BASE_DIR)
            self.stdout.write(f'  • {rel_path}')
        
        # Force deletion for now to resolve the issue
        deleted_count = 0
        for file in model_files:
            try:
                os.remove(file)
                deleted_count += 1
                self.stdout.write(f'🗑️ Deleted: {os.path.basename(file)}')
            except Exception as e:
                self.stdout.write(
                    self.style.ERROR(f'❌ Failed to delete {file}: {str(e)}')
                )
        
        self.stdout.write(
            self.style.SUCCESS(f'\n✅ Deleted {deleted_count} model files')
        )
        
        # Retrain models
        servers = DatabaseServer.objects.filter(status='online')
        if options['server_id']:
            servers = servers.filter(id=options['server_id'])
        
        if not servers.exists():
            self.stdout.write(
                self.style.WARNING('⚠️ No servers found for retraining')
            )
            return
        
        self.stdout.write(f'\n🤖 Retraining models for {servers.count()} server(s)...')
        
        ml_service = MLService()
        total_trained = 0
        
        for server in servers:
            self.stdout.write(f'\n📊 Processing server: {server.name} (ID: {server.id})')
            
            try:
                # Use the proper ML initialization method
                result = ml_service.initialize_ml_for_server(server, force_retrain=True)
                
                if result.get('models_trained'):
                    trained_models = result['models_trained']
                    total_trained += len(trained_models)
                    self.stdout.write(
                        self.style.SUCCESS(f'  ✅ Trained models: {", ".join(trained_models)}')
                    )
                else:
                    self.stdout.write(
                        self.style.WARNING(f'  ⚠️ No models trained for {server.name}')
                    )
                
                # Show any errors that occurred
                if result.get('errors'):
                    for error in result['errors']:
                        self.stdout.write(
                            self.style.WARNING(f'  ⚠️ {error}')
                        )
                    
            except Exception as e:
                self.stdout.write(
                    self.style.ERROR(f'  ❌ Error processing {server.name}: {str(e)}')
                )
        
        # Summary
        self.stdout.write(
            self.style.SUCCESS(f'\n🎯 Cleanup and Retraining Complete!')
        )
        self.stdout.write(f'  • Files deleted: {deleted_count}')
        self.stdout.write(f'  • Models retrained: {total_trained}')
        self.stdout.write(f'  • Servers processed: {servers.count()}') 