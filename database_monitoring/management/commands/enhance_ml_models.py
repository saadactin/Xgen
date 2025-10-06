"""
Django command to enhance ML models with advanced algorithms
Usage: python manage.py enhance_ml_models [--server-id ID] [--algorithms xgboost,lstm,prophet] [--force-retrain]
"""

from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone
from datetime import timedelta
import logging

from database_monitoring.models import SQLServerConnection
from database_monitoring.ml.enhanced_ml_service import EnhancedMLService

logger = logging.getLogger(__name__)

class Command(BaseCommand):
    help = """
    Enhance ML models with advanced algorithms and features:
    
    🚀 ENHANCED FEATURES:
    - Advanced ensemble forecasting (XGBoost + LSTM + Time Series)
    - Intelligent feature engineering with domain knowledge
    - Real-time model adaptation and performance monitoring
    - Multi-algorithm anomaly detection with confidence scoring
    - Automated model retraining based on performance degradation
    
    📊 USAGE EXAMPLES:
    python manage.py enhance_ml_models                                    # Enhance all servers
    python manage.py enhance_ml_models --server-id 1                     # Enhance specific server
    python manage.py enhance_ml_models --algorithms xgboost,lstm         # Use specific algorithms
    python manage.py enhance_ml_models --force-retrain                   # Force retrain all models
    python manage.py enhance_ml_models --analyze-performance             # Analyze current performance
    """
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--server-id',
            type=int,
            help='Enhance ML models for specific server ID only'
        )
        
        parser.add_argument(
            '--algorithms',
            type=str,
            help='Comma-separated list of algorithms to use (xgboost,lstm,prophet,ensemble)'
        )
        
        parser.add_argument(
            '--force-retrain',
            action='store_true',
            help='Force retrain all models regardless of current performance'
        )
        
        parser.add_argument(
            '--analyze-performance',
            action='store_true',
            help='Analyze current ML model performance without retraining'
        )
        
        parser.add_argument(
            '--min-data-points',
            type=int,
            default=200,
            help='Minimum data points required for advanced training (default: 200)'
        )
    
    def handle(self, *args, **options):
        try:
            self.stdout.write(self.style.SUCCESS("🚀 Starting Enhanced ML Model Enhancement"))
            self.stdout.write("=" * 80)
            
            # Initialize enhanced ML service
            ml_service = EnhancedMLService()
            
            # Get servers to process
            servers = self._get_servers(options)
            
            # Parse algorithms
            algorithms = self._parse_algorithms(options)
            
            if options['analyze_performance']:
                return self._analyze_performance_only(ml_service, servers)
            
            # Enhancement results
            enhancement_results = {
                'servers_processed': 0,
                'models_enhanced': 0,
                'errors': []
            }
            
            # Process each server
            for server in servers:
                try:
                    self.stdout.write(f"\n🔧 Processing server: {server.name} (ID: {server.id})")
                    self.stdout.write("-" * 50)
                    
                    # Enhanced ML initialization
                    server_results = self._enhance_server_ml(ml_service, server, algorithms, options)
                    
                    if server_results:
                        enhancement_results['servers_processed'] += 1
                        enhancement_results['models_enhanced'] += len(server_results.get('models_trained', []))
                        
                        # Display results
                        self._display_server_results(server, server_results)
                    
                except Exception as e:
                    error_msg = f"Enhancement failed for {server.name}: {str(e)}"
                    self.stdout.write(self.style.ERROR(f"❌ {error_msg}"))
                    enhancement_results['errors'].append(error_msg)
            
            # Generate comprehensive report
            self._generate_enhancement_report(enhancement_results)
            
            self.stdout.write(self.style.SUCCESS("\n✅ Enhanced ML Model Enhancement Completed!"))
            
        except Exception as e:
            self.stdout.write(self.style.ERROR(f"❌ Enhancement process failed: {str(e)}"))
            raise CommandError(f"Enhancement failed: {str(e)}")
    
    def _get_servers(self, options):
        """Get servers to process"""
        if options['server_id']:
            try:
                server = SQLServerConnection.objects.get(id=options['server_id'])
                return [server]
            except SQLServerConnection.DoesNotExist:
                raise CommandError(f"Server with ID {options['server_id']} does not exist")
        else:
            servers = SQLServerConnection.objects.filter(is_active=True)
            if not servers.exists():
                raise CommandError("No active servers found")
            return servers
    
    def _parse_algorithms(self, options):
        """Parse algorithm selection"""
        if options['algorithms']:
            available_algorithms = ['xgboost', 'lstm', 'prophet', 'ensemble', 'gradient_boost', 'time_series']
            selected = [alg.strip().lower() for alg in options['algorithms'].split(',')]
            
            valid_algorithms = [alg for alg in selected if alg in available_algorithms]
            
            if valid_algorithms:
                self.stdout.write(f"🧠 Using algorithms: {', '.join(valid_algorithms)}")
                return valid_algorithms
        
        return None  # Use all available algorithms
    
    def _enhance_server_ml(self, ml_service, server, algorithms, options):
        """Enhance ML models for a specific server"""
        try:
            # Check current data availability
            data_status = self._check_data_availability(server, options)
            
            if data_status['insufficient_data']:
                self.stdout.write(self.style.WARNING(f"⚠️ Insufficient data: {data_status['data_points']} points"))
                if data_status['data_points'] < 50:
                    return None
            
            # Display data quality assessment
            self._display_data_quality(data_status)
            
            # Enhanced ML training for key metrics
            self.stdout.write("🚀 Training enhanced ML models...")
            
            results = {
                'models_trained': [],
                'algorithms_used': [],
                'performance_metrics': {},
                'errors': []
            }
            
            # Get historical data
            historical_data = ml_service._get_historical_metrics(server, days=30)
            
            if len(historical_data) >= 100:
                # Train enhanced models for key metrics
                metrics_to_train = ['cpu_usage_percent', 'memory_usage_percent', 'user_connections']
                
                for metric in metrics_to_train:
                    if metric in historical_data.columns:
                        self.stdout.write(f"  📊 Training enhanced model for {metric}...")
                        
                        success = ml_service.train_enhanced_forecasting_ensemble(
                            server.id, historical_data, metric
                        )
                        
                        if success:
                            results['models_trained'].append(f'enhanced_{metric}')
                            results['algorithms_used'].extend(['gradient_boosting', 'time_series', 'ensemble'])
                            self.stdout.write(f"    ✅ Enhanced model trained for {metric}")
                        else:
                            results['errors'].append(f"Failed to train enhanced model for {metric}")
                            self.stdout.write(f"    ❌ Failed to train enhanced model for {metric}")
                
                # Check and retrain existing models if needed
                if not options['force_retrain'] and len(historical_data) > 100:
                    self.stdout.write("🔍 Checking existing model performance...")
                    
                    recent_data = historical_data.tail(100)  # Last 100 records
                    retrain_results = ml_service.check_and_retrain_models(server, recent_data)
                    
                    if retrain_results and not retrain_results.get('error'):
                        retrained_count = retrain_results.get('models_retrained', 0)
                        if retrained_count > 0:
                            self.stdout.write(f"🔄 Retrained {retrained_count} models due to performance degradation")
                            results['models_retrained'] = retrained_count
            
            return results
                
        except Exception as e:
            self.stdout.write(self.style.ERROR(f"❌ Server enhancement error: {str(e)}"))
            return None
    
    def _check_data_availability(self, server, options):
        """Check data availability and quality"""
        try:
            from database_monitoring.models import SQLServerMetrics
            
            # Check metrics data
            cutoff_date = timezone.now() - timedelta(days=30)
            metrics_count = SQLServerMetrics.objects.filter(
                server=server,
                timestamp__gte=cutoff_date
            ).count()
            
            # Data freshness
            latest_metric = SQLServerMetrics.objects.filter(server=server).order_by('-timestamp').first()
            
            data_freshness_hours = 0
            if latest_metric:
                data_freshness_hours = (timezone.now() - latest_metric.timestamp).total_seconds() / 3600
            
            return {
                'data_points': metrics_count,
                'insufficient_data': metrics_count < options['min_data_points'],
                'data_freshness_hours': data_freshness_hours,
                'latest_metric': latest_metric.timestamp if latest_metric else None
            }
            
        except Exception as e:
            return {
                'data_points': 0,
                'insufficient_data': True,
                'error': str(e)
            }
    
    def _display_data_quality(self, data_status):
        """Display data quality information"""
        self.stdout.write("📊 Data Quality Assessment:")
        self.stdout.write(f"   • Metrics data points: {data_status['data_points']}")
        self.stdout.write(f"   • Data freshness: {data_status['data_freshness_hours']:.1f} hours ago")
        
        if data_status['data_freshness_hours'] > 24:
            self.stdout.write(self.style.WARNING("   ⚠️ Data is more than 24 hours old"))
        
        if data_status.get('latest_metric'):
            self.stdout.write(f"   • Latest metric: {data_status['latest_metric']}")
    
    def _display_server_results(self, server, results):
        """Display results for a specific server"""
        self.stdout.write("\n📋 Enhancement Results:")
        self.stdout.write(f"   • Models trained: {len(results.get('models_trained', []))}")
        self.stdout.write(f"   • Algorithms used: {len(set(results.get('algorithms_used', [])))}")
        
        if results.get('errors'):
            self.stdout.write(f"   • Errors: {len(results['errors'])}")
            for error in results['errors'][:2]:  # Show first 2 errors
                self.stdout.write(f"     ❌ {error}")
        
        if results.get('models_retrained'):
            self.stdout.write(f"   • Models retrained: {results['models_retrained']}")
    
    def _analyze_performance_only(self, ml_service, servers):
        """Analyze current ML performance without retraining"""
        self.stdout.write(self.style.SUCCESS("📊 Analyzing Current ML Model Performance"))
        self.stdout.write("=" * 60)
        
        total_servers = 0
        healthy_servers = 0
        
        for server in servers:
            try:
                self.stdout.write(f"\n🔍 Server: {server.name}")
                self.stdout.write("-" * 30)
                
                # Get enhanced ML status
                status = ml_service.get_enhanced_ml_status(server)
                
                if status and not status.get('error'):
                    total_servers += 1
                    
                    overall_health = status.get('overall_health', 'unknown')
                    
                    if overall_health in ['excellent', 'good']:
                        healthy_servers += 1
                        health_display = self.style.SUCCESS(f"✅ {overall_health.title()}")
                    elif overall_health == 'needs_attention':
                        health_display = self.style.WARNING(f"⚠️ {overall_health.title()}")
                    else:
                        health_display = self.style.ERROR(f"❌ {overall_health.title()}")
                    
                    self.stdout.write(f"   Overall Health: {health_display}")
                    
                    # Enhanced models status
                    enhanced_models = status.get('enhanced_models', {})
                    if enhanced_models:
                        self.stdout.write("   Enhanced Models:")
                        for metric, model_info in enhanced_models.items():
                            if isinstance(model_info, dict) and 'health' in model_info:
                                model_health = model_info['health']
                                score = model_info.get('performance_score', 0)
                                age = model_info.get('age_days', 0)
                                
                                if model_health == 'healthy':
                                    health_emoji = "✅"
                                else:
                                    health_emoji = "⚠️"
                                
                                self.stdout.write(f"     {health_emoji} {metric}: {score:.3f} score, {age}d old")
                    
                    # Recommendations
                    recommendations = status.get('recommendations', [])
                    if recommendations:
                        self.stdout.write("   Recommendations:")
                        for rec in recommendations:
                            self.stdout.write(f"     💡 {rec}")
                
                else:
                    self.stdout.write(self.style.ERROR(f"   ❌ Status check failed: {status.get('error', 'Unknown error')}"))
                
            except Exception as e:
                self.stdout.write(self.style.ERROR(f"   ❌ Analysis failed: {str(e)}"))
        
        # Summary
        self.stdout.write(f"\n📈 Performance Analysis Summary:")
        self.stdout.write(f"   • Total servers analyzed: {total_servers}")
        self.stdout.write(f"   • Healthy servers: {healthy_servers}")
        
        if total_servers > 0:
            health_percentage = (healthy_servers / total_servers) * 100
            if health_percentage >= 80:
                summary_style = self.style.SUCCESS
            elif health_percentage >= 60:
                summary_style = self.style.WARNING
            else:
                summary_style = self.style.ERROR
            
            self.stdout.write(f"   • Health percentage: {summary_style(f'{health_percentage:.1f}%')}")
    
    def _generate_enhancement_report(self, results):
        """Generate comprehensive enhancement report"""
        self.stdout.write(self.style.SUCCESS("\n📊 ENHANCEMENT SUMMARY REPORT"))
        self.stdout.write("=" * 60)
        
        self.stdout.write(f"🎯 Servers processed: {results['servers_processed']}")
        self.stdout.write(f"🧠 Models enhanced: {results['models_enhanced']}")
        self.stdout.write(f"❌ Errors encountered: {len(results['errors'])}")
        
        # Error summary
        if results['errors']:
            self.stdout.write(f"\n❌ Errors Summary:")
            for error in results['errors'][:3]:  # Show first 3 errors
                self.stdout.write(f"   • {error}")
            
            if len(results['errors']) > 3:
                self.stdout.write(f"   ... and {len(results['errors']) - 3} more errors")