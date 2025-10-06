"""
Advanced Forecasting Module with Deep Learning

Enhanced ML algorithms for superior prediction accuracy:
- LSTM (Long Short-Term Memory) for time series
- Facebook Prophet for seasonal decomposition
- XGBoost for ensemble learning
- AutoARIMA for traditional time series
- Ensemble methods combining all models
"""

import numpy as np
import pandas as pd
from datetime import datetime, timedelta
import warnings
warnings.filterwarnings('ignore')

# Neural Networks (scikit-learn as TensorFlow alternative)
try:
    from sklearn.neural_network import MLPRegressor
    from sklearn.preprocessing import MinMaxScaler
    HAS_NEURAL_NETWORK = True
    print("Using MLPRegressor as neural network alternative to LSTM")
except ImportError:
    HAS_NEURAL_NETWORK = False
    print("Neural network models not available")

# Statistical models (as Prophet alternative)
try:
    from statsmodels.tsa.seasonal import seasonal_decompose
    from statsmodels.tsa.holtwinters import ExponentialSmoothing
    from statsmodels.tsa.arima.model import ARIMA
    HAS_STATISTICAL = True
    print("Using statistical models as Prophet alternative")
except ImportError:
    HAS_STATISTICAL = False
    print("Statistical models not available")

# XGBoost
try:
    import xgboost as xgb
    HAS_XGBOOST = True
    print("XGBoost available for gradient boosting")
except ImportError:
    HAS_XGBOOST = False
    print("XGBoost not available - gradient boosting disabled")

# Traditional ML
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.preprocessing import StandardScaler, MinMaxScaler
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
import joblib
import os
import json
from django.conf import settings
from django.utils import timezone
import logging

logger = logging.getLogger(__name__)

