"""
Query Performance Prediction Module

Analyzes SQL queries and predicts:
- Execution time
- Resource consumption
- Potential performance issues
- Optimization suggestions
"""

import numpy as np
import pandas as pd
import re
from datetime import datetime, timedelta
from sklearn.ensemble import RandomForestRegressor, GradientBoostingClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_absolute_error, classification_report
import joblib
import os
from django.conf import settings
import logging
from django.utils import timezone

logger = logging.getLogger(__name__)

class QueryPerformancePredictor:
    """
    Advanced query performance prediction and analysis
    """
    
    def __init__(self):
        self.execution_time_model = None
        self.resource_usage_model = None
        self.performance_classifier = None
        self.query_vectorizer = TfidfVectorizer(max_features=1000, stop_words='english')
        self.scaler = StandardScaler()
        self.label_encoder = LabelEncoder()
        self.model_path = os.path.join(settings.BASE_DIR, 'ml_models', 'query_analysis')
        self.ensure_model_directory()
        
    def ensure_model_directory(self):
        """Create model directory if it doesn't exist"""
        if not os.path.exists(self.model_path):
            os.makedirs(self.model_path)
    
    def extract_query_features(self, query_text):
        """
        Extract features from SQL query text
        """
        if not query_text or pd.isna(query_text):
            query_text = ""
        
        query_text = str(query_text).upper()
        
        features = {
            # Basic query characteristics
            'query_length': len(query_text),
            'word_count': len(query_text.split()),
            
            # SQL command types
            'is_select': 1 if 'SELECT' in query_text else 0,
            'is_insert': 1 if 'INSERT' in query_text else 0,
            'is_update': 1 if 'UPDATE' in query_text else 0,
            'is_delete': 1 if 'DELETE' in query_text else 0,
            
            # JOIN operations
            'join_count': len(re.findall(r'\bJOIN\b', query_text)),
            'inner_join_count': len(re.findall(r'\bINNER\s+JOIN\b', query_text)),
            'left_join_count': len(re.findall(r'\bLEFT\s+JOIN\b', query_text)),
            'right_join_count': len(re.findall(r'\bRIGHT\s+JOIN\b', query_text)),
            
            # Subqueries and complexity
            'subquery_count': query_text.count('(') - query_text.count('()'),
            'case_count': len(re.findall(r'\bCASE\b', query_text)),
            'union_count': len(re.findall(r'\bUNION\b', query_text)),
            
            # WHERE clause complexity
            'where_conditions': len(re.findall(r'\bAND\b|\bOR\b', query_text)),
            'has_where': 1 if 'WHERE' in query_text else 0,
            'has_group_by': 1 if 'GROUP BY' in query_text else 0,
            'has_order_by': 1 if 'ORDER BY' in query_text else 0,
            'has_having': 1 if 'HAVING' in query_text else 0,
            
            # Aggregation functions
            'aggregate_count': len(re.findall(r'\b(COUNT|SUM|AVG|MIN|MAX|DISTINCT)\b', query_text)),
            'distinct_count': len(re.findall(r'\bDISTINCT\b', query_text)),
            
            # Table operations
            'table_count': len(re.findall(r'\bFROM\s+\w+|\bJOIN\s+\w+', query_text)),
            
            # Performance-critical patterns
            'has_wildcard_select': 1 if 'SELECT *' in query_text else 0,
            'has_like': 1 if 'LIKE' in query_text else 0,
            'has_in_clause': 1 if ' IN (' in query_text else 0,
            'has_exists': 1 if 'EXISTS' in query_text else 0,
            'has_not_exists': 1 if 'NOT EXISTS' in query_text else 0,
            
            # Index hints and optimization
            'has_index_hint': 1 if any(hint in query_text for hint in ['INDEX', 'FORCE INDEX', 'USE INDEX']) else 0,
            'has_limit': 1 if 'LIMIT' in query_text or 'TOP' in query_text else 0,
        }
        
        return features
    
    def prepare_training_data(self, query_data):
        """
        Prepare training data from historical query performance
        """
        try:
            df = query_data.copy()
            
            # Extract query features
            query_features = []
            for query_text in df['query_text']:
                features = self.extract_query_features(query_text)
                query_features.append(features)
            
            feature_df = pd.DataFrame(query_features)
            
            # Add execution context features
            if 'execution_count' in df.columns:
                feature_df['log_execution_count'] = np.log1p(df['execution_count'])
            if 'avg_cpu_ms' in df.columns:
                feature_df['log_avg_cpu'] = np.log1p(df['avg_cpu_ms'])
            if 'avg_duration_ms' in df.columns:
                feature_df['log_avg_duration'] = np.log1p(df['avg_duration_ms'])
            
            # Add time-based features
            if 'last_execution' in df.columns:
                df['last_execution'] = pd.to_datetime(df['last_execution'])
                feature_df['hour'] = df['last_execution'].dt.hour
                feature_df['day_of_week'] = df['last_execution'].dt.dayofweek
                feature_df['is_business_hour'] = ((df['last_execution'].dt.hour >= 9) & 
                                                (df['last_execution'].dt.hour <= 17)).astype(int)
            
            # Create TF-IDF features for query text
            query_texts = df['query_text'].fillna('').astype(str)
            tfidf_features = self.query_vectorizer.fit_transform(query_texts)
            tfidf_df = pd.DataFrame(tfidf_features.toarray(), 
                                  columns=[f'tfidf_{i}' for i in range(tfidf_features.shape[1])])
            
            # Combine all features
            combined_features = pd.concat([feature_df.reset_index(drop=True), 
                                         tfidf_df.reset_index(drop=True)], axis=1)
            
            return combined_features, df
            
        except Exception as e:
            logger.error(f"❌ Error preparing training data: {str(e)}")
            return None, None
    
    def train_models(self, server_id, query_data):
        """
        Train query performance prediction models
        """
        try:
            logger.info(f"🤖 Training query performance models for server {server_id}")
            
            if len(query_data) < 100:
                logger.warning(f"⚠️ Insufficient query data for training: {len(query_data)} queries")
                return False
            
            # Prepare training data
            features, targets = self.prepare_training_data(query_data)
            if features is None:
                return False
            
            # Scale features
            X_scaled = self.scaler.fit_transform(features)
            
            # Train execution time predictor
            if 'avg_duration_ms' in targets.columns:
                y_duration = targets['avg_duration_ms'].values
                self.execution_time_model = RandomForestRegressor(
                    n_estimators=100,
                    max_depth=10,
                    random_state=42
                )
                self.execution_time_model.fit(X_scaled, y_duration)
                logger.info("✅ Execution time model trained")
            
            # Train resource usage predictor
            if 'total_cpu_ms' in targets.columns:
                y_cpu = targets['total_cpu_ms'].values
                self.resource_usage_model = RandomForestRegressor(
                    n_estimators=100,
                    max_depth=10,
                    random_state=42
                )
                self.resource_usage_model.fit(X_scaled, y_cpu)
                logger.info("✅ Resource usage model trained")
            
            # Train performance classifier (slow/fast queries)
            if 'avg_duration_ms' in targets.columns:
                # Create performance labels (slow > 95th percentile)
                duration_threshold = targets['avg_duration_ms'].quantile(0.95)
                y_performance = (targets['avg_duration_ms'] > duration_threshold).astype(int)
                
                self.performance_classifier = GradientBoostingClassifier(
                    n_estimators=100,
                    learning_rate=0.1,
                    max_depth=6,
                    random_state=42
                )
                self.performance_classifier.fit(X_scaled, y_performance)
                logger.info("✅ Performance classifier trained")
            
            # Save models
            model_data = {
                'execution_time_model': self.execution_time_model,
                'resource_usage_model': self.resource_usage_model,
                'performance_classifier': self.performance_classifier,
                'query_vectorizer': self.query_vectorizer,
                'scaler': self.scaler,
                'feature_names': list(features.columns)
            }
            
            model_file = os.path.join(self.model_path, f'query_models_{server_id}.joblib')
            joblib.dump(model_data, model_file)
            
            logger.info(f"✅ Query performance models saved for server {server_id}")
            return True
            
        except Exception as e:
            logger.error(f"❌ Error training query models: {str(e)}")
            return False
    
    def load_models(self, server_id):
        """Load trained models from disk"""
        try:
            model_file = os.path.join(self.model_path, f'query_models_{server_id}.joblib')
            
            if os.path.exists(model_file):
                model_data = joblib.load(model_file)
                self.execution_time_model = model_data.get('execution_time_model')
                self.resource_usage_model = model_data.get('resource_usage_model')
                self.performance_classifier = model_data.get('performance_classifier')
                self.query_vectorizer = model_data.get('query_vectorizer')
                self.scaler = model_data.get('scaler')
                return True
            return False
        except Exception as e:
            logger.error(f"❌ Error loading query models: {str(e)}")
            return False
    
    def predict_query_performance(self, server_id, query_text, execution_context=None):
        """
        Predict performance for a given query
        """
        try:
            # Load models if not in memory
            if self.execution_time_model is None:
                if not self.load_models(server_id):
                    logger.warning(f"⚠️ No trained query models found for server {server_id}")
                    return None
            
            # Extract features
            query_features = self.extract_query_features(query_text)
            
            # Add context features if provided
            if execution_context:
                query_features.update({
                    'hour': execution_context.get('hour', 12),
                    'day_of_week': execution_context.get('day_of_week', 1),
                    'is_business_hour': execution_context.get('is_business_hour', 1),
                    'log_execution_count': np.log1p(execution_context.get('execution_count', 1)),
                    'log_avg_cpu': 0,
                    'log_avg_duration': 0
                })
            else:
                # Default context
                query_features.update({
                    'hour': 12, 'day_of_week': 1, 'is_business_hour': 1,
                    'log_execution_count': 0, 'log_avg_cpu': 0, 'log_avg_duration': 0
                })
            
            # Create TF-IDF features
            tfidf_features = self.query_vectorizer.transform([query_text])
            tfidf_array = tfidf_features.toarray()[0]
            
            # Combine features
            feature_vector = list(query_features.values()) + list(tfidf_array)
            feature_vector = np.array(feature_vector).reshape(1, -1)
            
            # Scale features
            feature_vector_scaled = self.scaler.transform(feature_vector)
            
            predictions = {}
            
            # Predict execution time
            if self.execution_time_model:
                predicted_duration = self.execution_time_model.predict(feature_vector_scaled)[0]
                predictions['predicted_duration_ms'] = max(0, predicted_duration)
            
            # Predict resource usage
            if self.resource_usage_model:
                predicted_cpu = self.resource_usage_model.predict(feature_vector_scaled)[0]
                predictions['predicted_cpu_ms'] = max(0, predicted_cpu)
            
            # Predict performance category
            if self.performance_classifier:
                performance_prob = self.performance_classifier.predict_proba(feature_vector_scaled)[0]
                predictions['slow_query_probability'] = performance_prob[1] if len(performance_prob) > 1 else 0
                predictions['is_potentially_slow'] = performance_prob[1] > 0.5 if len(performance_prob) > 1 else False
            
            # Add optimization suggestions
            predictions['optimization_suggestions'] = self._generate_optimization_suggestions(query_features, query_text)
            
            return predictions
            
        except Exception as e:
            logger.error(f"❌ Error predicting query performance: {str(e)}")
            return None
    
    def _generate_optimization_suggestions(self, query_features, query_text):
        """Generate optimization suggestions based on query features"""
        suggestions = []
        
        # Check for common performance issues
        if query_features.get('has_wildcard_select', 0):
            suggestions.append({
                'type': 'performance',
                'message': 'Consider selecting specific columns instead of using SELECT *',
                'impact': 'medium'
            })
        
        if query_features.get('join_count', 0) > 3:
            suggestions.append({
                'type': 'complexity',
                'message': 'Query has many JOINs. Consider breaking into smaller queries or reviewing table design',
                'impact': 'high'
            })
        
        if query_features.get('subquery_count', 0) > 2:
            suggestions.append({
                'type': 'complexity',
                'message': 'Multiple subqueries detected. Consider using JOINs or CTEs for better performance',
                'impact': 'medium'
            })
        
        if query_features.get('has_like', 0) and '%' in query_text:
            suggestions.append({
                'type': 'indexing',
                'message': 'LIKE with wildcards may not use indexes efficiently. Consider full-text search if applicable',
                'impact': 'medium'
            })
        
        if not query_features.get('has_limit', 0) and query_features.get('is_select', 0):
            suggestions.append({
                'type': 'performance',
                'message': 'Consider adding LIMIT clause to avoid returning excessive rows',
                'impact': 'low'
            })
        
        if query_features.get('where_conditions', 0) > 5:
            suggestions.append({
                'type': 'performance',
                'message': 'Complex WHERE clause. Ensure proper indexing on filtered columns',
                'impact': 'high'
            })
        
        return suggestions
    
    def analyze_query_patterns(self, server_id, query_data, time_window_hours=24):
        """
        Analyze patterns in query performance over time
        """
        try:
            df = query_data.copy()
            df['last_execution'] = pd.to_datetime(df['last_execution'], utc=True)
            
            # Filter to time window - use timezone-aware datetime
            cutoff_time = timezone.now() - timedelta(hours=time_window_hours)
            df = df[df['last_execution'] >= cutoff_time]
            
            analysis = {
                'total_queries': len(df),
                'unique_queries': df['query_hash'].nunique() if 'query_hash' in df.columns else len(df),
                'avg_execution_time': df['avg_duration_ms'].mean() if 'avg_duration_ms' in df.columns else 0,
                'slow_queries': [],
                'frequent_queries': [],
                'resource_intensive_queries': []
            }
            
            # Identify slow queries (top 10% by duration)
            if 'avg_duration_ms' in df.columns and len(df) > 0:
                slow_threshold = df['avg_duration_ms'].quantile(0.9)
                slow_queries = df[df['avg_duration_ms'] > slow_threshold].nlargest(10, 'avg_duration_ms')
                analysis['slow_queries'] = slow_queries[['query_text', 'avg_duration_ms']].to_dict('records')
            
            # Identify frequent queries
            if 'execution_count' in df.columns and len(df) > 0:
                frequent_queries = df.nlargest(10, 'execution_count')
                analysis['frequent_queries'] = frequent_queries[['query_text', 'execution_count']].to_dict('records')
            
            # Identify resource-intensive queries
            if 'total_cpu_ms' in df.columns and len(df) > 0:
                resource_intensive = df.nlargest(10, 'total_cpu_ms')
                analysis['resource_intensive_queries'] = resource_intensive[['query_text', 'total_cpu_ms']].to_dict('records')
            
            return analysis
            
        except Exception as e:
            logger.error(f"❌ Error analyzing query patterns: {str(e)}")
            import traceback
            logger.error(f"❌ Query analysis traceback: {traceback.format_exc()}")
            return None 