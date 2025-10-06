#!/usr/bin/env python3
"""
Management command to completely clear ML cache and retrain models
"""
import os
import shutil
import logging
from django.core.management.base import BaseCommand
from django.conf import settings

from database_monitoring.models import DatabaseServer
from database_monitoring.ml.ml_service import MLService

logger = logging.getLogger(__name__)

class Command(BaseCommand):
    help = 'Clear all ML cache and retrain models with consistent features'

    def add_arguments(self, parser):
        parser.add_argument(
            '--server-id',
            type=str,
            help='Specific server ID to clear and retrain',
        )
        parser.add_argument(
            '--force',
            action='store_true',
            help='Force clearing without confirmation',
        )

    def handle(self, *args, **options):
        """Clear all ML models and retrain from scratch"""
        self.stdout.write(
            self.style.WARNING('🧹 Clearing ALL ML models and cache...')
        )
        
        # Get ML models directory
        ml_models_path = os.path.join(settings.BASE_DIR, 'ml_models')
        
        # Complete removal of ML models directory
        if os.path.exists(ml_models_path):
            try:
                shutil.rmtree(ml_models_path)
                self.stdout.write(
                    self.style.SUCCESS(f'🗑️ Removed entire ML models directory: {ml_models_path}')
                )
            except Exception as e:
                self.stdout.write(
                    self.style.ERROR(f'❌ Failed to remove ML models directory: {str(e)}')
                )
                return
        
        # Recreate the directory
        os.makedirs(ml_models_path, exist_ok=True)
        os.makedirs(os.path.join(ml_models_path, 'anomaly'), exist_ok=True)
        os.makedirs(os.path.join(ml_models_path, 'query_analysis'), exist_ok=True)
        os.makedirs(os.path.join(ml_models_path, 'alerts'), exist_ok=True)
        
        self.stdout.write(
            self.style.SUCCESS('✅ Recreated ML models directory structure')
        )
        
        # Get servers to retrain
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
        total_errors = 0
        
        for server in servers:
            self.stdout.write(f'\n📊 Processing server: {server.name} (ID: {server.id})')
            
            try:
                # Force fresh training with consistent features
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
                        total_errors += 1
                        self.stdout.write(
                            self.style.WARNING(f'  ⚠️ {error}')
                        )
                    
            except Exception as e:
                total_errors += 1
                self.stdout.write(
                    self.style.ERROR(f'  ❌ Error processing {server.name}: {str(e)}')
                )
        
        # Summary
        self.stdout.write(
            self.style.SUCCESS(f'\n🎯 ML Cache Clear and Retrain Complete!')
        )
        self.stdout.write(f'  • Models directory recreated: ✅')
        self.stdout.write(f'  • Models trained: {total_trained}')
        self.stdout.write(f'  • Servers processed: {servers.count()}')
        self.stdout.write(f'  • Errors encountered: {total_errors}')
        
        if total_errors == 0:
            self.stdout.write(
                self.style.SUCCESS('\n✅ All ML models should now work without feature mismatch errors!')
            )
        else:
            self.stdout.write(
                self.style.WARNING(f'\n⚠️ {total_errors} errors occurred. Check logs for details.')
            ) 