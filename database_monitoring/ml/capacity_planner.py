"""
Capacity Planning Module

Predicts when database resources will reach critical levels:
- CPU utilization trends
- Memory consumption forecasts
- Storage growth predictions
- Connection pool exhaustion
- Recommendation generation
"""

import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from sklearn.linear_model import LinearRegression
from sklearn.preprocessing import PolynomialFeatures
from scipy import stats
import logging

logger = logging.getLogger(__name__)

class CapacityPlanner:
    """
    Advanced capacity planning and resource forecasting
    """
    
    def __init__(self):
        self.growth_models = {}
        self.thresholds = {
            'cpu_critical': 85,
            'cpu_warning': 70,
            'memory_critical': 90,
            'memory_warning': 75,
            'connections_critical': 90,  # % of max connections
            'connections_warning': 75,
            'disk_critical': 85,
            'disk_warning': 70
        }
    
    def analyze_resource_trends(self, server_id, historical_data, forecast_days=30):
        """
        Analyze historical trends and forecast future resource usage
        """
        try:
            logger.info(f"📊 Analyzing capacity trends for server {server_id}")
            
            df = historical_data.copy()
            df['timestamp'] = pd.to_datetime(df['timestamp'])
            df = df.sort_values('timestamp')
            
            if len(df) < 50:
                logger.warning(f"⚠️ Insufficient data for capacity analysis: {len(df)} points")
                return None
            
            # Prepare time features
            df['days_from_start'] = (df['timestamp'] - df['timestamp'].min()).dt.total_seconds() / (24 * 3600)
            
            analysis_results = {
                'server_id': server_id,
                'analysis_period': {
                    'start': df['timestamp'].min(),
                    'end': df['timestamp'].max(),
                    'data_points': len(df)
                },
                'forecasts': {},
                'alerts': [],
                'recommendations': []
            }
            
            # Analyze each resource type
            resources = {
                'cpu_usage_percent': 'CPU Usage',
                'memory_usage_percent': 'Memory Usage',
                'user_connections': 'Connections'
            }
            
            for column, resource_name in resources.items():
                if column in df.columns:
                    forecast = self._forecast_resource(df, column, forecast_days)
                    if forecast:
                        analysis_results['forecasts'][column] = forecast
                        
                        # Check for capacity alerts
                        alerts = self._generate_capacity_alerts(forecast, column, resource_name)
                        analysis_results['alerts'].extend(alerts)
            
            # Generate recommendations
            analysis_results['recommendations'] = self._generate_capacity_recommendations(analysis_results)
            
            logger.info(f"✅ Capacity analysis completed for server {server_id}")
            return analysis_results
            
        except Exception as e:
            logger.error(f"❌ Error in capacity analysis: {str(e)}")
            return None
    
    def _forecast_resource(self, df, column, forecast_days):
        """
        Forecast future resource usage using multiple methods
        """
        try:
            # Clean data
            valid_data = df.dropna(subset=[column, 'days_from_start'])
            if len(valid_data) < 20:
                return None
            
            X = valid_data['days_from_start'].values.reshape(-1, 1)
            y = valid_data[column].values
            
            # Try multiple forecasting approaches
            forecasts = {}
            
            # 1. Linear trend
            linear_model = LinearRegression()
            linear_model.fit(X, y)
            
            # 2. Polynomial trend (degree 2)
            poly_features = PolynomialFeatures(degree=2)
            X_poly = poly_features.fit_transform(X)
            poly_model = LinearRegression()
            poly_model.fit(X_poly, y)
            
            # 3. Moving average trend
            window_size = min(30, len(valid_data) // 4)
            moving_avg = valid_data[column].rolling(window=window_size).mean().iloc[-1]
            recent_trend = valid_data[column].tail(window_size).mean() - valid_data[column].head(window_size).mean()
            daily_change = recent_trend / window_size if window_size > 0 else 0
            
            # Generate future predictions
            current_day = valid_data['days_from_start'].max()
            future_days = np.array([current_day + i for i in range(1, forecast_days + 1)]).reshape(-1, 1)
            
            # Linear predictions
            linear_predictions = linear_model.predict(future_days)
            
            # Polynomial predictions
            future_poly = poly_features.transform(future_days)
            poly_predictions = poly_model.predict(future_poly)
            
            # Moving average predictions
            ma_predictions = [moving_avg + (i * daily_change) for i in range(1, forecast_days + 1)]
            
            # Calculate confidence intervals
            residuals = y - linear_model.predict(X)
            mse = np.mean(residuals ** 2)
            std_error = np.sqrt(mse)
            
            # Create forecast timestamps
            last_timestamp = df['timestamp'].max()
            forecast_timestamps = [last_timestamp + timedelta(days=i) for i in range(1, forecast_days + 1)]
            
            # Combine predictions (ensemble)
            ensemble_predictions = []
            confidence_intervals = []
            
            for i in range(forecast_days):
                # Weight the predictions (more weight to linear for stability)
                ensemble_pred = (
                    0.5 * linear_predictions[i] +
                    0.3 * poly_predictions[i] +
                    0.2 * ma_predictions[i]
                )
                
                # Ensure predictions are within reasonable bounds
                ensemble_pred = max(0, min(100, ensemble_pred))
                ensemble_predictions.append(ensemble_pred)
                
                # Calculate confidence interval
                confidence_intervals.append({
                    'lower': max(0, ensemble_pred - 1.96 * std_error),
                    'upper': min(100, ensemble_pred + 1.96 * std_error)
                })
            
            # Calculate trend statistics
            slope = linear_model.coef_[0] if len(linear_model.coef_) > 0 else 0
            r_squared = linear_model.score(X, y)
            
            return {
                'method': 'ensemble',
                'timestamps': forecast_timestamps,
                'predictions': ensemble_predictions,
                'confidence_intervals': confidence_intervals,
                'trend_slope': slope,
                'r_squared': r_squared,
                'current_value': y[-1],
                'forecast_days': forecast_days,
                'quality_score': min(1.0, max(0.0, r_squared))  # Model quality indicator
            }
            
        except Exception as e:
            logger.error(f"❌ Error forecasting {column}: {str(e)}")
            return None
    
    def _generate_capacity_alerts(self, forecast, column, resource_name):
        """
        Generate alerts based on forecast predictions
        """
        alerts = []
        
        try:
            predictions = forecast['predictions']
            timestamps = forecast['timestamps']
            
            # Define thresholds based on resource type
            if 'cpu' in column.lower():
                warning_threshold = self.thresholds['cpu_warning']
                critical_threshold = self.thresholds['cpu_critical']
            elif 'memory' in column.lower():
                warning_threshold = self.thresholds['memory_warning']
                critical_threshold = self.thresholds['memory_critical']
            elif 'connection' in column.lower():
                warning_threshold = self.thresholds['connections_warning']
                critical_threshold = self.thresholds['connections_critical']
            else:
                warning_threshold = 70
                critical_threshold = 85
            
            # Check when thresholds will be exceeded
            for i, (timestamp, value) in enumerate(zip(timestamps, predictions)):
                if value >= critical_threshold:
                    alerts.append({
                        'severity': 'critical',
                        'resource': resource_name,
                        'message': f'{resource_name} predicted to reach {value:.1f}% on {timestamp.strftime("%Y-%m-%d")}',
                        'predicted_value': value,
                        'threshold': critical_threshold,
                        'days_until': i + 1,
                        'timestamp': timestamp
                    })
                    break  # Only alert for first occurrence
                elif value >= warning_threshold:
                    alerts.append({
                        'severity': 'warning',
                        'resource': resource_name,
                        'message': f'{resource_name} predicted to reach {value:.1f}% on {timestamp.strftime("%Y-%m-%d")}',
                        'predicted_value': value,
                        'threshold': warning_threshold,
                        'days_until': i + 1,
                        'timestamp': timestamp
                    })
                    break  # Only alert for first occurrence
            
            # Check for rapid growth (slope analysis)
            if forecast['trend_slope'] > 1.0:  # More than 1% increase per day
                alerts.append({
                    'severity': 'warning',
                    'resource': resource_name,
                    'message': f'{resource_name} showing rapid growth trend ({forecast["trend_slope"]:.2f}% per day)',
                    'trend_slope': forecast['trend_slope'],
                    'type': 'trend_alert'
                })
            
        except Exception as e:
            logger.error(f"❌ Error generating alerts for {column}: {str(e)}")
        
        return alerts
    
    def _generate_capacity_recommendations(self, analysis_results):
        """
        Generate actionable capacity planning recommendations
        """
        recommendations = []
        
        try:
            forecasts = analysis_results.get('forecasts', {})
            alerts = analysis_results.get('alerts', [])
            
            # High-priority recommendations based on alerts
            critical_alerts = [alert for alert in alerts if alert['severity'] == 'critical']
            warning_alerts = [alert for alert in alerts if alert['severity'] == 'warning']
            
            if critical_alerts:
                recommendations.append({
                    'priority': 'high',
                    'category': 'immediate_action',
                    'title': 'Critical Resource Exhaustion Predicted',
                    'description': f'One or more resources will reach critical levels within {min([a["days_until"] for a in critical_alerts])} days',
                    'actions': [
                        'Review current resource allocation',
                        'Consider scaling up server resources',
                        'Optimize high-consumption queries',
                        'Implement resource usage monitoring alerts'
                    ]
                })
            
            # CPU-specific recommendations
            if 'cpu_usage_percent' in forecasts:
                cpu_forecast = forecasts['cpu_usage_percent']
                if cpu_forecast['trend_slope'] > 0.5:
                    recommendations.append({
                        'priority': 'medium',
                        'category': 'cpu_optimization',
                        'title': 'CPU Usage Trending Upward',
                        'description': f'CPU usage increasing by {cpu_forecast["trend_slope"]:.2f}% per day',
                        'actions': [
                            'Identify and optimize CPU-intensive queries',
                            'Review server workload distribution',
                            'Consider CPU upgrade if trend continues',
                            'Implement query performance monitoring'
                        ]
                    })
            
            # Memory-specific recommendations
            if 'memory_usage_percent' in forecasts:
                memory_forecast = forecasts['memory_usage_percent']
                if memory_forecast['trend_slope'] > 0.3:
                    recommendations.append({
                        'priority': 'medium',
                        'category': 'memory_optimization',
                        'title': 'Memory Usage Growing',
                        'description': f'Memory usage increasing by {memory_forecast["trend_slope"]:.2f}% per day',
                        'actions': [
                            'Review buffer pool configuration',
                            'Optimize memory-intensive operations',
                            'Consider increasing server RAM',
                            'Monitor for memory leaks in applications'
                        ]
                    })
            
            # Connection-specific recommendations
            if 'user_connections' in forecasts:
                conn_forecast = forecasts['user_connections']
                if conn_forecast['trend_slope'] > 2:  # More than 2 connections per day
                    recommendations.append({
                        'priority': 'medium',
                        'category': 'connection_management',
                        'title': 'Connection Usage Increasing',
                        'description': f'User connections increasing by {conn_forecast["trend_slope"]:.1f} per day',
                        'actions': [
                            'Review connection pooling configuration',
                            'Optimize application connection management',
                            'Consider increasing max_connections if needed',
                            'Monitor for connection leaks'
                        ]
                    })
            
            # General recommendations
            if len(alerts) == 0:
                recommendations.append({
                    'priority': 'low',
                    'category': 'preventive',
                    'title': 'Proactive Monitoring',
                    'description': 'No immediate capacity issues predicted',
                    'actions': [
                        'Continue regular capacity monitoring',
                        'Review growth trends monthly',
                        'Plan for seasonal usage patterns',
                        'Consider implementing automated scaling'
                    ]
                })
            
        except Exception as e:
            logger.error(f"❌ Error generating recommendations: {str(e)}")
        
        return recommendations
    
    def get_capacity_summary(self, analysis_results):
        """
        Generate a summary of capacity planning analysis
        """
        try:
            if not analysis_results:
                return None
            
            alerts = analysis_results.get('alerts', [])
            forecasts = analysis_results.get('forecasts', {})
            
            summary = {
                'overall_status': 'healthy',
                'critical_alerts': len([a for a in alerts if a['severity'] == 'critical']),
                'warning_alerts': len([a for a in alerts if a['severity'] == 'warning']),
                'forecasted_resources': len(forecasts),
                'next_critical_event': None,
                'growth_trends': {}
            }
            
            # Determine overall status
            if summary['critical_alerts'] > 0:
                summary['overall_status'] = 'critical'
            elif summary['warning_alerts'] > 0:
                summary['overall_status'] = 'warning'
            
            # Find next critical event
            critical_events = [a for a in alerts if a['severity'] == 'critical' and 'days_until' in a]
            if critical_events:
                next_event = min(critical_events, key=lambda x: x['days_until'])
                summary['next_critical_event'] = {
                    'resource': next_event['resource'],
                    'days_until': next_event['days_until'],
                    'predicted_value': next_event['predicted_value']
                }
            
            # Summarize growth trends
            for resource, forecast in forecasts.items():
                summary['growth_trends'][resource] = {
                    'daily_change': forecast['trend_slope'],
                    'quality_score': forecast['quality_score'],
                    'direction': 'increasing' if forecast['trend_slope'] > 0.1 else 'stable' if forecast['trend_slope'] > -0.1 else 'decreasing'
                }
            
            return summary
            
        except Exception as e:
            logger.error(f"❌ Error generating capacity summary: {str(e)}")
            return None
    
    def export_capacity_report(self, analysis_results, format='dict'):
        """
        Export detailed capacity planning report
        """
        try:
            report = {
                'generated_at': datetime.now(),
                'server_id': analysis_results.get('server_id'),
                'analysis_period': analysis_results.get('analysis_period'),
                'executive_summary': self.get_capacity_summary(analysis_results),
                'detailed_forecasts': analysis_results.get('forecasts'),
                'alerts': analysis_results.get('alerts'),
                'recommendations': analysis_results.get('recommendations')
            }
            
            if format == 'dict':
                return report
            elif format == 'json':
                import json
                return json.dumps(report, default=str, indent=2)
            else:
                return report
                
        except Exception as e:
            logger.error(f"❌ Error exporting capacity report: {str(e)}")
            return None 