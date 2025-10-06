"""
Performance Forecasting Module

Uses multiple ML algorithms to predict database performance metrics:
- CPU usage trends
- Memory utilization
- I/O patterns
- Connection growth

Enhanced with structural change resilience and feature versioning.
"""

import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.linear_model import LinearRegression
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import mean_absolute_error, mean_squared_error
import joblib
import os
import json
import hashlib
from django.conf import settings
from django.utils import timezone
import logging

logger = logging.getLogger(__name__)

class PerformanceForecaster:
    """
    Advanced performance forecasting using ensemble methods
    Enhanced with structural change resilience and feature versioning
    """
    
    def __init__(self):
        self.models = {}
        self.scalers = {}
        self.feature_schemas = {}  # Store feature schema versions
        self.model_path = os.path.join(settings.BASE_DIR, 'ml_models')
        self.ensure_model_directory()
        
    def ensure_model_directory(self):
        """Create model directory if it doesn't exist"""
        if not os.path.exists(self.model_path):
            os.makedirs(self.model_path)
    
    def get_feature_schema_hash(self, feature_columns):
        """
        Generate a hash of the feature schema for compatibility checking
        """
        feature_str = '_'.join(sorted(feature_columns))
        return hashlib.md5(feature_str.encode()).hexdigest()[:8]
    
    def save_feature_schema(self, server_id, target_column, feature_columns):
        """
        Save feature schema metadata for compatibility checking
        """
        schema_file = os.path.join(self.model_path, f'{target_column}_schema_{server_id}.json')
        schema_data = {
            'feature_columns': sorted(feature_columns),
            'feature_count': len(feature_columns),
            'schema_hash': self.get_feature_schema_hash(feature_columns),
            'created_at': datetime.now().isoformat(),
            'version': '1.0'
        }
        
        try:
            with open(schema_file, 'w') as f:
                json.dump(schema_data, f, indent=2)
            logger.info(f"💾 Saved feature schema for {target_column}: {len(feature_columns)} features")
        except Exception as e:
            logger.error(f"❌ Failed to save feature schema: {e}")
    
    def load_feature_schema(self, server_id, target_column):
        """
        Load saved feature schema for compatibility checking
        """
        schema_file = os.path.join(self.model_path, f'{target_column}_schema_{server_id}.json')
        
        if not os.path.exists(schema_file):
            return None
        
        try:
            with open(schema_file, 'r') as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"❌ Failed to load feature schema: {e}")
            return None
    
    def check_feature_compatibility(self, server_id, target_column, current_features):
        """
        Check if current features are compatible with trained model
        """
        saved_schema = self.load_feature_schema(server_id, target_column)
        
        if not saved_schema:
            logger.info(f"🔍 No saved schema found for {target_column}, will retrain")
            return False, "No saved schema"
        
        current_hash = self.get_feature_schema_hash(current_features)
        saved_hash = saved_schema.get('schema_hash', '')
        
        if current_hash != saved_hash:
            current_count = len(current_features)
            saved_count = saved_schema.get('feature_count', 0)
            
            logger.warning(f"⚠️ Feature schema mismatch for {target_column}:")
            logger.warning(f"   Current: {current_count} features (hash: {current_hash})")
            logger.warning(f"   Saved: {saved_count} features (hash: {saved_hash})")
            
            return False, f"Feature count mismatch: {current_count} vs {saved_count}"
        
        logger.info(f"✅ Feature schema compatible for {target_column}")
        return True, "Compatible"
    
    def prepare_features(self, df, target_column):
        """
        Create time-based features for forecasting with CONSISTENT feature generation
        This ensures the same features are always created regardless of data size
        """
        try:
            df = df.copy()
            
            # Validate input data
            if len(df) == 0:
                logger.warning(f"⚠️ Empty DataFrame provided for {target_column} feature preparation")
                return pd.DataFrame(), []
            
            # Check if target column exists
            if target_column not in df.columns:
                logger.error(f"❌ Target column '{target_column}' not found. Available: {list(df.columns)}")
                return pd.DataFrame(), []
            
            # Ensure timestamp column exists
            if 'timestamp' not in df.columns and 'created_at' in df.columns:
                df['timestamp'] = df['created_at']
            elif 'timestamp' not in df.columns:
                logger.error(f"❌ No timestamp column found. Available: {list(df.columns)}")
                return pd.DataFrame(), []
            
            # Convert timestamp and sort
            df['timestamp'] = pd.to_datetime(df['timestamp'], errors='coerce')
            df = df.dropna(subset=['timestamp'])
            df = df.sort_values('timestamp')
            
            if len(df) == 0:
                logger.error(f"❌ No valid timestamps found for {target_column}")
                return pd.DataFrame(), []
            
            # Create CONSISTENT basic time features (always the same)
            df['hour'] = df['timestamp'].dt.hour
            df['day_of_week'] = df['timestamp'].dt.dayofweek
            df['day_of_month'] = df['timestamp'].dt.day
            df['month'] = df['timestamp'].dt.month
            df['is_weekend'] = (df['day_of_week'] >= 5).astype(int)
            df['is_business_hour'] = ((df['hour'] >= 9) & (df['hour'] <= 17)).astype(int)
            
            # Add trend feature (time since first record in hours)
            df['hours_since_start'] = (df['timestamp'] - df['timestamp'].min()).dt.total_seconds() / 3600
            
            # FIXED rolling window features (always create the same set)
            fixed_window_sizes = [3, 5, 10]  # Always create these windows
            
            for window in fixed_window_sizes:
                # Create rolling features, even if we don't have enough data
                if len(df) >= window:
                    df[f'{target_column}_rolling_mean_{window}'] = df[target_column].rolling(
                        window=window, min_periods=1
                    ).mean()
                    df[f'{target_column}_rolling_std_{window}'] = df[target_column].rolling(
                        window=window, min_periods=1
                    ).std().fillna(0)
                else:
                    # If not enough data, use what we have or fill with current value
                    df[f'{target_column}_rolling_mean_{window}'] = df[target_column].expanding().mean()
                    df[f'{target_column}_rolling_std_{window}'] = df[target_column].expanding().std().fillna(0)
            
            # FIXED lag features (always create the same set)
            fixed_lag_values = [1, 2, 3, 6, 12]  # Always create these lags
            
            for lag in fixed_lag_values:
                if len(df) > lag:
                    df[f'{target_column}_lag_{lag}'] = df[target_column].shift(lag)
                else:
                    # If not enough data, use forward fill
                    df[f'{target_column}_lag_{lag}'] = df[target_column].shift(1).fillna(df[target_column])
            
            # FIXED difference features (always create these)
            df[f'{target_column}_diff_1'] = df[target_column].diff(1).fillna(0)
            
            if len(df) >= 24:
                df[f'{target_column}_diff_24'] = df[target_column].diff(24).fillna(0)
            else:
                # Create the feature anyway, filled with zeros or small differences
                df[f'{target_column}_diff_24'] = df[target_column].diff(1).fillna(0)
            
            # FIXED statistical features (always create these)
            df[f'{target_column}_pct_change'] = df[target_column].pct_change().fillna(0)
            df[f'{target_column}_zscore'] = (df[target_column] - df[target_column].mean()) / (df[target_column].std() + 1e-8)
            
            # Add CONSISTENT advanced features
            df[f'{target_column}_min'] = df[target_column].expanding().min()
            df[f'{target_column}_max'] = df[target_column].expanding().max()
            df[f'{target_column}_median'] = df[target_column].expanding().median()
            
            # Fill any remaining NaN values
            df = df.fillna(0)
            
            # Replace any infinite values
            df = df.replace([np.inf, -np.inf], 0)
            
            # Get feature columns (exclude timestamp and target) - CONSISTENT ORDER
            feature_cols = [col for col in df.columns if col not in ['timestamp', target_column]]
            feature_cols = sorted(feature_cols)  # Ensure consistent ordering
            
            logger.info(f"📊 Generated {len(feature_cols)} CONSISTENT features for {target_column}")
            logger.debug(f"📊 Feature columns: {feature_cols}")
            
            return df, feature_cols
            
        except Exception as e:
            logger.error(f"❌ Error in prepare_features for {target_column}: {str(e)}")
            import traceback
            logger.error(f"❌ Full traceback: {traceback.format_exc()}")
            return pd.DataFrame(), []
    
    def train_model(self, server_id, metric_data, target_column, forecast_hours=24):
        """
        Train forecasting model for a specific metric with enhanced robustness
        """
        try:
            logger.info(f"🤖 Training {target_column} model for server {server_id}")
            
            if len(metric_data) < 20:  # Reduced minimum requirement
                logger.warning(f"⚠️ Insufficient data for {target_column} model: {len(metric_data)} points (minimum: 20)")
                return False
            
            # Debug: Log DataFrame info
            logger.info(f"📊 Input data shape: {metric_data.shape}")
            logger.info(f"📊 Available columns: {list(metric_data.columns)}")
            logger.info(f"📊 Target column: {target_column}")
            
            # Prepare data and get feature columns
            df, feature_cols = self.prepare_features(metric_data, target_column)
            
            if len(df) == 0 or len(feature_cols) == 0:
                logger.error(f"❌ prepare_features failed for {target_column}")
                return False
            
            # Check for feature compatibility and clean old models if incompatible
            compatible, reason = self.check_feature_compatibility(server_id, target_column, feature_cols)
            if not compatible:
                logger.info(f"🔄 Feature schema changed for {target_column}: {reason}")
                self.clean_incompatible_models(server_id, target_column)
            
            logger.info(f"📊 Using {len(feature_cols)} features for {target_column}")
            
            X = df[feature_cols].values
            y = df[target_column].values
            
            # Validate data quality
            if np.any(np.isnan(X)) or np.any(np.isnan(y)):
                logger.error(f"❌ NaN values found in training data for {target_column}")
                return False
            
            if np.any(np.isinf(X)) or np.any(np.isinf(y)):
                logger.error(f"❌ Infinite values found in training data for {target_column}")
                return False
            
            # Initialize scaler
            scaler = StandardScaler()
            
            try:
                # Scale features using DataFrame to preserve feature names
                X_df = df[feature_cols]  # Use DataFrame instead of numpy array
                X_scaled = scaler.fit_transform(X_df)
                
                # Train model with robust parameters
                model = GradientBoostingRegressor(
                    n_estimators=50,  # Reduced for faster training
                    learning_rate=0.1,
                    max_depth=4,  # Reduced to prevent overfitting
                    random_state=42,
                    subsample=0.8,
                    validation_fraction=0.1,
                    n_iter_no_change=10,
                    tol=1e-4
                )
                
                model.fit(X_scaled, y)
                
                # Save model, scaler, and schema
                model_file = os.path.join(self.model_path, f'{target_column}_model_{server_id}.joblib')
                scaler_file = os.path.join(self.model_path, f'{target_column}_scaler_{server_id}.joblib')
                
                joblib.dump(model, model_file)
                joblib.dump(scaler, scaler_file)
                self.save_feature_schema(server_id, target_column, feature_cols)
                
                # Store in memory
                self.models[target_column] = model
                self.scalers[target_column] = scaler
                self.feature_schemas[target_column] = feature_cols
                
                # Calculate accuracy metrics
                predictions = model.predict(X_scaled)
                mae = mean_absolute_error(y, predictions)
                rmse = np.sqrt(mean_squared_error(y, predictions))
                
                logger.info(f"✅ {target_column} model trained successfully")
                logger.info(f"📊 Model metrics - MAE: {mae:.2f}, RMSE: {rmse:.2f}")
                logger.info(f"📊 Feature count: {len(feature_cols)}")
                
                return True
                
            except Exception as training_error:
                logger.error(f"❌ Model training failed for {target_column}: {str(training_error)}")
                return False
            
        except Exception as e:
            logger.error(f"❌ Error training {target_column} model: {str(e)}")
            import traceback
            logger.error(f"❌ Full traceback: {traceback.format_exc()}")
            return False
    
    def load_model(self, server_id, target_column):
        """Load trained model from disk with compatibility checking"""
        try:
            model_file = os.path.join(self.model_path, f'{target_column}_model_{server_id}.joblib')
            scaler_file = os.path.join(self.model_path, f'{target_column}_scaler_{server_id}.joblib')
            
            # Check if files exist
            if not os.path.exists(model_file) or not os.path.exists(scaler_file):
                logger.info(f"📂 Model files not found for {target_column}")
                self.clear_cached_model(target_column)
                return False
            
            # Load schema to validate compatibility
            schema = self.load_feature_schema(server_id, target_column)
            if not schema:
                logger.warning(f"⚠️ No feature schema found for {target_column}, may be incompatible")
            
            # Load model and scaler
            model = joblib.load(model_file)
            scaler = joblib.load(scaler_file)
            
            # Store in memory
            self.models[target_column] = model
            self.scalers[target_column] = scaler
            if schema:
                self.feature_schemas[target_column] = schema.get('feature_columns', [])
            
            logger.info(f"✅ Loaded model for {target_column}")
            return True
            
        except Exception as e:
            logger.error(f"❌ Error loading model for {target_column}: {str(e)}")
            self.clear_cached_model(target_column)
            return False
    
    def clear_cached_model(self, target_column):
        """Clear cached model data"""
        for cache in [self.models, self.scalers, self.feature_schemas]:
            if target_column in cache:
                del cache[target_column]
    
    def clean_incompatible_models(self, server_id, target_column=None):
        """
        Clean incompatible model files for a server or specific target
        """
        try:
            if target_column:
                # Clean specific target column
                patterns = [f'{target_column}_model_{server_id}.joblib', 
                           f'{target_column}_scaler_{server_id}.joblib',
                           f'{target_column}_schema_{server_id}.json']
                logger.info(f"🗑️ Cleaning incompatible models for {target_column}")
            else:
                # Clean all models for server
                patterns = [f'*_{server_id}.joblib', f'*_{server_id}.json']
                logger.info(f"🗑️ Cleaning all models for server {server_id}")
            
            cleaned_count = 0
            for pattern in patterns:
                if '*' in pattern:
                    # Handle wildcard patterns
                    import glob
                    files = glob.glob(os.path.join(self.model_path, pattern))
                    for file_path in files:
                        try:
                            os.remove(file_path)
                            cleaned_count += 1
                            logger.info(f"🗑️ Removed: {os.path.basename(file_path)}")
                        except Exception as e:
                            logger.error(f"❌ Failed to remove {file_path}: {e}")
                else:
                    # Handle specific files
                    file_path = os.path.join(self.model_path, pattern)
                    if os.path.exists(file_path):
                        try:
                            os.remove(file_path)
                            cleaned_count += 1
                            logger.info(f"🗑️ Removed: {pattern}")
                        except Exception as e:
                            logger.error(f"❌ Failed to remove {file_path}: {e}")
            
            # Clear from memory cache
            if target_column:
                self.clear_cached_model(target_column)
            else:
                # Clear all cached models
                self.models.clear()
                self.scalers.clear()
                self.feature_schemas.clear()
            
            logger.info(f"✅ Cleaned {cleaned_count} model files")
            return cleaned_count
            
        except Exception as e:
            logger.error(f"❌ Error cleaning models: {str(e)}")
            return 0
    
    def forecast(self, server_id, recent_data, target_column, forecast_hours=24):
        """
        Generate forecasts for the specified metric
        """
        try:
            # Check if we have valid cached models, otherwise try to load from disk
            model_file = os.path.join(self.model_path, f'{target_column}_model_{server_id}.joblib')
            scaler_file = os.path.join(self.model_path, f'{target_column}_scaler_{server_id}.joblib')
            
            # If files don't exist, clear any cached models and return None
            if not os.path.exists(model_file) or not os.path.exists(scaler_file):
                if target_column in self.models:
                    del self.models[target_column]
                if target_column in self.scalers:
                    del self.scalers[target_column]
                logger.warning(f"⚠️ No trained model found for {target_column}")
                return None
            
            # Load model if not in memory or if we need to reload
            if target_column not in self.models or self.models[target_column] is None:
                if not self.load_model(server_id, target_column):
                    logger.warning(f"⚠️ No trained model found for {target_column}")
                    return None
            
            # Prepare recent data - handle tuple return
            prepared_result = self.prepare_features(recent_data, target_column)
            
            if isinstance(prepared_result, tuple):
                df, feature_cols = prepared_result
            else:
                df = prepared_result
                feature_cols = [col for col in df.columns if col not in ['timestamp', target_column]]
            
            if len(df) == 0:
                logger.warning(f"⚠️ No prepared data available for {target_column} forecasting")
                return None
            
            # Generate future timestamps
            last_timestamp = df['timestamp'].max()
            future_timestamps = [
                last_timestamp + timedelta(hours=i) 
                for i in range(1, forecast_hours + 1)
            ]
            
            predictions = []
            current_data = df.copy()
            
            # Iterative forecasting
            for future_time in future_timestamps:
                # Create future features
                future_features = self._create_future_features(current_data, future_time, target_column)
                
                # Make prediction using pandas DataFrame to preserve feature names
                # Use the EXACT same feature columns order as during training
                if target_column in self.feature_schemas and self.feature_schemas[target_column]:
                    # Use saved feature schema for consistent ordering
                    feature_cols_ordered = self.feature_schemas[target_column]
                else:
                    # Fallback to available columns (excluding timestamp and target)
                    feature_cols_ordered = [col for col in future_features.columns if col not in ['timestamp', target_column]]
                
                # Ensure all required features are present, fill missing with 0
                for col in feature_cols_ordered:
                    if col not in future_features.columns:
                        future_features[col] = 0
                
                X_future_df = future_features[feature_cols_ordered]
                
                # Check scaler availability and feature compatibility
                if target_column not in self.scalers:
                    logger.error(f"❌ Scaler not found for {target_column}")
                    return None
                
                try:
                    # Use DataFrame to preserve feature names and avoid sklearn warnings
                    X_future_scaled = self.scalers[target_column].transform(X_future_df)
                except ValueError as ve:
                    if "features" in str(ve):
                        logger.warning(f"⚠️ Feature mismatch for {target_column}: {str(ve)}")
                        logger.info(f"🔄 Removing old model due to feature mismatch")
                        
                        # Remove old model files
                        try:
                            if os.path.exists(model_file):
                                os.remove(model_file)
                                logger.info(f"🗑️ Removed model file: {model_file}")
                            if os.path.exists(scaler_file):
                                os.remove(scaler_file)
                                logger.info(f"🗑️ Removed scaler file: {scaler_file}")
                        except Exception as e:
                            logger.error(f"❌ Error removing files: {e}")
                        
                        # Clear in-memory models and scalers
                        if target_column in self.models:
                            del self.models[target_column]
                        if target_column in self.scalers:
                            del self.scalers[target_column]
                        
                        logger.info(f"✅ Cleared in-memory models for {target_column}")
                        return None
                    else:
                        raise ve
                
                prediction = self.models[target_column].predict(X_future_scaled)[0]
                
                # Calculate simple confidence intervals (±10% for basic forecasting)
                confidence_margin = abs(prediction) * 0.1
                upper_bound = max(0, prediction + confidence_margin)
                lower_bound = max(0, prediction - confidence_margin)
                
                predictions.append({
                    'timestamp': future_time,
                    'predicted_value': max(0, prediction),  # Ensure non-negative
                    'metric': target_column,
                    'confidence_intervals': {
                        'upper': upper_bound,
                        'lower': lower_bound
                    }
                })
                
                # Add prediction to current data for next iteration
                new_row = future_features.copy()
                new_row[target_column] = prediction
                current_data = pd.concat([current_data, new_row], ignore_index=True)
                
                # Keep only recent data to avoid memory issues
                if len(current_data) > 200:
                    current_data = current_data.tail(100)
            
            logger.info(f"📈 Generated {len(predictions)} predictions for {target_column}")
            return predictions
            
        except Exception as e:
            logger.error(f"❌ Error generating forecast for {target_column}: {str(e)}")
            import traceback
            logger.error(f"❌ Forecast traceback: {traceback.format_exc()}")
            return None
    
    def _create_future_features(self, historical_data, future_timestamp, target_column):
        """Create CONSISTENT features for a future timestamp matching prepare_features"""
        # Create base future row
        future_row = pd.DataFrame({
            'timestamp': [future_timestamp],
            target_column: [0]  # Will be predicted
        })
        
        # Add CONSISTENT time-based features (matching prepare_features)
        future_row['hour'] = future_timestamp.hour
        future_row['day_of_week'] = future_timestamp.weekday()
        future_row['day_of_month'] = future_timestamp.day
        future_row['month'] = future_timestamp.month
        future_row['is_weekend'] = int(future_timestamp.weekday() >= 5)
        future_row['is_business_hour'] = int(9 <= future_timestamp.hour <= 17)
        
        # Add hours_since_start (calculate from first timestamp in historical data)
        first_timestamp = historical_data['timestamp'].min()
        future_row['hours_since_start'] = (future_timestamp - first_timestamp).total_seconds() / 3600
        
        # CRITICAL: Add system metrics from most recent historical data
        # This ensures we have the same base features that were used during training
        last_row = historical_data.iloc[-1]
        
        # Copy system metrics (non-target features that were available during training)
        system_metrics = ['buffer_cache_hit_ratio', 'page_reads_per_sec', 'page_writes_per_sec', 
                         'memory_usage_mb', 'total_memory_mb', 'memory_usage_percent']
        
        for metric in system_metrics:
            if metric in last_row and metric != target_column:
                future_row[metric] = last_row[metric]
        
        # Add CPU usage if it's not the target (for memory/connections forecasting)
        if 'cpu_usage_percent' in last_row and target_column != 'cpu_usage_percent':
            future_row['cpu_usage_percent'] = last_row['cpu_usage_percent']
        
        # Add user connections if it's not the target (for CPU/memory forecasting)  
        if 'user_connections' in last_row and target_column != 'user_connections':
            future_row['user_connections'] = last_row['user_connections']
        
        # Get recent values for rolling and lag features
        recent_values = historical_data[target_column].tail(50).values
        
        # CONSISTENT Rolling features (matching prepare_features: 3, 5, 10)
        for window in [3, 5, 10]:
            if len(recent_values) >= window:
                future_row[f'{target_column}_rolling_mean_{window}'] = np.mean(recent_values[-window:])
                future_row[f'{target_column}_rolling_std_{window}'] = np.std(recent_values[-window:])
            else:
                future_row[f'{target_column}_rolling_mean_{window}'] = np.mean(recent_values)
                future_row[f'{target_column}_rolling_std_{window}'] = np.std(recent_values) if len(recent_values) > 1 else 0
        
        # CONSISTENT Lag features (matching prepare_features: 1, 2, 3, 6, 12)
        for lag in [1, 2, 3, 6, 12]:
            if len(recent_values) >= lag:
                future_row[f'{target_column}_lag_{lag}'] = recent_values[-lag]
            else:
                future_row[f'{target_column}_lag_{lag}'] = recent_values[-1] if len(recent_values) > 0 else 0
        
        # CONSISTENT Diff and trend features
        if len(recent_values) >= 2:
            future_row[f'{target_column}_diff_1'] = recent_values[-1] - recent_values[-2]
            future_row[f'{target_column}_pct_change'] = (recent_values[-1] - recent_values[-2]) / recent_values[-2] if recent_values[-2] != 0 else 0
        else:
            future_row[f'{target_column}_diff_1'] = 0
            future_row[f'{target_column}_pct_change'] = 0
        
        # Always create diff_24 feature (matching prepare_features)
        if len(recent_values) >= 24:
            future_row[f'{target_column}_diff_24'] = recent_values[-1] - recent_values[-24]
        else:
            future_row[f'{target_column}_diff_24'] = recent_values[-1] - recent_values[-2] if len(recent_values) >= 2 else 0
        
        # CONSISTENT statistical features (matching prepare_features)
        if len(recent_values) > 0:
            mean_val = np.mean(recent_values)
            std_val = np.std(recent_values) + 1e-8
            future_row[f'{target_column}_zscore'] = (recent_values[-1] - mean_val) / std_val
            
            # Add expanding min/max/median features
            future_row[f'{target_column}_min'] = np.min(recent_values)
            future_row[f'{target_column}_max'] = np.max(recent_values)
            future_row[f'{target_column}_median'] = np.median(recent_values)
        else:
            future_row[f'{target_column}_zscore'] = 0
            future_row[f'{target_column}_min'] = 0
            future_row[f'{target_column}_max'] = 0
            future_row[f'{target_column}_median'] = 0
        
        return future_row.fillna(0)
    
    def get_forecast_accuracy(self, server_id, target_column):
        """Get accuracy metrics for the model"""
        try:
            model_file = os.path.join(self.model_path, f'{target_column}_model_{server_id}.joblib')
            if not os.path.exists(model_file):
                return None
                
            # This is a simplified version - in production you'd want to track this more systematically
            return {
                'model_exists': True,
                'last_trained': os.path.getmtime(model_file),
                'algorithm': 'Gradient Boosting Regressor'
            }
        except Exception as e:
            logger.error(f"❌ Error getting accuracy for {target_column}: {str(e)}")
            return None
    
    def retrain_if_needed(self, server_id, metric_data, target_column, min_accuracy=0.8):
        """
        Retrain model if accuracy has degraded or model is old
        """
        try:
            model_file = os.path.join(self.model_path, f'{target_column}_model_{server_id}.joblib')
            
            # Check if model exists and is recent (less than 7 days old)
            if os.path.exists(model_file):
                model_age = datetime.now().timestamp() - os.path.getmtime(model_file)
                if model_age < 7 * 24 * 3600:  # 7 days in seconds
                    return False  # Model is recent enough
            
            # Retrain the model
            logger.info(f"🔄 Retraining {target_column} model for server {server_id}")
            return self.train_model(server_id, metric_data, target_column)
            
        except Exception as e:
            logger.error(f"❌ Error in retrain check for {target_column}: {str(e)}")
            return False 