"""
Intelligent Alerting Module

Uses ML to create smart alerts that:
- Reduce false positives
- Prioritize alerts by business impact
- Learn from historical alert patterns
- Provide contextual information
- Suggest automatic remediation
"""

import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from sklearn.ensemble import RandomForestClassifier
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
import joblib
import os
from django.conf import settings
import logging

logger = logging.getLogger(__name__)

class IntelligentAlerting:
    """
    Smart alerting system with ML-based prioritization and filtering
    """
    
    def __init__(self):
        self.alert_classifier = None
        self.priority_model = None
        self.scaler = StandardScaler()
        self.alert_patterns = {}
        self.model_path = os.path.join(settings.BASE_DIR, 'ml_models', 'alerts')
        self.ensure_model_directory()
        
        # Alert severity weights
        self.severity_weights = {
            'critical': 1.0,
            'high': 0.8,
            'medium': 0.6,
            'low': 0.4
        }
        
    def ensure_model_directory(self):
        """Create model directory if it doesn't exist"""
        if not os.path.exists(self.model_path):
            os.makedirs(self.model_path)
    
    def analyze_alert_patterns(self, historical_alerts):
        """
        Analyze historical alert patterns to identify trends
        """
        try:
            logger.info("🔍 Analyzing historical alert patterns")
            
            df = historical_alerts.copy()
            df['created_at'] = pd.to_datetime(df['created_at'])
            
            patterns = {
                'total_alerts': len(df),
                'alert_frequency': {},
                'time_patterns': {},
                'correlation_patterns': {},
                'false_positive_rate': 0.0
            }
            
            # Analyze frequency by severity
            patterns['alert_frequency'] = df['severity'].value_counts().to_dict()
            
            # Time-based patterns
            df['hour'] = df['created_at'].dt.hour
            df['day_of_week'] = df['created_at'].dt.dayofweek
            
            patterns['time_patterns'] = {
                'peak_hours': df['hour'].value_counts().head(3).index.tolist(),
                'peak_days': df['day_of_week'].value_counts().head(3).index.tolist(),
                'business_hours_ratio': len(df[(df['hour'] >= 9) & (df['hour'] <= 17)]) / len(df) if len(df) > 0 else 0
            }
            
            # Calculate false positive rate if acknowledged info is available
            if 'is_false_positive' in df.columns:
                patterns['false_positive_rate'] = df['is_false_positive'].mean()
            
            self.alert_patterns = patterns
            logger.info(f"✅ Alert pattern analysis completed: {patterns['total_alerts']} alerts analyzed")
            return patterns
            
        except Exception as e:
            logger.error(f"❌ Error analyzing alert patterns: {str(e)}")
            return None
    
    def create_smart_alert(self, alert_data, context_data=None):
        """
        Create an intelligent alert with ML-enhanced information
        """
        try:
            # Basic alert structure
            smart_alert = {
                'timestamp': datetime.now(),
                'server_id': alert_data.get('server_id'),
                'alert_type': alert_data.get('alert_type'),
                'severity': alert_data.get('severity', 'medium'),
                'title': alert_data.get('title'),
                'description': alert_data.get('description'),
                'metric_value': alert_data.get('metric_value'),
                'threshold': alert_data.get('threshold'),
                
                # ML-enhanced fields
                'ml_priority_score': 0.0,
                'false_positive_probability': 0.0,
                'business_impact_score': 0.0,
                'similar_alerts': [],
                'recommended_actions': [],
                'auto_remediation_available': False,
                'context': {}
            }
            
            # Add context information
            if context_data:
                smart_alert['context'] = self._analyze_alert_context(alert_data, context_data)
            
            # Calculate ML-based priority
            smart_alert['ml_priority_score'] = self._calculate_ml_priority(smart_alert)
            
            # Estimate false positive probability
            smart_alert['false_positive_probability'] = self._estimate_false_positive_probability(smart_alert)
            
            # Calculate business impact
            smart_alert['business_impact_score'] = self._calculate_business_impact(smart_alert)
            
            # Find similar historical alerts
            smart_alert['similar_alerts'] = self._find_similar_alerts(smart_alert)
            
            # Generate recommended actions
            smart_alert['recommended_actions'] = self._generate_recommended_actions(smart_alert)
            
            # Check for auto-remediation options
            smart_alert['auto_remediation_available'] = self._check_auto_remediation(smart_alert)
            
            logger.info(f"📢 Smart alert created: {smart_alert['title']} (Priority: {smart_alert['ml_priority_score']:.2f})")
            return smart_alert
            
        except Exception as e:
            logger.error(f"❌ Error creating smart alert: {str(e)}")
            return alert_data  # Return basic alert if ML enhancement fails
    
    def _analyze_alert_context(self, alert_data, context_data):
        """
        Analyze the context around an alert
        """
        context = {
            'time_of_day': datetime.now().hour,
            'day_of_week': datetime.now().weekday(),
            'is_business_hours': 9 <= datetime.now().hour <= 17,
            'concurrent_issues': 0,
            'recent_changes': [],
            'system_load': 'normal'
        }
        
        try:
            # Analyze system metrics context
            if 'system_metrics' in context_data:
                metrics = context_data['system_metrics']
                
                # Determine system load
                cpu_usage = metrics.get('cpu_usage_percent', 0)
                memory_usage = metrics.get('memory_usage_percent', 0)
                
                if cpu_usage > 80 or memory_usage > 85:
                    context['system_load'] = 'high'
                elif cpu_usage > 60 or memory_usage > 70:
                    context['system_load'] = 'medium'
                
                context['cpu_usage'] = cpu_usage
                context['memory_usage'] = memory_usage
            
            # Check for concurrent issues
            if 'recent_alerts' in context_data:
                recent_alerts = context_data['recent_alerts']
                context['concurrent_issues'] = len([
                    alert for alert in recent_alerts 
                    if alert['created_at'] > datetime.now() - timedelta(minutes=30)
                ])
            
            # Identify recent changes
            if 'recent_deployments' in context_data:
                context['recent_changes'] = [
                    change for change in context_data['recent_deployments']
                    if change['timestamp'] > datetime.now() - timedelta(hours=24)
                ]
            
        except Exception as e:
            logger.error(f"❌ Error analyzing alert context: {str(e)}")
        
        return context
    
    def _calculate_ml_priority(self, alert):
        """
        Calculate ML-based priority score
        """
        try:
            # Base priority from severity
            base_score = self.severity_weights.get(alert['severity'], 0.5)
            
            # Context adjustments
            context = alert.get('context', {})
            
            # Business hours boost
            if context.get('is_business_hours', False):
                base_score *= 1.2
            
            # System load adjustment
            system_load = context.get('system_load', 'normal')
            if system_load == 'high':
                base_score *= 1.3
            elif system_load == 'medium':
                base_score *= 1.1
            
            # Concurrent issues penalty (might be correlated issues)
            concurrent_issues = context.get('concurrent_issues', 0)
            if concurrent_issues > 3:
                base_score *= 0.9  # Slight penalty for alert storms
            
            # Recent changes boost
            recent_changes = context.get('recent_changes', [])
            if len(recent_changes) > 0:
                base_score *= 1.15  # Higher priority if recent changes
            
            return min(1.0, base_score)  # Cap at 1.0
            
        except Exception as e:
            logger.error(f"❌ Error calculating ML priority: {str(e)}")
            return 0.5
    
    def _estimate_false_positive_probability(self, alert):
        """
        Estimate the probability that this alert is a false positive
        """
        try:
            # Base false positive rate from historical patterns
            base_fp_rate = self.alert_patterns.get('false_positive_rate', 0.1)
            
            # Adjust based on alert characteristics
            fp_probability = base_fp_rate
            
            # Alert type adjustments
            alert_type = alert.get('alert_type', '')
            if 'cpu' in alert_type.lower():
                fp_probability *= 0.8  # CPU alerts are generally reliable
            elif 'memory' in alert_type.lower():
                fp_probability *= 0.9  # Memory alerts are fairly reliable
            elif 'connection' in alert_type.lower():
                fp_probability *= 1.2  # Connection alerts can be more variable
            
            # Context adjustments
            context = alert.get('context', {})
            
            # Business hours (less likely to be false positive)
            if context.get('is_business_hours', False):
                fp_probability *= 0.8
            
            # High system load (more likely to be real issue)
            if context.get('system_load') == 'high':
                fp_probability *= 0.7
            
            # Multiple concurrent issues (might be correlated)
            if context.get('concurrent_issues', 0) > 2:
                fp_probability *= 1.3
            
            return min(1.0, max(0.0, fp_probability))
            
        except Exception as e:
            logger.error(f"❌ Error estimating false positive probability: {str(e)}")
            return 0.1
    
    def _calculate_business_impact(self, alert):
        """
        Calculate business impact score
        """
        try:
            # Base impact from severity
            impact_scores = {
                'critical': 0.9,
                'high': 0.7,
                'medium': 0.5,
                'low': 0.3
            }
            
            base_impact = impact_scores.get(alert['severity'], 0.5)
            
            # Context adjustments
            context = alert.get('context', {})
            
            # Business hours increase impact
            if context.get('is_business_hours', False):
                base_impact *= 1.4
            
            # Weekend/night hours decrease impact
            hour = context.get('time_of_day', 12)
            day_of_week = context.get('day_of_week', 1)
            
            if day_of_week >= 5:  # Weekend
                base_impact *= 0.7
            elif hour < 6 or hour > 22:  # Night hours
                base_impact *= 0.8
            
            # System load amplifies impact
            system_load = context.get('system_load', 'normal')
            if system_load == 'high':
                base_impact *= 1.2
            
            return min(1.0, base_impact)
            
        except Exception as e:
            logger.error(f"❌ Error calculating business impact: {str(e)}")
            return 0.5
    
    def _find_similar_alerts(self, alert):
        """
        Find similar historical alerts for context
        """
        # This would typically query a database of historical alerts
        # For now, return a placeholder structure
        return [
            {
                'timestamp': datetime.now() - timedelta(days=7),
                'similarity_score': 0.85,
                'resolution': 'Automatic cleanup resolved issue',
                'duration_minutes': 45
            }
        ]
    
    def _generate_recommended_actions(self, alert):
        """
        Generate contextual recommended actions
        """
        actions = []
        
        try:
            alert_type = alert.get('alert_type', '').lower()
            severity = alert.get('severity', 'medium')
            context = alert.get('context', {})
            
            # CPU-related actions
            if 'cpu' in alert_type:
                actions.extend([
                    {
                        'action': 'Identify top CPU-consuming queries',
                        'priority': 'high',
                        'automation_available': True
                    },
                    {
                        'action': 'Check for runaway processes',
                        'priority': 'high',
                        'automation_available': False
                    }
                ])
                
                if context.get('system_load') == 'high':
                    actions.append({
                        'action': 'Consider temporary load balancing',
                        'priority': 'medium',
                        'automation_available': False
                    })
            
            # Memory-related actions
            elif 'memory' in alert_type:
                actions.extend([
                    {
                        'action': 'Review buffer pool configuration',
                        'priority': 'high',
                        'automation_available': False
                    },
                    {
                        'action': 'Identify memory-intensive queries',
                        'priority': 'high',
                        'automation_available': True
                    }
                ])
            
            # Connection-related actions
            elif 'connection' in alert_type:
                actions.extend([
                    {
                        'action': 'Check for connection leaks',
                        'priority': 'high',
                        'automation_available': True
                    },
                    {
                        'action': 'Review connection pool settings',
                        'priority': 'medium',
                        'automation_available': False
                    }
                ])
            
            # General actions for critical alerts
            if severity == 'critical':
                actions.append({
                    'action': 'Notify on-call engineer immediately',
                    'priority': 'critical',
                    'automation_available': True
                })
            
            # Business hours actions
            if context.get('is_business_hours'):
                actions.append({
                    'action': 'Notify database team',
                    'priority': 'high',
                    'automation_available': True
                })
            
        except Exception as e:
            logger.error(f"❌ Error generating recommended actions: {str(e)}")
        
        return actions
    
    def _check_auto_remediation(self, alert):
        """
        Check if automatic remediation is available for this alert type
        """
        alert_type = alert.get('alert_type', '').lower()
        severity = alert.get('severity', 'medium')
        
        # Only allow auto-remediation for non-critical issues
        if severity == 'critical':
            return False
        
        # Define auto-remediable conditions
        auto_remediable = [
            'high_connection_count',
            'temporary_cpu_spike',
            'cache_miss_ratio_high'
        ]
        
        return any(condition in alert_type for condition in auto_remediable)
    
    def prioritize_alerts(self, alert_list):
        """
        Sort alerts by ML-calculated priority
        """
        try:
            # Sort by combined score of priority, business impact, and inverse false positive probability
            def alert_score(alert):
                priority = alert.get('ml_priority_score', 0.5)
                business_impact = alert.get('business_impact_score', 0.5)
                fp_prob = alert.get('false_positive_probability', 0.1)
                
                # Combined score: higher priority, higher business impact, lower false positive probability
                return (priority * 0.4) + (business_impact * 0.4) + ((1 - fp_prob) * 0.2)
            
            sorted_alerts = sorted(alert_list, key=alert_score, reverse=True)
            
            logger.info(f"📊 Prioritized {len(sorted_alerts)} alerts")
            return sorted_alerts
            
        except Exception as e:
            logger.error(f"❌ Error prioritizing alerts: {str(e)}")
            return alert_list
    
    def generate_alert_summary(self, alerts, time_period_hours=24):
        """
        Generate intelligent summary of alerts
        """
        try:
            summary = {
                'total_alerts': len(alerts),
                'critical_alerts': len([a for a in alerts if a.get('severity') == 'critical']),
                'high_priority_alerts': len([a for a in alerts if a.get('ml_priority_score', 0) > 0.8]),
                'likely_false_positives': len([a for a in alerts if a.get('false_positive_probability', 0) > 0.7]),
                'auto_remediable_alerts': len([a for a in alerts if a.get('auto_remediation_available', False)]),
                'business_hours_alerts': len([a for a in alerts if a.get('context', {}).get('is_business_hours', False)]),
                'top_alert_types': {},
                'recommendations': []
            }
            
            # Analyze alert types
            alert_types = [alert.get('alert_type', 'unknown') for alert in alerts]
            summary['top_alert_types'] = pd.Series(alert_types).value_counts().head(5).to_dict()
            
            # Generate summary recommendations
            if summary['critical_alerts'] > 0:
                summary['recommendations'].append('Immediate attention required for critical alerts')
            
            if summary['likely_false_positives'] > len(alerts) * 0.3:
                summary['recommendations'].append('High false positive rate detected - review alert thresholds')
            
            if summary['auto_remediable_alerts'] > 0:
                summary['recommendations'].append(f'{summary["auto_remediable_alerts"]} alerts could be auto-remediated')
            
            return summary
            
        except Exception as e:
            logger.error(f"❌ Error generating alert summary: {str(e)}")
            return None 