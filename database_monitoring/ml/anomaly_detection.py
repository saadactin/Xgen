"""
Anomaly Detection Module

Detects unusual patterns in database performance using:
- Isolation Forest
- One-Class SVM
- Statistical methods (Z-score, IQR)
- Time series anomaly detection
"""

import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from sklearn.ensemble import IsolationForest
from sklearn.svm import OneClassSVM
from sklearn.preprocessing import StandardScaler
from sklearn.cluster import DBSCAN
from scipy import stats
import joblib
import os
from django.conf import settings
from django.utils import timezone
import logging

logger = logging.getLogger(__name__)

class AnomalyDetector:
    """
    Multi-algorithm anomaly detection system
    """
    
    def __init__(self):
        self.models = {}
        self.scalers = {}
        self.thresholds = {}
        self.model_path = os.path.join(settings.BASE_DIR, 'ml_models', 'anomaly')
        self.ensure_model_directory()
        
    def ensure_model_directory(self):
        """Create model directory if it doesn't exist"""
        if not os.path.exists(self.model_path):
            os.makedirs(self.model_path)
    
    def prepare_features(self, df):
        """
        Prepare features for anomaly detection
        """
        df = df.copy()
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        df = df.sort_values('timestamp')
        
        # Add time-based features
        df['hour'] = df['timestamp'].dt.hour
        df['day_of_week'] = df['timestamp'].dt.dayofweek
        df['is_weekend'] = (df['day_of_week'] >= 5).astype(int)
        df['is_business_hour'] = ((df['hour'] >= 9) & (df['hour'] <= 17)).astype(int)
        
        # Rolling statistics
        metrics = ['cpu_usage_percent', 'memory_usage_percent', 'user_connections', 
                  'buffer_cache_hit_ratio', 'page_reads_per_sec', 'page_writes_per_sec']
        
        for metric in metrics:
            if metric in df.columns:
                # Rolling means and std devs
                df[f'{metric}_rolling_mean_10'] = df[metric].rolling(window=10, min_periods=1).mean()
                df[f'{metric}_rolling_std_10'] = df[metric].rolling(window=10, min_periods=1).std().fillna(0)
                
                # Rate of change
                df[f'{metric}_diff'] = df[metric].diff().fillna(0)
                df[f'{metric}_pct_change'] = df[metric].pct_change().fillna(0)
                
                # Z-score relative to recent history
                rolling_mean = df[metric].rolling(window=50, min_periods=10).mean()
                rolling_std = df[metric].rolling(window=50, min_periods=10).std()
                df[f'{metric}_zscore'] = ((df[metric] - rolling_mean) / rolling_std).fillna(0)
        
        return df.fillna(0)
    
    def train_anomaly_models(self, server_id, historical_data):
        """
        Train multiple anomaly detection models
        """
        try:
            logger.info(f"🤖 Training anomaly detection models for server {server_id}")
            
            if len(historical_data) < 100:
                logger.warning(f"⚠️ Insufficient data for anomaly training: {len(historical_data)} points")
                return False
            
            # Prepare features
            df = self.prepare_features(historical_data)
            
            # Select feature columns (exclude non-numeric and ID columns)
            exclude_cols = ['timestamp', 'id', 'server_id', 'server']
            feature_cols = []
            
            for col in df.columns:
                if (col not in exclude_cols and 
                    df[col].dtype in ['int64', 'float64', 'int32', 'float32'] and
                    not df[col].isna().all()):
                    feature_cols.append(col)
            
            if len(feature_cols) < 3:
                logger.warning(f"⚠️ Too few valid features for anomaly training: {len(feature_cols)}")
                return False
            
            X = df[feature_cols].fillna(0).values
            
            # Scale features
            scaler = StandardScaler()
            X_scaled = scaler.fit_transform(X)
            
            # Train Isolation Forest
            isolation_forest = IsolationForest(
                contamination=0.1,  # Expect 10% anomalies
                random_state=42,
                n_estimators=100
            )
            isolation_forest.fit(X_scaled)
            
            # Train One-Class SVM
            one_class_svm = OneClassSVM(
                nu=0.1,  # Expected fraction of outliers
                kernel='rbf',
                gamma='scale'
            )
            one_class_svm.fit(X_scaled)
            
            # Calculate statistical thresholds
            thresholds = self._calculate_statistical_thresholds(df)
            
            # Save models
            self.models[server_id] = {
                'isolation_forest': isolation_forest,
                'one_class_svm': one_class_svm,
                'feature_columns': feature_cols
            }
            self.scalers[server_id] = scaler
            self.thresholds[server_id] = thresholds
            
            # Persist to disk
            model_file = os.path.join(self.model_path, f'anomaly_models_{server_id}.joblib')
            joblib.dump({
                'models': self.models[server_id],
                'scaler': scaler,
                'thresholds': thresholds
            }, model_file)
            
            logger.info(f"✅ Anomaly detection models trained for server {server_id}")
            return True
            
        except Exception as e:
            logger.error(f"❌ Error training anomaly models: {str(e)}")
            return False
    
    def _calculate_statistical_thresholds(self, df):
        """Calculate statistical thresholds for anomaly detection"""
        thresholds = {}
        
        metrics = ['cpu_usage_percent', 'memory_usage_percent', 'user_connections', 
                  'buffer_cache_hit_ratio', 'page_reads_per_sec', 'page_writes_per_sec']
        
        for metric in metrics:
            if metric in df.columns:
                values = df[metric].dropna()
                if len(values) > 0:
                    thresholds[metric] = {
                        'mean': values.mean(),
                        'std': values.std(),
                        'q95': values.quantile(0.95),
                        'q99': values.quantile(0.99),
                        'iqr_lower': values.quantile(0.25) - 1.5 * (values.quantile(0.75) - values.quantile(0.25)),
                        'iqr_upper': values.quantile(0.75) + 1.5 * (values.quantile(0.75) - values.quantile(0.25))
                    }
        
        return thresholds
    
    def load_models(self, server_id):
        """Load trained models from disk"""
        try:
            model_file = os.path.join(self.model_path, f'anomaly_models_{server_id}.joblib')
            
            if os.path.exists(model_file):
                data = joblib.load(model_file)
                self.models[server_id] = data['models']
                self.scalers[server_id] = data['scaler']
                self.thresholds[server_id] = data['thresholds']
                return True
            return False
        except Exception as e:
            logger.error(f"❌ Error loading anomaly models: {str(e)}")
            return False
    
    def detect_anomalies(self, server_id, current_data):
        """
        Detect anomalies in current data using multiple methods
        """
        try:
            # Load models if not in memory
            if server_id not in self.models:
                if not self.load_models(server_id):
                    logger.warning(f"⚠️ No trained anomaly models found for server {server_id}")
                    return self._basic_anomaly_detection(current_data)
            
            # Prepare features
            df = self.prepare_features(current_data)
            
            if len(df) == 0:
                return []
            
            feature_cols = self.models[server_id]['feature_columns']
            
            # Only use features that exist in current data
            available_feature_cols = [col for col in feature_cols if col in df.columns]
            
            if len(available_feature_cols) == 0:
                logger.warning(f"⚠️ No feature columns available for anomaly detection")
                return self._basic_anomaly_detection(current_data)
            
            # If we're missing significant features, fall back to basic detection
            if len(available_feature_cols) < len(feature_cols) * 0.7:
                logger.warning(f"⚠️ Too many missing features ({len(available_feature_cols)}/{len(feature_cols)}), using basic detection")
                return self._basic_anomaly_detection(current_data)
            
            X = df[available_feature_cols].fillna(0).values
            
            # Handle scaler mismatch - retrain if dimensions don't match
            try:
                X_scaled = self.scalers[server_id].transform(X)
            except ValueError as ve:
                logger.warning(f"⚠️ Scaler dimension mismatch: {str(ve)}")
                logger.info(f"🔄 Available features: {len(available_feature_cols)}, Expected: {X.shape[1]}")
                logger.info(f"📋 Missing features: {set(feature_cols) - set(available_feature_cols)}")
                logger.info(f"🤖 Using basic detection - consider retraining models for current data schema")
                return self._basic_anomaly_detection(current_data)
            
            # Get predictions from all models
            isolation_predictions = self.models[server_id]['isolation_forest'].predict(X_scaled)
            svm_predictions = self.models[server_id]['one_class_svm'].predict(X_scaled)
            
            # Get anomaly scores
            isolation_scores = self.models[server_id]['isolation_forest'].decision_function(X_scaled)
            svm_scores = self.models[server_id]['one_class_svm'].decision_function(X_scaled)
            
            anomalies = []
            
            for i, (_, row) in enumerate(df.iterrows()):
                # Combine model predictions
                is_anomaly_isolation = isolation_predictions[i] == -1
                is_anomaly_svm = svm_predictions[i] == -1
                
                # Statistical anomaly detection
                statistical_anomalies = self._detect_statistical_anomalies(row, server_id)
                
                # Combine all methods
                is_anomaly = is_anomaly_isolation or is_anomaly_svm or len(statistical_anomalies) > 0
                
                if is_anomaly:
                    anomaly_info = {
                        'timestamp': row['timestamp'],
                        'server_id': server_id,
                        'anomaly_score': float((isolation_scores[i] + svm_scores[i]) / 2),
                        'detection_methods': [],
                        'affected_metrics': [],
                        'severity': 'medium'
                    }
                    
                    if is_anomaly_isolation:
                        anomaly_info['detection_methods'].append('isolation_forest')
                    if is_anomaly_svm:
                        anomaly_info['detection_methods'].append('one_class_svm')
                    if statistical_anomalies:
                        anomaly_info['detection_methods'].append('statistical')
                        anomaly_info['affected_metrics'].extend(statistical_anomalies)
                    
                    # Determine severity
                    if len(anomaly_info['detection_methods']) >= 2:
                        anomaly_info['severity'] = 'high'
                    elif abs(anomaly_info['anomaly_score']) > 0.5:
                        anomaly_info['severity'] = 'high'
                    
                    anomalies.append(anomaly_info)
            
            logger.info(f"🔍 Detected {len(anomalies)} anomalies for server {server_id}")
            return anomalies
            
        except Exception as e:
            logger.error(f"❌ Error detecting anomalies: {str(e)}")
            return []
    
    def _detect_statistical_anomalies(self, row, server_id):
        """Detect anomalies using statistical methods"""
        statistical_anomalies = []
        
        if server_id not in self.thresholds:
            return statistical_anomalies
        
        thresholds = self.thresholds[server_id]
        
        for metric, threshold_data in thresholds.items():
            if metric in row:
                value = row[metric]
                
                # Z-score anomaly (3 standard deviations)
                z_score = abs((value - threshold_data['mean']) / threshold_data['std']) if threshold_data['std'] > 0 else 0
                
                # IQR anomaly
                is_iqr_anomaly = value < threshold_data['iqr_lower'] or value > threshold_data['iqr_upper']
                
                # Percentile anomaly
                is_percentile_anomaly = value > threshold_data['q99']
                
                if z_score > 3 or is_iqr_anomaly or is_percentile_anomaly:
                    statistical_anomalies.append({
                        'metric': metric,
                        'value': value,
                        'z_score': z_score,
                        'threshold_type': 'z_score' if z_score > 3 else ('iqr' if is_iqr_anomaly else 'percentile')
                    })
        
        return statistical_anomalies
    
    def _basic_anomaly_detection(self, current_data):
        """Basic anomaly detection when no trained models available"""
        try:
            df = current_data.copy()
            df['timestamp'] = pd.to_datetime(df['timestamp'])
            
            anomalies = []
            metrics = ['cpu_usage_percent', 'memory_usage_percent', 'user_connections']
            
            for metric in metrics:
                if metric in df.columns:
                    values = df[metric].dropna()
                    if len(values) > 10:
                        # Simple z-score based detection
                        z_scores = np.abs(stats.zscore(values))
                        anomaly_indices = np.where(z_scores > 3)[0]
                        
                        for idx in anomaly_indices:
                            anomalies.append({
                                'timestamp': df.iloc[idx]['timestamp'],
                                'anomaly_score': float(z_scores[idx]),
                                'detection_methods': ['basic_statistical'],
                                'affected_metrics': [{'metric': metric, 'value': values.iloc[idx]}],
                                'severity': 'medium'
                            })
            
            return anomalies
            
        except Exception as e:
            logger.error(f"❌ Error in basic anomaly detection: {str(e)}")
            return []
    
    def get_anomaly_summary(self, server_id, time_range_hours=24):
        """Get summary of recent anomalies"""
        try:
            # This would typically query a database of stored anomalies
            # For now, return a placeholder structure
            return {
                'total_anomalies': 0,
                'high_severity': 0,
                'medium_severity': 0,
                'low_severity': 0,
                'most_affected_metrics': [],
                'time_range_hours': time_range_hours
            }
        except Exception as e:
            logger.error(f"❌ Error getting anomaly summary: {str(e)}")
            return None
    
    def retrain_if_needed(self, server_id, historical_data, max_age_days=7):
        """Retrain anomaly models if they're too old"""
        try:
            model_file = os.path.join(self.model_path, f'anomaly_models_{server_id}.joblib')
            
            if os.path.exists(model_file):
                model_age = datetime.now().timestamp() - os.path.getmtime(model_file)
                if model_age < max_age_days * 24 * 3600:
                    return False  # Model is recent enough
            
            # Retrain models
            logger.info(f"🔄 Retraining anomaly models for server {server_id}")
            return self.train_anomaly_models(server_id, historical_data)
            
        except Exception as e:
            logger.error(f"❌ Error in anomaly retrain check: {str(e)}")
            return False 