#!/usr/bin/env python3
"""
Management command to fix ML compatibility issues
Handles feature mismatches, schema changes, and model retraining
"""
import os
import logging
from django.core.management.base import BaseCommand
from django.conf import settings

from database_monitoring.models import DatabaseServer
from database_monitoring.ml.ml_service import MLService
from database_monitoring.ml.forecasting import PerformanceForecaster

logger = logging.getLogger(__name__)

class Command(BaseCommand):
    help = 'Fix ML compatibility issues and retrain incompatible models'

    def add_arguments(self, parser):
        parser.add_argument(
            '--server-id',
            type=str,
            help='Specific server ID to fix',
        )
        parser.add_argument(
            '--force-retrain',
            action='store_true',
            help='Force retrain all models regardless of compatibility',
        )
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Show what would be fixed without actually doing it',
        )

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS("🔧 Starting ML Compatibility Fix..."))
        
        # Get servers to process
        servers = DatabaseServer.objects.all()
        if options['server_id']:
            servers = servers.filter(id=options['server_id'])
        
        if not servers.exists():
            self.stdout.write(self.style.ERROR("❌ No servers found"))
            return
        
        self.stdout.write(f"📊 Processing {servers.count()} server(s)...")
        
        # Initialize services
        ml_service = MLService()
        forecaster = PerformanceForecaster()
        
        total_issues = 0
        total_fixed = 0
        
        for server in servers:
            self.stdout.write(f"\n🔍 Checking server: {server.name} (ID: {server.id})")
            
            # Check for feature compatibility issues
            issues_found = self.check_feature_compatibility(server, forecaster)
            total_issues += issues_found
            
            if issues_found > 0 or options['force_retrain']:
                if not options['dry_run']:
                    fixed = self.fix_server_models(server, ml_service, forecaster, options['force_retrain'])
                    total_fixed += fixed
                    self.stdout.write(f"   ✅ Fixed {fixed} issues")
                else:
                    self.stdout.write(f"   🔍 Would fix {issues_found} issues (dry run)")
            else:
                self.stdout.write(f"   ✅ No compatibility issues found")
        
        self.stdout.write(f"\n🎯 ML Compatibility Fix Complete!")
        self.stdout.write(f"  • Issues found: {total_issues}")
        self.stdout.write(f"  • Issues fixed: {total_fixed}")
        self.stdout.write(f"  • Servers processed: {servers.count()}")
        
        if options['dry_run']:
            self.stdout.write(self.style.WARNING("  • This was a dry run - no actual changes made"))

    def check_feature_compatibility(self, server, forecaster):
        """Check for feature compatibility issues"""
        issues = 0
        metrics_to_check = ['cpu_usage_percent', 'memory_usage_percent', 'user_connections']
        
        for metric in metrics_to_check:
            try:
                # Try to load the model
                model_loaded = forecaster.load_model(server.id, metric)
                
                if model_loaded:
                    # Get recent data to check compatibility
                    from database_monitoring.models import SqlServerMetrics
                    recent_metrics = SqlServerMetrics.objects.filter(
                        server=server
                    ).order_by('-created_at')[:50]
                    
                    if recent_metrics.exists():
                        # Convert to DataFrame
                        import pandas as pd
                        data = []
                        for m in recent_metrics:
                            data.append({
                                'timestamp': m.created_at,
                                'cpu_usage_percent': m.cpu_usage_percent,
                                'memory_usage_percent': getattr(m, 'memory_usage_percent', 0),
                                'user_connections': m.user_connections,
                            })
                        
                        df = pd.DataFrame(data)
                        
                        # Try to prepare features
                        try:
                            prepared_df, feature_cols = forecaster.prepare_features(df, metric)
                            
                            # Check compatibility
                            compatible, reason = forecaster.check_feature_compatibility(
                                server.id, metric, feature_cols
                            )
                            
                            if not compatible:
                                self.stdout.write(f"   ⚠️ {metric}: {reason}")
                                issues += 1
                            else:
                                self.stdout.write(f"   ✅ {metric}: Compatible")
                                
                        except Exception as feature_error:
                            self.stdout.write(f"   ❌ {metric}: Feature preparation failed - {str(feature_error)}")
                            issues += 1
                else:
                    self.stdout.write(f"   📂 {metric}: No model found")
                    issues += 1
                    
            except Exception as e:
                self.stdout.write(f"   ❌ {metric}: Check failed - {str(e)}")
                issues += 1
        
        return issues

    def fix_server_models(self, server, ml_service, forecaster, force_retrain=False):
        """Fix models for a specific server"""
        fixed = 0
        
        try:
            if force_retrain:
                self.stdout.write(f"   🔄 Force retraining all models...")
                # Clean all models for this server
                cleaned = forecaster.clean_incompatible_models(server.id)
                self.stdout.write(f"   🗑️ Cleaned {cleaned} old model files")
            
            # Initialize ML for the server (this will retrain as needed)
            result = ml_service.initialize_ml_for_server(server, force_retrain=force_retrain)
            
            models_trained = len(result.get('models_trained', []))
            errors = len(result.get('errors', []))
            
            if models_trained > 0:
                self.stdout.write(f"   ✅ Trained {models_trained} models")
                fixed += models_trained
                
                # List the trained models
                for model in result.get('models_trained', []):
                    self.stdout.write(f"      • {model}")
            
            if errors > 0:
                self.stdout.write(f"   ⚠️ {errors} training errors occurred:")
                for error in result.get('errors', []):
                    self.stdout.write(f"      • {error}")
            
            # Test the models to ensure they work
            self.test_models(server, ml_service)
                    
        except Exception as e:
            self.stdout.write(f"   ❌ Failed to fix models: {str(e)}")
            logger.error(f"Failed to fix models for {server.name}: {str(e)}")
        
        return fixed

    def test_models(self, server, ml_service):
        """Test that the models work correctly"""
        try:
            # Test forecasting
            forecast_result = ml_service.get_performance_forecast(server, 24)
            
            if 'error' in forecast_result:
                self.stdout.write(f"   ⚠️ Forecast test failed: {forecast_result['error']}")
            else:
                forecast_count = len(forecast_result.get('forecasts', {}))
                warning_count = len(forecast_result.get('warnings', []))
                self.stdout.write(f"   📈 Forecast test: {forecast_count} metrics, {warning_count} warnings")
                
                # Log any warnings
                for warning in forecast_result.get('warnings', []):
                    self.stdout.write(f"      ⚠️ {warning}")
            
            # Test anomaly detection
            try:
                anomaly_result = ml_service.detect_current_anomalies(server)
                if 'error' in anomaly_result:
                    self.stdout.write(f"   ⚠️ Anomaly test failed: {anomaly_result['error']}")
                else:
                    anomaly_count = len(anomaly_result.get('anomalies', []))
                    self.stdout.write(f"   🔍 Anomaly test: {anomaly_count} anomalies detected")
            except Exception as anomaly_error:
                self.stdout.write(f"   ⚠️ Anomaly test error: {str(anomaly_error)}")
                
        except Exception as e:
            self.stdout.write(f"   ⚠️ Model testing failed: {str(e)}")

    def clean_orphaned_files(self):
        """Clean orphaned ML model files"""
        model_path = os.path.join(settings.BASE_DIR, 'ml_models')
        if not os.path.exists(model_path):
            return 0
        
        # Get all server IDs
        valid_server_ids = set(DatabaseServer.objects.values_list('id', flat=True))
        
        cleaned = 0
        for filename in os.listdir(model_path):
            if filename.endswith('.joblib') or filename.endswith('.json'):
                # Extract server ID from filename
                parts = filename.split('_')
                if len(parts) >= 2:
                    potential_server_id = parts[-1].replace('.joblib', '').replace('.json', '')
                    
                    # Check if this looks like a UUID and if it's not in our valid set
                    if len(potential_server_id) == 36 and potential_server_id not in [str(sid) for sid in valid_server_ids]:
                        filepath = os.path.join(model_path, filename)
                        try:
                            os.remove(filepath)
                            cleaned += 1
                            self.stdout.write(f"   🗑️ Removed orphaned file: {filename}")
                        except Exception as e:
                            self.stdout.write(f"   ❌ Failed to remove {filename}: {e}")
        
        return cleaned 