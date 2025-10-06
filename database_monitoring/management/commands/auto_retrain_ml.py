"""
Auto ML Model Retraining Command

This command automatically checks and retrains ML models for all active database servers.
Can be run as a cron job or scheduled task for fully automated ML model maintenance.

Usage:
    python manage.py auto_retrain_ml
    python manage.py auto_retrain_ml --force-all
    python manage.py auto_retrain_ml --server-id 123
"""

from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone
from datetime import timedelta
import logging

from database_monitoring.models import DatabaseServer
from database_monitoring.ml.ml_service import MLService

logger = logging.getLogger(__name__)

class Command(BaseCommand):
    help = 'Automatically retrain ML models for database servers'

    def add_arguments(self, parser):
        parser.add_argument(
            '--server-id',
            type=str,
            help='Specific server ID to retrain models for',
        )
        parser.add_argument(
            '--force-all',
            action='store_true',
            help='Force retrain all models regardless of age',
        )
        parser.add_argument(
            '--max-age-days',
            type=int,
            default=7,
            help='Maximum age in days before retraining (default: 7)',
        )
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Show what would be retrained without actually doing it',
        )

    def handle(self, *args, **options):
        try:
            self.stdout.write("🤖 Starting Auto ML Model Retraining...")
            
            # Get servers to process
            if options['server_id']:
                servers = DatabaseServer.objects.filter(id=options['server_id'])
                if not servers.exists():
                    raise CommandError(f"Server with ID {options['server_id']} not found")
            else:
                # Only process online servers with recent activity
                cutoff_time = timezone.now() - timedelta(days=30)
                servers = DatabaseServer.objects.filter(
                    status='online'
                ).exclude(
                    # Skip servers with no recent metrics
                    sqlserver_metrics__isnull=True
                ).distinct()
            
            if not servers.exists():
                self.stdout.write(self.style.WARNING("No servers found for retraining"))
                return
            
            ml_service = MLService()
            total_servers = len(servers)
            processed_servers = 0
            total_models_retrained = 0
            
            self.stdout.write(f"📊 Processing {total_servers} server(s)...")
            
            for server in servers:
                try:
                    self.stdout.write(f"\n🔍 Checking server: {server.name} (ID: {server.id})")
                    
                    if options['dry_run']:
                        self.stdout.write("   [DRY RUN MODE - No actual retraining]")
                    
                    # Check if server has enough data
                    metrics_count = server.sqlserver_metrics.count()
                    queries_count = server.queries.count()
                    
                    if metrics_count < 50:
                        self.stdout.write(f"   ⚠️  Skipping - insufficient metrics data ({metrics_count} < 50)")
                        continue
                    
                    if options['force_all']:
                        # Force retrain all models
                        self.stdout.write("   🔄 Force retraining all models...")
                        if not options['dry_run']:
                            results = ml_service.initialize_ml_for_server(server, force_retrain=True)
                            models_trained = len(results.get('models_trained', []))
                            total_models_retrained += models_trained
                            self.stdout.write(f"   ✅ Retrained {models_trained} models")
                            if results.get('errors'):
                                for error in results['errors']:
                                    self.stdout.write(f"   ❌ Error: {error}")
                    else:
                        # Check if models need retraining
                        self.stdout.write("   🔍 Checking model freshness...")
                        if not options['dry_run']:
                            retrain_results = ml_service.retrain_models_if_needed(server)
                            models_retrained = len(retrain_results.get('models_retrained', []))
                            models_skipped = len(retrain_results.get('models_skipped', []))
                            
                            if models_retrained > 0:
                                total_models_retrained += models_retrained
                                self.stdout.write(f"   ✅ Retrained {models_retrained} models")
                                for model in retrain_results['models_retrained']:
                                    self.stdout.write(f"      - {model}")
                            
                            if models_skipped > 0:
                                self.stdout.write(f"   ⏭️  Skipped {models_skipped} models (still fresh)")
                        else:
                            self.stdout.write("   📋 Would check model ages and retrain if needed")
                    
                    processed_servers += 1
                    
                except Exception as e:
                    self.stdout.write(f"   ❌ Error processing {server.name}: {str(e)}")
                    logger.error(f"Error in auto-retrain for server {server.name}: {str(e)}")
            
            # Summary
            self.stdout.write(f"\n📈 Auto-Retraining Summary:")
            self.stdout.write(f"   • Servers processed: {processed_servers}/{total_servers}")
            self.stdout.write(f"   • Total models retrained: {total_models_retrained}")
            
            if options['dry_run']:
                self.stdout.write(f"\n💡 This was a dry run. Use without --dry-run to actually retrain models.")
            else:
                self.stdout.write(f"\n✅ Auto-retraining completed successfully!")
            
            # Provide scheduling suggestion
            if not options['dry_run'] and processed_servers > 0:
                self.stdout.write(f"\n🕒 Scheduling Suggestion:")
                self.stdout.write(f"   Add this to your cron job to run daily:")
                self.stdout.write(f"   0 2 * * * cd /path/to/actmon && python manage.py auto_retrain_ml")
            
        except Exception as e:
            logger.error(f"Error in auto_retrain_ml command: {str(e)}")
            raise CommandError(f"Auto-retraining failed: {str(e)}") 