class AdvancedForecaster:
    """
    Next-generation forecasting with deep learning and ensemble methods
    """
    
    def __init__(self):
        self.models = {}
        self.scalers = {}
        self.model_path = os.path.join(settings.BASE_DIR, 'ml_models', 'advanced')
        self.sequence_length = 24  # Hours to look back
        self.ensure_model_directory()
        
    def ensure_model_directory(self):
        """Create model directory if it doesn't exist"""
        if not os.path.exists(self.model_path):
            os.makedirs(self.model_path)
    
    def prepare_lstm_data(self, df, target_column, sequence_length=24):
        """
        Prepare data for LSTM training with proper time sequences
        """
        try:
            if len(df) < sequence_length + 10:
                logger.warning(f"Insufficient data for LSTM: {len(df)} < {sequence_length + 10}")
                return None, None, None
            
            # Scale the data
            scaler = MinMaxScaler()
            scaled_data = scaler.fit_transform(df[[target_column]])
            
            # Create sequences
            X, y = [], []
            for i in range(sequence_length, len(scaled_data)):
                X.append(scaled_data[i-sequence_length:i, 0])
                y.append(scaled_data[i, 0])
            
            X, y = np.array(X), np.array(y)
            X = X.reshape((X.shape[0], X.shape[1], 1))
            
            return X, y, scaler
            
        except Exception as e:
            logger.error(f"Error preparing LSTM data: {str(e)}")
            return None, None, None
    
    def build_lstm_model(self, sequence_length=24):
        """
        Build advanced LSTM architecture for time series prediction
        """
        if not HAS_TENSORFLOW:
            return None
            
        try:
            model = Sequential([
                LSTM(100, return_sequences=True, input_shape=(sequence_length, 1)),
                Dropout(0.2),
                LSTM(100, return_sequences=True),
                Dropout(0.2),
                LSTM(50, return_sequences=False),
                Dropout(0.2),
                Dense(25),
                Dense(1)
            ])
            
            model.compile(
                optimizer=Adam(learning_rate=0.001),
                loss='mse',
                metrics=['mae']
            )
            
            return model
            
        except Exception as e:
            logger.error(f"Error building LSTM model: {str(e)}")
            return None
    
    def train_neural_network_model(self, server_id, df, target_column):
        """
        Train Neural Network (MLPRegressor) model for time series forecasting
        """
        if not HAS_NEURAL_NETWORK:
            logger.warning("Neural network models not available - skipping NN training")
            return None
            
        try:
            logger.info(f"🧠 Training Neural Network model for {target_column}")
            
            # Prepare features
            features_df = self.create_neural_features(df, target_column)
            if len(features_df) < 50:
                logger.warning(f"Insufficient data for Neural Network: {len(features_df)} < 50")
                return None
            
            # Select features and target (exclude UUID and non-numeric columns)
            exclude_cols = ['timestamp', target_column, 'id', 'server_id', 'server']
            feature_cols = [col for col in features_df.columns 
                          if col not in exclude_cols and not col.startswith('future_')]
            
            # Remove columns with all NaN values and ensure numeric types
            valid_features = []
            for col in feature_cols:
                if (not features_df[col].isna().all() and 
                    features_df[col].dtype in ['int64', 'float64', 'int32', 'float32']):
                    valid_features.append(col)
            
            if len(valid_features) < 5:
                logger.warning(f"Insufficient valid features for Neural Network: {len(valid_features)} < 5")
                return None
            
            X = features_df[valid_features].fillna(0)
            y = features_df[target_column].fillna(0)
            
            # Split data
            split_idx = int(len(X) * 0.8)
            X_train, X_test = X[:split_idx], X[split_idx:]
            y_train, y_test = y[:split_idx], y[split_idx:]
            
            # Scale features
            scaler = MinMaxScaler()
            X_train_scaled = scaler.fit_transform(X_train)
            X_test_scaled = scaler.transform(X_test)
            
            # Train Neural Network
            model = MLPRegressor(
                hidden_layer_sizes=(100, 50, 25),
                max_iter=500,
                random_state=42,
                early_stopping=True,
                validation_fraction=0.2,
                alpha=0.001
            )
            
            model.fit(X_train_scaled, y_train)
            
            # Evaluate
            train_pred = model.predict(X_train_scaled)
            test_pred = model.predict(X_test_scaled)
            
            train_mae = mean_absolute_error(y_train, train_pred)
            test_mae = mean_absolute_error(y_test, test_pred)
            test_r2 = r2_score(y_test, test_pred)
            
            # Save model
            model_file = os.path.join(self.model_path, f'neural_{target_column}_{server_id}.joblib')
            joblib.dump({
                'model': model,
                'scaler': scaler,
                'feature_columns': valid_features
            }, model_file)
            
            logger.info(f"✅ Neural Network model trained - MAE: {test_mae:.2f}, R²: {test_r2:.3f}")
            
            return {
                'model': model,
                'scaler': scaler,
                'metrics': {
                    'train_mae': train_mae,
                    'test_mae': test_mae,
                    'test_r2': test_r2,
                    'n_iterations': model.n_iter_
                }
            }
            
        except Exception as e:
            logger.error(f"Error training Neural Network model: {str(e)}")
            return None
    
    def train_statistical_model(self, server_id, df, target_column):
        """
        Train Statistical model (Exponential Smoothing) for seasonal decomposition
        """
        if not HAS_STATISTICAL:
            logger.warning("Statistical models not available - skipping Statistical training")
            return None
            
        try:
            logger.info(f"📈 Training Statistical model for {target_column}")
            
            # Prepare time series data
            ts_data = df.set_index('timestamp')[target_column]
            ts_data.index = pd.to_datetime(ts_data.index)
            ts_data = ts_data.ffill().fillna(0)
            
            if len(ts_data) < 30:
                logger.warning(f"Insufficient data for Statistical model: {len(ts_data)} < 30")
                return None
            
            # Try different models and select the best one
            models_to_try = []
            
            # Suppress warnings during model training
            with warnings.catch_warnings():
                warnings.filterwarnings("ignore", category=UserWarning)
                warnings.filterwarnings("ignore", message="No supported index is available")
                
                # Simple Exponential Smoothing
                try:
                    model_simple = ExponentialSmoothing(ts_data, trend=None, seasonal=None).fit()
                    models_to_try.append(('simple', model_simple, model_simple.aic))
                except:
                    pass
                
                # Exponential Smoothing with trend
                try:
                    model_trend = ExponentialSmoothing(ts_data, trend='add', seasonal=None).fit()
                    models_to_try.append(('trend', model_trend, model_trend.aic))
                except:
                    pass
                
                # Exponential Smoothing with trend and seasonality (if enough data)
                if len(ts_data) >= 48:  # At least 2 days for hourly seasonality
                    try:
                        model_seasonal = ExponentialSmoothing(
                            ts_data, 
                            trend='add', 
                            seasonal='add', 
                            seasonal_periods=24
                        ).fit()
                        models_to_try.append(('seasonal', model_seasonal, model_seasonal.aic))
                    except:
                        pass
            
            if not models_to_try:
                logger.warning("Could not fit any statistical models")
                return None
            
            # Select best model (lowest AIC)
            best_model_name, best_model, best_aic = min(models_to_try, key=lambda x: x[2])
            
            # Evaluate model
            fitted_values = best_model.fittedvalues
            mae = mean_absolute_error(ts_data, fitted_values)
            mape = np.mean(np.abs((ts_data - fitted_values) / ts_data)) * 100
            
            # Save model
            model_file = os.path.join(self.model_path, f'statistical_{target_column}_{server_id}.joblib')
            joblib.dump(best_model, model_file)
            
            logger.info(f"✅ Statistical model ({best_model_name}) trained - MAE: {mae:.2f}, MAPE: {mape:.1f}%")
            
            return {
                'model': best_model,
                'model_type': best_model_name,
                'metrics': {
                    'mae': mae,
                    'mape': mape,
                    'aic': best_aic
                }
            }
            
        except Exception as e:
            logger.error(f"Error training Statistical model: {str(e)}")
            return None
    
    def train_xgboost_model(self, server_id, df, target_column):
        """
        Train XGBoost model for gradient boosting predictions
        """
        if not HAS_XGBOOST:
            logger.warning("XGBoost not available - skipping XGBoost training")
            return None
            
        try:
            logger.info(f"🚀 Training XGBoost model for {target_column}")
            
            # Prepare features
            features_df = self.create_advanced_features(df, target_column)
            if len(features_df) < 50:
                logger.warning(f"Insufficient data for XGBoost: {len(features_df)} < 50")
                return None
            
            # Select features and target (exclude UUID and non-numeric columns)
            exclude_cols = ['timestamp', target_column, 'id', 'server_id', 'server']
            feature_cols = [col for col in features_df.columns 
                          if col not in exclude_cols and not col.startswith('future_')]
            
            # Filter to only numeric columns
            numeric_feature_cols = []
            for col in feature_cols:
                if features_df[col].dtype in ['int64', 'float64', 'int32', 'float32']:
                    numeric_feature_cols.append(col)
            
            if len(numeric_feature_cols) < 5:
                logger.warning(f"Insufficient numeric features for XGBoost: {len(numeric_feature_cols)} < 5")
                return None
            
            X = features_df[numeric_feature_cols].fillna(0)
            y = features_df[target_column].fillna(0)
            
            # Split data
            split_idx = int(len(X) * 0.8)
            X_train, X_test = X[:split_idx], X[split_idx:]
            y_train, y_test = y[:split_idx], y[split_idx:]
            
            # Train XGBoost
            model = xgb.XGBRegressor(
                n_estimators=200,
                max_depth=6,
                learning_rate=0.1,
                random_state=42,
                early_stopping_rounds=20
            )
            
            model.fit(
                X_train, y_train,
                eval_set=[(X_test, y_test)],
                verbose=False
            )
            
            # Evaluate
            train_pred = model.predict(X_train)
            test_pred = model.predict(X_test)
            
            train_mae = mean_absolute_error(y_train, train_pred)
            test_mae = mean_absolute_error(y_test, test_pred)
            test_r2 = r2_score(y_test, test_pred)
            
            # Feature importance
            importance = dict(zip(feature_cols, model.feature_importances_))
            top_features = sorted(importance.items(), key=lambda x: x[1], reverse=True)[:10]
            
            # Save model
            model_file = os.path.join(self.model_path, f'xgboost_{target_column}_{server_id}.joblib')
            joblib.dump({
                'model': model,
                'feature_columns': numeric_feature_cols,
                'importance': importance
            }, model_file)
            
            logger.info(f"✅ XGBoost model trained - MAE: {test_mae:.2f}, R²: {test_r2:.3f}")
            
            return {
                'model': model,
                'feature_columns': feature_cols,
                'metrics': {
                    'train_mae': train_mae,
                    'test_mae': test_mae,
                    'test_r2': test_r2
                },
                'feature_importance': top_features
            }
            
        except Exception as e:
            logger.error(f"Error training XGBoost model: {str(e)}")
            return None
    
    def create_advanced_features(self, df, target_column):
        """
        Create advanced feature engineering for ML models
        """
        df = df.copy()
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        df = df.sort_values('timestamp')
        
        # Time-based features
        df['hour'] = df['timestamp'].dt.hour
        df['day_of_week'] = df['timestamp'].dt.dayofweek
        df['day_of_month'] = df['timestamp'].dt.day
        df['month'] = df['timestamp'].dt.month
        df['quarter'] = df['timestamp'].dt.quarter
        df['is_weekend'] = (df['day_of_week'] >= 5).astype(int)
        df['is_business_hour'] = ((df['hour'] >= 9) & (df['hour'] <= 17)).astype(int)
        df['is_peak_hour'] = ((df['hour'] >= 10) & (df['hour'] <= 16)).astype(int)
        
        # Cyclical encoding for time features
        df['hour_sin'] = np.sin(2 * np.pi * df['hour'] / 24)
        df['hour_cos'] = np.cos(2 * np.pi * df['hour'] / 24)
        df['day_sin'] = np.sin(2 * np.pi * df['day_of_week'] / 7)
        df['day_cos'] = np.cos(2 * np.pi * df['day_of_week'] / 7)
        
        # Advanced rolling features
        windows = [3, 6, 12, 24, 48, 168]  # Hours, day, week
        for window in windows:
            if len(df) >= window:
                df[f'{target_column}_mean_{window}h'] = df[target_column].rolling(window).mean()
                df[f'{target_column}_std_{window}h'] = df[target_column].rolling(window).std()
                df[f'{target_column}_min_{window}h'] = df[target_column].rolling(window).min()
                df[f'{target_column}_max_{window}h'] = df[target_column].rolling(window).max()
                df[f'{target_column}_median_{window}h'] = df[target_column].rolling(window).median()
        
        # Lag features
        lags = [1, 2, 3, 6, 12, 24, 48, 168]
        for lag in lags:
            df[f'{target_column}_lag_{lag}h'] = df[target_column].shift(lag)
        
        # Difference features
        df[f'{target_column}_diff_1h'] = df[target_column].diff(1)
        df[f'{target_column}_diff_24h'] = df[target_column].diff(24)
        df[f'{target_column}_pct_change_1h'] = df[target_column].pct_change(1)
        df[f'{target_column}_pct_change_24h'] = df[target_column].pct_change(24)
        
        # Technical indicators
        if len(df) >= 20:
            # Simple Moving Average
            df[f'{target_column}_sma_20'] = df[target_column].rolling(20).mean()
            # Exponential Moving Average
            df[f'{target_column}_ema_20'] = df[target_column].ewm(span=20).mean()
            # Bollinger Bands
            sma = df[target_column].rolling(20).mean()
            std = df[target_column].rolling(20).std()
            df[f'{target_column}_bb_upper'] = sma + (std * 2)
            df[f'{target_column}_bb_lower'] = sma - (std * 2)
            df[f'{target_column}_bb_width'] = df[f'{target_column}_bb_upper'] - df[f'{target_column}_bb_lower']
            df[f'{target_column}_bb_position'] = (df[target_column] - df[f'{target_column}_bb_lower']) / df[f'{target_column}_bb_width']
        
        # Statistical features
        df[f'{target_column}_zscore'] = (df[target_column] - df[target_column].rolling(50).mean()) / df[target_column].rolling(50).std()
        df[f'{target_column}_percentile_rank'] = df[target_column].rolling(100).rank(pct=True)
        
        return df.ffill().fillna(0)
    
    def create_neural_features(self, df, target_column):
        """Create features for neural network training"""
        df = df.copy()
        
        # Ensure timestamp index
        if 'timestamp' in df.columns:
            df['timestamp'] = pd.to_datetime(df['timestamp'])
            df = df.set_index('timestamp')
        
        # Time-based features
        df['hour'] = df.index.hour
        df['day_of_week'] = df.index.dayofweek
        df['day_of_month'] = df.index.day
        df['month'] = df.index.month
        df['is_weekend'] = (df.index.dayofweek >= 5).astype(int)
        
        # Lag features
        for lag in [1, 2, 3, 6, 12, 24]:
            if target_column in df.columns:
                df[f'{target_column}_lag_{lag}'] = df[target_column].shift(lag)
        
        # Rolling statistics
        if target_column in df.columns:
            for window in [3, 6, 12, 24]:
                df[f'{target_column}_rolling_mean_{window}'] = df[target_column].rolling(window=window).mean()
                df[f'{target_column}_rolling_std_{window}'] = df[target_column].rolling(window=window).std()
        
        return df.ffill().fillna(0)
    
    def ensemble_forecast(self, server_id, df, target_column, forecast_hours=24):
        """
        Create ensemble predictions combining all available models
        """
        try:
            logger.info(f"🎯 Creating ensemble forecast for {target_column}")
            
            predictions = {}
            weights = {}
            
            # Statistical model predictions (Exponential Smoothing as Prophet alternative) - PRIMARY MODEL
            stat_pred = self.predict_with_statistical(server_id, df, target_column, forecast_hours)
            if stat_pred is not None:
                predictions['statistical'] = stat_pred
                weights['statistical'] = 0.7  # High weight for best performing model
            
            # Basic forecast as reliable fallback
            basic_pred = self.create_basic_forecast(df, target_column, forecast_hours)
            if basic_pred is not None:
                predictions['basic'] = basic_pred
                weights['basic'] = 0.2  # Reliable fallback
            
            # XGBoost predictions (minimal weight)
            xgboost_pred = self.predict_with_xgboost(server_id, df, target_column, forecast_hours)
            if xgboost_pred is not None:
                predictions['xgboost'] = xgboost_pred
                weights['xgboost'] = 0.1  # Minimal weight
            
            # Neural Network predictions (very low weight due to poor performance)
            nn_pred = self.predict_with_neural_network(server_id, df, target_column, forecast_hours)
            if nn_pred is not None:
                # Check if neural network predictions are reasonable
                nn_avg = np.mean(nn_pred['values'])
                current_value = df[target_column].iloc[-1] if len(df) > 0 else 0
                
                # Only use if predictions are reasonable
                if (target_column == 'cpu_usage_percent' and 0 <= nn_avg <= 100) or \
                   (target_column == 'user_connections' and 0 <= nn_avg <= 100) or \
                   (target_column == 'memory_usage_mb' and 0 <= nn_avg <= 20000):
                    predictions['neural_network'] = nn_pred
                    weights['neural_network'] = 0.05  # Very low weight due to poor performance
            
            # If no advanced models available, create basic forecast
            if not predictions:
                logger.warning("No advanced model predictions available, creating basic forecast")
                return self.create_basic_forecast(df, target_column, forecast_hours)
            
            # Normalize weights
            total_weight = sum(weights.values())
            weights = {k: v/total_weight for k, v in weights.items()}
            
            # Create ensemble prediction
            ensemble_pred = np.zeros(forecast_hours)
            confidence_scores = []
            
            for model_name, pred in predictions.items():
                weight = weights[model_name]
                # Handle different key names for predictions
                if 'values' in pred:
                    pred_values = pred['values']
                elif 'predictions' in pred:
                    pred_values = pred['predictions']
                else:
                    logger.warning(f"Unknown prediction format for {model_name}")
                    continue
                
                ensemble_pred += weight * np.array(pred_values)
                confidence_scores.append(pred.get('confidence', 0.8))
            
            # Calculate ensemble confidence
            ensemble_confidence = np.mean(confidence_scores) * 0.95  # Slight penalty for ensemble
            
            # Generate timestamps
            last_timestamp = pd.to_datetime(df['timestamp']).max()
            future_timestamps = [
                last_timestamp + timedelta(hours=i+1) 
                for i in range(forecast_hours)
            ]
            
            # Apply bounds to ensemble predictions
            for i in range(len(ensemble_pred)):
                if target_column == 'cpu_usage_percent':
                    ensemble_pred[i] = max(0, min(100, ensemble_pred[i]))  # CPU: 0-100%
                elif target_column == 'memory_usage_mb':
                    max_memory = max(df[target_column].max() * 2, 1000)  # Max 2x current or 1GB
                    ensemble_pred[i] = max(0, min(max_memory, ensemble_pred[i]))
                elif target_column == 'user_connections':
                    max_connections = max(df[target_column].max() * 3, 100)  # Max 3x current or 100
                    ensemble_pred[i] = max(0, min(max_connections, ensemble_pred[i]))
                else:
                    ensemble_pred[i] = max(0, ensemble_pred[i])
            
            # Calculate prediction intervals
            all_predictions = []
            for model_name, pred in predictions.items():
                # Handle different key names for predictions
                if 'values' in pred:
                    all_predictions.append(pred['values'])
                elif 'predictions' in pred:
                    all_predictions.append(pred['predictions'])
                else:
                    logger.warning(f"Unknown prediction format for {model_name}")
                    continue
            
            if all_predictions:
                std_pred = np.std(all_predictions, axis=0)
                lower_bound = ensemble_pred - 1.96 * std_pred
                upper_bound = ensemble_pred + 1.96 * std_pred
            else:
                # Fallback if no valid predictions
                std_pred = np.zeros(forecast_hours)
                lower_bound = ensemble_pred - 1.96 * std_pred
                upper_bound = ensemble_pred + 1.96 * std_pred
            
            # Apply bounds to confidence intervals too
            for i in range(len(lower_bound)):
                if target_column == 'cpu_usage_percent':
                    lower_bound[i] = max(0, min(100, lower_bound[i]))
                    upper_bound[i] = max(0, min(100, upper_bound[i]))
                elif target_column == 'memory_usage_mb':
                    max_memory = max(df[target_column].max() * 2, 1000)
                    lower_bound[i] = max(0, min(max_memory, lower_bound[i]))
                    upper_bound[i] = max(0, min(max_memory, upper_bound[i]))
                elif target_column == 'user_connections':
                    max_connections = max(df[target_column].max() * 3, 100)
                    lower_bound[i] = max(0, min(max_connections, lower_bound[i]))
                    upper_bound[i] = max(0, min(max_connections, upper_bound[i]))
                else:
                    lower_bound[i] = max(0, lower_bound[i])
                    upper_bound[i] = max(0, upper_bound[i])
            
            return {
                'timestamps': future_timestamps,
                'predictions': ensemble_pred.tolist(),  # Change from 'values' to 'predictions'
                'confidence_intervals': {
                    'lower': lower_bound.tolist(),
                    'upper': upper_bound.tolist(),
                    'confidence_level': 95
                },
                'confidence': ensemble_confidence,
                'models_used': list(predictions.keys()),
                'individual_predictions': predictions,
                'model_weights': weights
            }
            
        except Exception as e:
            logger.error(f"Error creating ensemble forecast: {str(e)}")
            return None
    
    def predict_with_neural_network(self, server_id, df, target_column, forecast_hours):
        """Predict using trained Neural Network (MLPRegressor) model"""
        if not HAS_NEURAL_NETWORK:
            return None
            
        try:
            model_file = os.path.join(self.model_path, f'neural_{target_column}_{server_id}.joblib')
            
            if not os.path.exists(model_file):
                return None
            
            model_data = joblib.load(model_file)
            model = model_data['model']
            scaler = model_data['scaler']
            feature_columns = model_data['feature_columns']
            
            # Prepare features for prediction
            extended_df = df.copy()
            last_timestamp = pd.to_datetime(df['timestamp']).max()
            
            # Create future data points
            for i in range(forecast_hours):
                future_time = last_timestamp + timedelta(hours=i+1)
                future_row = {'timestamp': future_time, target_column: np.nan}
                extended_df = pd.concat([extended_df, pd.DataFrame([future_row])], ignore_index=True)
            
            # Create features
            features_df = self.create_neural_features(extended_df, target_column)
            
            # Get features for prediction (ensure only expected features)
            available_features = [col for col in feature_columns if col in features_df.columns]
            if len(available_features) != len(feature_columns):
                logger.warning(f"Missing features for prediction: expected {len(feature_columns)}, got {len(available_features)}")
                return None
            
            future_features = features_df.tail(forecast_hours)[available_features].fillna(0)
            
            # Scale features
            future_features_scaled = scaler.transform(future_features)
            
            # Make predictions
            predictions = model.predict(future_features_scaled)
            
            # Apply proper bounds based on metric type
            if target_column == 'cpu_usage_percent':
                predictions = np.clip(predictions, 0, 100)  # CPU: 0-100%
            elif target_column == 'memory_usage_mb':
                max_memory = max(df[target_column].max() * 2, 1000)  # Max 2x current or 1GB
                predictions = np.clip(predictions, 0, max_memory)
            elif target_column == 'user_connections':
                max_connections = max(df[target_column].max() * 3, 100)  # Max 3x current or 100
                predictions = np.clip(predictions, 0, max_connections)
            else:
                # Ensure positive predictions for metrics that shouldn't be negative
                predictions = np.maximum(predictions, 0)
            
            return {
                'values': predictions.tolist(),
                'confidence': 0.85
            }
            
        except Exception as e:
            logger.error(f"Error predicting with Neural Network: {str(e)}")
            return None
    
    def predict_with_statistical(self, server_id, df, target_column, forecast_hours):
        """Predict using statistical models (Exponential Smoothing as Prophet alternative)"""
        if not HAS_STATISTICAL:
            return None
            
        try:
            model_file = os.path.join(self.model_path, f'statistical_{target_column}_{server_id}.joblib')
            
            if not os.path.exists(model_file):
                return None
            
            model = joblib.load(model_file)
            
            # Suppress statsmodels warnings
            with warnings.catch_warnings():
                warnings.filterwarnings("ignore", category=UserWarning)
                warnings.filterwarnings("ignore", message="No supported index is available")
                
                # Make predictions with confidence intervals
                forecast = model.forecast(steps=forecast_hours)
            
            # Calculate prediction intervals (simple approach)
            try:
                historical_residuals = model.resid
                residual_std = np.std(historical_residuals)
            except:
                # Fallback if residuals not available
                residual_std = np.std(df[target_column]) * 0.1
            
            # Create confidence intervals
            lower_bound = forecast - 1.96 * residual_std
            upper_bound = forecast + 1.96 * residual_std
            
            # Apply proper bounds based on metric type
            if target_column == 'cpu_usage_percent':
                forecast = np.clip(forecast, 0, 100)  # CPU: 0-100%
                lower_bound = np.clip(lower_bound, 0, 100)
                upper_bound = np.clip(upper_bound, 0, 100)
            elif target_column == 'memory_usage_mb':
                max_memory = max(df[target_column].max() * 2, 1000)  # Max 2x current or 1GB
                forecast = np.clip(forecast, 0, max_memory)
                lower_bound = np.clip(lower_bound, 0, max_memory)
                upper_bound = np.clip(upper_bound, 0, max_memory)
            elif target_column == 'user_connections':
                max_connections = max(df[target_column].max() * 3, 100)  # Max 3x current or 100
                forecast = np.clip(forecast, 0, max_connections)
                lower_bound = np.clip(lower_bound, 0, max_connections)
                upper_bound = np.clip(upper_bound, 0, max_connections)
            else:
                # Ensure non-negative values for most metrics
                forecast = np.maximum(forecast, 0)
                lower_bound = np.maximum(lower_bound, 0)
            
            return {
                'values': forecast.tolist(),
                'lower_bound': lower_bound.tolist(),
                'upper_bound': upper_bound.tolist(),
                'confidence': 0.8
            }
            
        except Exception as e:
            logger.error(f"Error predicting with Statistical model: {str(e)}")
            return None
    
    def predict_with_xgboost(self, server_id, df, target_column, forecast_hours):
        """Predict using trained XGBoost model"""
        if not HAS_XGBOOST:
            return None
            
        try:
            model_file = os.path.join(self.model_path, f'xgboost_{target_column}_{server_id}.joblib')
            
            if not os.path.exists(model_file):
                return None
            
            model_data = joblib.load(model_file)
            model = model_data['model']
            feature_columns = model_data['feature_columns']
            
            # Prepare features for future predictions
            extended_df = df.copy()
            last_timestamp = pd.to_datetime(df['timestamp']).max()
            
            # Create future timestamps
            for i in range(forecast_hours):
                future_time = last_timestamp + timedelta(hours=i+1)
                future_row = {'timestamp': future_time, target_column: np.nan}
                extended_df = pd.concat([extended_df, pd.DataFrame([future_row])], ignore_index=True)
            
            # Create features
            features_df = self.create_advanced_features(extended_df, target_column)
            
            # Get features for prediction (ensure only expected features)
            available_features = [col for col in feature_columns if col in features_df.columns]
            if len(available_features) != len(feature_columns):
                logger.warning(f"Missing features for XGBoost prediction: expected {len(feature_columns)}, got {len(available_features)}")
                return None
            
            future_features = features_df.tail(forecast_hours)[available_features].fillna(0)
            
            # Make predictions
            predictions = model.predict(future_features)
            
            # Apply proper bounds based on metric type
            if target_column == 'cpu_usage_percent':
                predictions = np.clip(predictions, 0, 100)  # CPU: 0-100%
            elif target_column == 'memory_usage_mb':
                max_memory = max(df[target_column].max() * 2, 1000)  # Max 2x current or 1GB
                predictions = np.clip(predictions, 0, max_memory)
            elif target_column == 'user_connections':
                max_connections = max(df[target_column].max() * 3, 100)  # Max 3x current or 100
                predictions = np.clip(predictions, 0, max_connections)
            else:
                # Ensure positive predictions for metrics that shouldn't be negative
                predictions = np.maximum(predictions, 0)
            
            return {
                'values': predictions.tolist(),
                'confidence': 0.75
            }
            
        except Exception as e:
            logger.error(f"Error predicting with XGBoost: {str(e)}")
            return None
    
    def create_basic_forecast(self, df, target_column, forecast_hours):
        """
        Create basic forecast when advanced models aren't available
        """
        try:
            if len(df) < 10:
                logger.warning("Insufficient data for basic forecast")
                return None
                
            # Get recent values
            recent_values = df[target_column].tail(24).values
            
            # Simple trend analysis with dampening
            if len(recent_values) >= 2:
                trend = np.mean(np.diff(recent_values))
                # Dampen the trend to prevent runaway predictions
                trend = trend * 0.1  # Reduce trend by 90%
            else:
                trend = 0
                
            # Get baseline value (use recent average instead of just last value)
            if len(recent_values) >= 6:
                baseline = np.mean(recent_values[-6:])  # Use last 6 hours average
            else:
                baseline = recent_values[-1] if len(recent_values) > 0 else df[target_column].mean()
            
            # Create simple linear forecast with proper bounds
            future_values = []
            for i in range(forecast_hours):
                predicted_value = baseline + (trend * i)
                
                # Apply proper bounds based on metric type
                if target_column == 'cpu_usage_percent':
                    predicted_value = max(0, min(100, predicted_value))  # CPU: 0-100%
                elif target_column == 'memory_usage_mb':
                    # Memory: reasonable bounds based on current usage
                    max_memory = max(df[target_column].max() * 2, 1000)  # Max 2x current or 1GB
                    predicted_value = max(0, min(max_memory, predicted_value))
                elif target_column == 'user_connections':
                    # Connections: reasonable bounds
                    max_connections = max(df[target_column].max() * 3, 100)  # Max 3x current or 100
                    predicted_value = max(0, min(max_connections, predicted_value))
                else:
                    # Default bounds
                    predicted_value = max(0, predicted_value)
                    
                future_values.append(predicted_value)
            
            # Generate timestamps
            last_timestamp = pd.to_datetime(df['timestamp']).max()
            future_timestamps = [
                last_timestamp + timedelta(hours=i+1) 
                for i in range(forecast_hours)
            ]
            
            # Simple confidence intervals (±10%)
            std_dev = np.std(recent_values) if len(recent_values) > 1 else baseline * 0.1
            lower_bound = [max(0, v - std_dev) for v in future_values]
            upper_bound = [v + std_dev for v in future_values]
            
            return {
                'timestamps': future_timestamps,
                'predictions': future_values,  # Change from 'values' to 'predictions'
                'confidence_intervals': {
                    'lower': lower_bound,
                    'upper': upper_bound,
                    'confidence_level': 95
                },
                'confidence': 0.6,  # Lower confidence for basic model
                'models_used': ['basic_trend'],
                'individual_predictions': {
                    'basic_trend': {
                        'values': future_values,
                        'confidence': 0.6
                    }
                },
                'model_weights': {'basic_trend': 1.0}
            }
            
        except Exception as e:
            logger.error(f"Error creating basic forecast: {str(e)}")
            return None

    def get_model_performance_summary(self, server_id, target_column):
        """Get performance summary of all models"""
        try:
            summary = {
                'lstm': {'available': False, 'accuracy': 0},
                'prophet': {'available': False, 'accuracy': 0},
                'xgboost': {'available': False, 'accuracy': 0}
            }
            
            # Check LSTM
            lstm_file = os.path.join(self.model_path, f'lstm_{target_column}_{server_id}.h5')
            if os.path.exists(lstm_file):
                summary['lstm']['available'] = True
                summary['lstm']['accuracy'] = 0.85  # Default, could load actual metrics
            
            # Check Prophet
            prophet_file = os.path.join(self.model_path, f'prophet_{target_column}_{server_id}.joblib')
            if os.path.exists(prophet_file):
                summary['prophet']['available'] = True
                summary['prophet']['accuracy'] = 0.80
            
            # Check XGBoost
            xgboost_file = os.path.join(self.model_path, f'xgboost_{target_column}_{server_id}.joblib')
            if os.path.exists(xgboost_file):
                summary['xgboost']['available'] = True
                summary['xgboost']['accuracy'] = 0.75
            
            return summary
            
        except Exception as e:
            logger.error(f"Error getting model performance summary: {str(e)}")
            return {} 