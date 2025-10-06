"""
Enhanced Performance Forecasting Module

Advanced ML algorithms for database performance prediction:
- Deep Learning (LSTM/GRU) for time series
- ARIMA/SARIMAX for seasonal patterns  
- Prophet for trend decomposition
- XGBoost for non-linear relationships
- Ensemble methods with dynamic weighting
- Advanced feature engineering
- Real-time model adaptation
"""

import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.linear_model import LinearRegression
from sklearn.preprocessing import StandardScaler, MinMaxScaler
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import TimeSeriesSplit
import xgboost as xgb
import joblib
import os
import json
import hashlib
from django.conf import settings
from django.utils import timezone
import logging
import warnings
warnings.filterwarnings('ignore')

logger = logging.getLogger(__name__)

# Try importing advanced libraries (graceful fallback if not available)
try:
    import tensorflow as tf
    from tensorflow.keras.models import Sequential, load_model
    from tensorflow.keras.layers import LSTM, GRU, Dense, Dropout, BatchNormalization
    from tensorflow.keras.optimizers import Adam
    from tensorflow.keras.callbacks import EarlyStopping, ReduceLROnPlateau
    HAS_TENSORFLOW = True
except ImportError:
    HAS_TENSORFLOW = False
    logger.warning("⚠️ TensorFlow not available. Deep learning models disabled.")

try:
    from prophet import Prophet
    HAS_PROPHET = True
except ImportError:
    try:
        from fbprophet import Prophet
        HAS_PROPHET = True
    except ImportError:
        HAS_PROPHET = False
        logger.warning("⚠️ Prophet not available. Seasonal decomposition disabled.")

try:
    from statsmodels.tsa.arima.model import ARIMA
    from statsmodels.tsa.seasonal import seasonal_decompose
    from statsmodels.tsa.stattools import adfuller
    HAS_STATSMODELS = True
except ImportError:
    HAS_STATSMODELS = False
    logger.warning("⚠️ Statsmodels not available. ARIMA models disabled.")


class EnhancedPerformanceForecaster:
    """
    Enhanced forecasting with multiple advanced ML algorithms
    """
    
    def __init__(self):
        self.models = {}
        self.model_weights = {}
        self.feature_importance = {}
        self.model_performance = {}
        self.scalers = {}
        self.feature_schemas = {}
        self.model_path = os.path.join(settings.BASE_DIR, 'ml_models', 'enhanced')
        self.ensure_model_directory()
        
        # Model configuration
        self.algorithms = {
            'xgboost': {'enabled': True, 'weight': 0.3},
            'lstm': {'enabled': HAS_TENSORFLOW, 'weight': 0.25},
            'prophet': {'enabled': HAS_PROPHET, 'weight': 0.2},
            'arima': {'enabled': HAS_STATSMODELS, 'weight': 0.15},
            'gradient_boost': {'enabled': True, 'weight': 0.1}
        }
        
        # Performance thresholds for model selection
        self.performance_thresholds = {
            'excellent': 0.9,
            'good': 0.8,
            'acceptable': 0.6,
            'poor': 0.4
        }
        
    def ensure_model_directory(self):
        """Create enhanced model directory if it doesn't exist"""
        if not os.path.exists(self.model_path):
            os.makedirs(self.model_path)
    
    def advanced_feature_engineering(self, df, target_column):
        """
        Advanced feature engineering with domain-specific knowledge
        """
        try:
            logger.info(f"🔧 Advanced feature engineering for {target_column}")
            
            df = df.copy()
            df['timestamp'] = pd.to_datetime(df['timestamp'])
            df = df.sort_values('timestamp').reset_index(drop=True)
            
            # =============================================================================
            # TIME-BASED FEATURES (Enhanced)
            # =============================================================================
            df['hour'] = df['timestamp'].dt.hour
            df['day_of_week'] = df['timestamp'].dt.dayofweek
            df['day_of_month'] = df['timestamp'].dt.day
            df['week_of_year'] = df['timestamp'].dt.isocalendar().week
            df['month'] = df['timestamp'].dt.month
            df['quarter'] = df['timestamp'].dt.quarter
            df['is_weekend'] = (df['day_of_week'] >= 5).astype(int)
            df['is_month_end'] = df['timestamp'].dt.is_month_end.astype(int)
            df['is_month_start'] = df['timestamp'].dt.is_month_start.astype(int)
            
            # Business time features
            df['is_business_hour'] = ((df['hour'] >= 9) & (df['hour'] <= 17)).astype(int)
            df['is_peak_hour'] = ((df['hour'] >= 9) & (df['hour'] <= 11) | 
                                 (df['hour'] >= 14) & (df['hour'] <= 16)).astype(int)
            df['is_lunch_hour'] = ((df['hour'] >= 12) & (df['hour'] <= 13)).astype(int)
            df['is_night_hour'] = ((df['hour'] >= 22) | (df['hour'] <= 6)).astype(int)
            
            # Cyclical encoding for better ML performance
            df['hour_sin'] = np.sin(2 * np.pi * df['hour'] / 24)
            df['hour_cos'] = np.cos(2 * np.pi * df['hour'] / 24)
            df['day_sin'] = np.sin(2 * np.pi * df['day_of_week'] / 7)
            df['day_cos'] = np.cos(2 * np.pi * df['day_of_week'] / 7)
            df['month_sin'] = np.sin(2 * np.pi * df['month'] / 12)
            df['month_cos'] = np.cos(2 * np.pi * df['month'] / 12)
            
            # =============================================================================
            # STATISTICAL FEATURES (Enhanced)
            # =============================================================================
            if target_column in df.columns:
                target_values = df[target_column].values
                
                # Multiple window sizes for different patterns
                windows = [5, 10, 20, 50]
                
                for window in windows:
                    if len(df) > window:
                        # Rolling statistics
                        df[f'{target_column}_ma_{window}'] = df[target_column].rolling(window=window, min_periods=1).mean()
                        df[f'{target_column}_std_{window}'] = df[target_column].rolling(window=window, min_periods=1).std().fillna(0)
                        df[f'{target_column}_min_{window}'] = df[target_column].rolling(window=window, min_periods=1).min()
                        df[f'{target_column}_max_{window}'] = df[target_column].rolling(window=window, min_periods=1).max()
                        df[f'{target_column}_median_{window}'] = df[target_column].rolling(window=window, min_periods=1).median()
                        
                        # Rolling quantiles
                        df[f'{target_column}_q25_{window}'] = df[target_column].rolling(window=window, min_periods=1).quantile(0.25)
                        df[f'{target_column}_q75_{window}'] = df[target_column].rolling(window=window, min_periods=1).quantile(0.75)
                        
                        # Volatility measures
                        df[f'{target_column}_volatility_{window}'] = df[target_column].rolling(window=window, min_periods=1).std() / df[target_column].rolling(window=window, min_periods=1).mean()
                
                # Lag features (important for time series)
                lags = [1, 3, 6, 12, 24]  # 1 step, 3 steps, 6 steps, 12 steps, 24 steps back
                for lag in lags:
                    if len(df) > lag:
                        df[f'{target_column}_lag_{lag}'] = df[target_column].shift(lag)
                
                # Difference features (trend detection)
                df[f'{target_column}_diff_1'] = df[target_column].diff(1).fillna(0)
                df[f'{target_column}_diff_24'] = df[target_column].diff(24).fillna(0)  # Day-over-day
                df[f'{target_column}_pct_change_1'] = df[target_column].pct_change(1).fillna(0)
                df[f'{target_column}_pct_change_24'] = df[target_column].pct_change(24).fillna(0)
                
                # Z-score (anomaly detection feature)
                rolling_mean = df[target_column].rolling(window=50, min_periods=10).mean()
                rolling_std = df[target_column].rolling(window=50, min_periods=10).std()
                df[f'{target_column}_zscore'] = ((df[target_column] - rolling_mean) / rolling_std).fillna(0)
                
                # Trend direction
                df[f'{target_column}_is_increasing'] = (df[f'{target_column}_diff_1'] > 0).astype(int)
                df[f'{target_column}_trend_strength'] = df[f'{target_column}_diff_1'].abs()
            
            # =============================================================================
            # MULTI-METRIC CORRELATIONS
            # =============================================================================
            metrics = ['cpu_usage_percent', 'memory_usage_percent', 'user_connections', 
                      'buffer_cache_hit_ratio', 'page_reads_per_sec', 'page_writes_per_sec']
            
            available_metrics = [m for m in metrics if m in df.columns and m != target_column]
            
            for metric in available_metrics:
                # Cross-correlations
                df[f'{metric}_x_{target_column}_ratio'] = df[metric] / (df[target_column] + 1e-8)
                df[f'{metric}_x_{target_column}_diff'] = df[metric] - df[target_column]
                
                # Rolling correlations
                if len(df) > 20:
                    rolling_corr = df[metric].rolling(window=20, min_periods=10).corr(df[target_column])
                    df[f'{metric}_rolling_corr'] = rolling_corr.fillna(0)
            
            # =============================================================================
            # DOMAIN-SPECIFIC FEATURES
            # =============================================================================
            
            # Database load indicators
            if 'cpu_usage_percent' in df.columns and 'memory_usage_percent' in df.columns:
                df['system_load_score'] = (df['cpu_usage_percent'] * 0.6 + df['memory_usage_percent'] * 0.4)
                df['resource_pressure'] = np.maximum(df['cpu_usage_percent'], df['memory_usage_percent'])
            
            if 'user_connections' in df.columns and 'cpu_usage_percent' in df.columns:
                df['connections_per_cpu'] = df['user_connections'] / (df['cpu_usage_percent'] + 1)
            
            if 'page_reads_per_sec' in df.columns and 'page_writes_per_sec' in df.columns:
                df['io_ratio'] = df['page_reads_per_sec'] / (df['page_writes_per_sec'] + 1)
                df['total_io'] = df['page_reads_per_sec'] + df['page_writes_per_sec']
            
            # Performance efficiency scores
            if 'buffer_cache_hit_ratio' in df.columns:
                df['cache_efficiency'] = np.where(df['buffer_cache_hit_ratio'] > 95, 1, 
                                                 np.where(df['buffer_cache_hit_ratio'] > 90, 0.8,
                                                         np.where(df['buffer_cache_hit_ratio'] > 80, 0.6, 0.3)))
            
            # =============================================================================
            # SEASONAL DECOMPOSITION FEATURES
            # =============================================================================
            if HAS_STATSMODELS and len(df) > 50 and target_column in df.columns:
                try:
                    # Perform seasonal decomposition
                    decomposition = seasonal_decompose(df[target_column].fillna(method='forward'), 
                                                     model='additive', period=24, extrapolate_trend='freq')
                    df[f'{target_column}_trend'] = decomposition.trend.fillna(method='forward').fillna(method='backward')
                    df[f'{target_column}_seasonal'] = decomposition.seasonal.fillna(0)
                    df[f'{target_column}_residual'] = decomposition.resid.fillna(0)
                except:
                    logger.warning(f"⚠️ Seasonal decomposition failed for {target_column}")
            
            # =============================================================================
            # CLEAN AND PREPARE FEATURES
            # =============================================================================
            
            # Fill NaN values
            df = df.fillna(method='forward').fillna(method='backward').fillna(0)
            
            # Remove infinite values
            df = df.replace([np.inf, -np.inf], 0)
            
            # Select feature columns (exclude timestamp and target)
            feature_cols = [col for col in df.columns if col not in ['timestamp', target_column, 'id']]
            
            # Remove features with zero variance
            zero_var_cols = []
            for col in feature_cols:
                if df[col].var() == 0:
                    zero_var_cols.append(col)
            
            feature_cols = [col for col in feature_cols if col not in zero_var_cols]
            
            logger.info(f"✅ Enhanced features created: {len(feature_cols)} features")
            logger.info(f"📊 Feature categories: time({sum('hour' in col or 'day' in col or 'month' in col for col in feature_cols)}), "
                       f"statistical({sum('ma_' in col or 'std_' in col or 'lag_' in col for col in feature_cols)}), "
                       f"domain({sum('load' in col or 'efficiency' in col or 'ratio' in col for col in feature_cols)})")
            
            return df, feature_cols
            
        except Exception as e:
            logger.error(f"❌ Error in advanced feature engineering: {str(e)}")
            import traceback
            logger.error(f"❌ Traceback: {traceback.format_exc()}")
            return None, None
    
    def create_lstm_model(self, input_shape, target_column):
        """
        Create advanced LSTM model for time series forecasting
        """
        if not HAS_TENSORFLOW:
            return None
            
        try:
            model = Sequential([
                # First LSTM layer with return sequences
                LSTM(128, return_sequences=True, input_shape=input_shape),
                Dropout(0.2),
                BatchNormalization(),
                
                # Second LSTM layer
                LSTM(64, return_sequences=True),
                Dropout(0.2),
                BatchNormalization(),
                
                # Third LSTM layer
                LSTM(32, return_sequences=False),
                Dropout(0.2),
                
                # Dense layers
                Dense(50, activation='relu'),
                Dropout(0.1),
                Dense(25, activation='relu'),
                Dense(1, activation='linear')
            ])
            
            model.compile(
                optimizer=Adam(learning_rate=0.001),
                loss='mse',
                metrics=['mae']
            )
            
            logger.info(f"🧠 LSTM model created for {target_column}: {model.count_params()} parameters")
            return model
            
        except Exception as e:
            logger.error(f"❌ Error creating LSTM model: {str(e)}")
            return None
    
    def prepare_lstm_data(self, df, target_column, lookback_window=24):
        """
        Prepare data for LSTM training with proper time series structure
        """
        try:
            # Sort by timestamp
            df = df.sort_values('timestamp').reset_index(drop=True)
            
            # Get feature columns
            feature_cols = [col for col in df.columns if col not in ['timestamp', target_column, 'id']]
            
            # Scale the data
            feature_scaler = MinMaxScaler()
            target_scaler = MinMaxScaler()
            
            X_scaled = feature_scaler.fit_transform(df[feature_cols])
            y_scaled = target_scaler.fit_transform(df[[target_column]])
            
            # Create sequences
            X_sequences = []
            y_sequences = []
            
            for i in range(lookback_window, len(X_scaled)):
                X_sequences.append(X_scaled[i-lookback_window:i])
                y_sequences.append(y_scaled[i])
            
            X_sequences = np.array(X_sequences)
            y_sequences = np.array(y_sequences)
            
            logger.info(f"📊 LSTM data prepared: {X_sequences.shape} input, {y_sequences.shape} output")
            
            return X_sequences, y_sequences, feature_scaler, target_scaler
            
        except Exception as e:
            logger.error(f"❌ Error preparing LSTM data: {str(e)}")
            return None, None, None, None
    
    def train_prophet_model(self, df, target_column):
        """
        Train Facebook Prophet model for trend and seasonality
        """
        if not HAS_PROPHET:
            return None
            
        try:
            # Prepare data for Prophet
            prophet_df = pd.DataFrame({
                'ds': df['timestamp'],
                'y': df[target_column]
            })
            
            # Configure Prophet with database-specific parameters
            model = Prophet(
                daily_seasonality=True,
                weekly_seasonality=True,
                yearly_seasonality=False,  # Usually not relevant for short-term DB monitoring
                seasonality_mode='multiplicative',
                changepoint_prior_scale=0.1,  # Reduce sensitivity to changepoints
                seasonality_prior_scale=10,   # Allow for strong seasonality
                holidays_prior_scale=10,
                interval_width=0.95
            )
            
            # Add custom seasonalities for database workloads
            model.add_seasonality(name='hourly', period=1, fourier_order=8)  # Hour-of-day patterns
            model.add_seasonality(name='business_week', period=7, fourier_order=5, 
                                condition_name='is_business_day')
            
            # Add business day indicator
            prophet_df['is_business_day'] = (prophet_df['ds'].dt.dayofweek < 5).astype(int)
            
            model.fit(prophet_df)
            
            logger.info(f"🔮 Prophet model trained for {target_column}")
            return model
            
        except Exception as e:
            logger.error(f"❌ Error training Prophet model: {str(e)}")
            return None
    
    def train_xgboost_model(self, X, y, target_column):
        """
        Train XGBoost model with optimized parameters for time series
        """
        try:
            model = xgb.XGBRegressor(
                n_estimators=200,
                max_depth=6,
                learning_rate=0.1,
                subsample=0.8,
                colsample_bytree=0.8,
                random_state=42,
                objective='reg:squarederror',
                eval_metric='rmse',
                tree_method='hist',
                verbosity=0
            )
            
            model.fit(X, y)
            
            # Get feature importance
            importance = model.feature_importances_
            
            logger.info(f"🚀 XGBoost model trained for {target_column}")
            return model, importance
            
        except Exception as e:
            logger.error(f"❌ Error training XGBoost model: {str(e)}")
            return None, None
    
    def train_ensemble_model(self, server_id, metric_data, target_column, forecast_hours=24):
        """
        Train ensemble of multiple advanced models
        """
        try:
            logger.info(f"🤖 Training enhanced ensemble model for {target_column} on server {server_id}")
            
            if len(metric_data) < 50:
                logger.warning(f"⚠️ Insufficient data for enhanced training: {len(metric_data)} points")
                return False
            
            # Advanced feature engineering
            df, feature_cols = self.advanced_feature_engineering(metric_data, target_column)
            if df is None or not feature_cols:
                logger.error(f"❌ Feature engineering failed for {target_column}")
                return False
            
            logger.info(f"📊 Enhanced dataset: {df.shape}, Features: {len(feature_cols)}")
            
            X = df[feature_cols].values
            y = df[target_column].values
            
            # Validate data
            if np.any(np.isnan(X)) or np.any(np.isnan(y)):
                logger.error(f"❌ NaN values in training data for {target_column}")
                return False
            
            # Initialize model storage
            models = {}
            performance_scores = {}
            
            # =============================================================================
            # TRAIN INDIVIDUAL MODELS
            # =============================================================================
            
            # 1. XGBoost Model
            if self.algorithms['xgboost']['enabled']:
                try:
                    scaler = StandardScaler()
                    X_scaled = scaler.fit_transform(X)
                    
                    xgb_model, feature_importance = self.train_xgboost_model(X_scaled, y, target_column)
                    if xgb_model:
                        models['xgboost'] = {'model': xgb_model, 'scaler': scaler}
                        performance_scores['xgboost'] = self.evaluate_model(xgb_model, X_scaled, y)
                        self.feature_importance[f'{target_column}_xgboost'] = feature_importance
                        logger.info(f"✅ XGBoost R²: {performance_scores['xgboost']:.3f}")
                except Exception as e:
                    logger.warning(f"⚠️ XGBoost training failed: {str(e)}")
            
            # 2. LSTM Deep Learning Model
            if self.algorithms['lstm']['enabled'] and len(df) > 100:
                try:
                    X_lstm, y_lstm, feature_scaler, target_scaler = self.prepare_lstm_data(df, target_column)
                    if X_lstm is not None:
                        lstm_model = self.create_lstm_model(
                            input_shape=(X_lstm.shape[1], X_lstm.shape[2]), 
                            target_column=target_column
                        )
                        
                        if lstm_model:
                            # Train with early stopping
                            early_stopping = EarlyStopping(patience=10, restore_best_weights=True)
                            reduce_lr = ReduceLROnPlateau(patience=5, factor=0.5, min_lr=1e-6)
                            
                            history = lstm_model.fit(
                                X_lstm, y_lstm,
                                epochs=100,
                                batch_size=32,
                                validation_split=0.2,
                                callbacks=[early_stopping, reduce_lr],
                                verbose=0
                            )
                            
                            models['lstm'] = {
                                'model': lstm_model, 
                                'feature_scaler': feature_scaler,
                                'target_scaler': target_scaler,
                                'lookback_window': 24
                            }
                            
                            # Evaluate LSTM
                            lstm_pred = lstm_model.predict(X_lstm)
                            lstm_pred_rescaled = target_scaler.inverse_transform(lstm_pred)
                            y_lstm_rescaled = target_scaler.inverse_transform(y_lstm)
                            performance_scores['lstm'] = r2_score(y_lstm_rescaled, lstm_pred_rescaled)
                            logger.info(f"✅ LSTM R²: {performance_scores['lstm']:.3f}")
                except Exception as e:
                    logger.warning(f"⚠️ LSTM training failed: {str(e)}")
            
            # 3. Prophet Model
            if self.algorithms['prophet']['enabled'] and len(df) > 100:
                try:
                    prophet_model = self.train_prophet_model(df, target_column)
                    if prophet_model:
                        models['prophet'] = {'model': prophet_model}
                        
                        # Evaluate Prophet
                        prophet_forecast = prophet_model.predict(df[['ds', 'is_business_day']].rename(columns={'timestamp': 'ds'}))
                        performance_scores['prophet'] = r2_score(y, prophet_forecast['yhat'].values)
                        logger.info(f"✅ Prophet R²: {performance_scores['prophet']:.3f}")
                except Exception as e:
                    logger.warning(f"⚠️ Prophet training failed: {str(e)}")
            
            # 4. ARIMA Model (for comparison)
            if self.algorithms['arima']['enabled'] and len(df) > 50:
                try:
                    # Test for stationarity
                    adf_test = adfuller(y)
                    if adf_test[1] <= 0.05:  # Stationary
                        arima_model = ARIMA(y, order=(1, 1, 1))  # Simple ARIMA
                        arima_fitted = arima_model.fit()
                        models['arima'] = {'model': arima_fitted}
                        performance_scores['arima'] = arima_fitted.rsquared
                        logger.info(f"✅ ARIMA R²: {performance_scores['arima']:.3f}")
                except Exception as e:
                    logger.warning(f"⚠️ ARIMA training failed: {str(e)}")
            
            # 5. Enhanced Gradient Boosting
            if self.algorithms['gradient_boost']['enabled']:
                try:
                    scaler = StandardScaler()
                    X_scaled = scaler.fit_transform(X)
                    
                    gb_model = GradientBoostingRegressor(
                        n_estimators=200,
                        learning_rate=0.1,
                        max_depth=6,
                        subsample=0.8,
                        random_state=42,
                        validation_fraction=0.1,
                        n_iter_no_change=15
                    )
                    
                    gb_model.fit(X_scaled, y)
                    models['gradient_boost'] = {'model': gb_model, 'scaler': scaler}
                    performance_scores['gradient_boost'] = self.evaluate_model(gb_model, X_scaled, y)
                    logger.info(f"✅ GradientBoosting R²: {performance_scores['gradient_boost']:.3f}")
                except Exception as e:
                    logger.warning(f"⚠️ Gradient Boosting training failed: {str(e)}")
            
            # =============================================================================
            # DYNAMIC ENSEMBLE WEIGHTING
            # =============================================================================
            
            if not models:
                logger.error(f"❌ No models successfully trained for {target_column}")
                return False
            
            # Calculate dynamic weights based on performance
            total_performance = sum(performance_scores.values())
            if total_performance > 0:
                weights = {name: score/total_performance for name, score in performance_scores.items()}
            else:
                weights = {name: 1/len(models) for name in models.keys()}
            
            # Adjust weights to favor better performing models
            for name in weights:
                if performance_scores[name] > self.performance_thresholds['excellent']:
                    weights[name] *= 1.5
                elif performance_scores[name] > self.performance_thresholds['good']:
                    weights[name] *= 1.2
                elif performance_scores[name] < self.performance_thresholds['poor']:
                    weights[name] *= 0.5
            
            # Normalize weights
            total_weight = sum(weights.values())
            weights = {name: w/total_weight for name, w in weights.items()}
            
            # =============================================================================
            # SAVE ENSEMBLE
            # =============================================================================
            
            ensemble_data = {
                'models': models,
                'weights': weights,
                'performance_scores': performance_scores,
                'feature_columns': feature_cols,
                'model_metadata': {
                    'trained_at': datetime.now(),
                    'data_points': len(df),
                    'algorithms_used': list(models.keys()),
                    'best_algorithm': max(performance_scores, key=performance_scores.get),
                    'ensemble_score': np.average(list(performance_scores.values()), weights=list(weights.values()))
                }
            }
            
            # Save ensemble
            model_file = os.path.join(self.model_path, f'enhanced_{target_column}_ensemble_{server_id}.joblib')
            joblib.dump(ensemble_data, model_file)
            
            # Store in memory
            self.models[f'{server_id}_{target_column}'] = ensemble_data
            self.model_weights[f'{server_id}_{target_column}'] = weights
            self.model_performance[f'{server_id}_{target_column}'] = performance_scores
            
            logger.info(f"✅ Enhanced ensemble trained for {target_column}")
            logger.info(f"📊 Models: {list(models.keys())}")
            logger.info(f"🎯 Weights: {weights}")
            logger.info(f"📈 Best algorithm: {ensemble_data['model_metadata']['best_algorithm']} "
                       f"(R²: {max(performance_scores.values()):.3f})")
            
            return True
            
        except Exception as e:
            logger.error(f"❌ Error training enhanced ensemble: {str(e)}")
            import traceback
            logger.error(f"❌ Full traceback: {traceback.format_exc()}")
            return False
    
    def evaluate_model(self, model, X, y):
        """Evaluate model performance using R² score"""
        try:
            predictions = model.predict(X)
            return r2_score(y, predictions)
        except:
            return 0.0
    
    def enhanced_forecast(self, server_id, recent_data, target_column, forecast_hours=24):
        """
        Generate enhanced forecast using ensemble of models
        """
        try:
            logger.info(f"🔮 Generating enhanced forecast for {target_column}")
            
            # Load ensemble if not in memory
            ensemble_key = f'{server_id}_{target_column}'
            if ensemble_key not in self.models:
                model_file = os.path.join(self.model_path, f'enhanced_{target_column}_ensemble_{server_id}.joblib')
                if os.path.exists(model_file):
                    ensemble_data = joblib.load(model_file)
                    self.models[ensemble_key] = ensemble_data
                else:
                    logger.warning(f"⚠️ No ensemble model found for {target_column}")
                    return None
            
            ensemble = self.models[ensemble_key]
            models = ensemble['models']
            weights = ensemble['weights']
            feature_cols = ensemble['feature_columns']
            
            # Prepare recent data
            df, _ = self.advanced_feature_engineering(recent_data, target_column)
            if df is None:
                return None
            
            # Generate individual model predictions
            individual_predictions = {}
            prediction_timestamps = []
            
            # Create future timestamps
            last_timestamp = df['timestamp'].max()
            for i in range(1, forecast_hours + 1):
                prediction_timestamps.append(last_timestamp + timedelta(hours=i))
            
            # Generate predictions from each model
            for model_name, model_data in models.items():
                try:
                    predictions = self.predict_with_model(
                        model_name, model_data, df, feature_cols, target_column, forecast_hours
                    )
                    if predictions is not None:
                        individual_predictions[model_name] = predictions
                except Exception as e:
                    logger.warning(f"⚠️ Prediction failed for {model_name}: {str(e)}")
            
            if not individual_predictions:
                logger.error(f"❌ No successful predictions for {target_column}")
                return None
            
            # Combine predictions using dynamic weights
            ensemble_predictions = []
            prediction_intervals = []
            
            for i in range(forecast_hours):
                hour_predictions = []
                hour_weights = []
                
                for model_name, predictions in individual_predictions.items():
                    if i < len(predictions):
                        hour_predictions.append(predictions[i])
                        hour_weights.append(weights.get(model_name, 0))
                
                if hour_predictions:
                    # Weighted average
                    weighted_pred = np.average(hour_predictions, weights=hour_weights)
                    ensemble_predictions.append(max(0, min(100, weighted_pred)))
                    
                    # Calculate prediction interval using ensemble variance
                    prediction_std = np.std(hour_predictions)
                    prediction_intervals.append({
                        'lower': max(0, weighted_pred - 1.96 * prediction_std),
                        'upper': min(100, weighted_pred + 1.96 * prediction_std)
                    })
                else:
                    ensemble_predictions.append(df[target_column].iloc[-1])
                    prediction_intervals.append({'lower': 0, 'upper': 100})
            
            # Model confidence based on ensemble agreement
            model_agreement = []
            for i in range(forecast_hours):
                hour_preds = [preds[i] for preds in individual_predictions.values() if i < len(preds)]
                if len(hour_preds) > 1:
                    agreement = 1 - (np.std(hour_preds) / (np.mean(hour_preds) + 1e-8))
                    model_agreement.append(max(0, min(1, agreement)))
                else:
                    model_agreement.append(0.5)
            
            result = {
                'timestamps': prediction_timestamps,
                'predictions': ensemble_predictions,
                'confidence_intervals': prediction_intervals,
                'model_agreement': np.mean(model_agreement),
                'individual_predictions': individual_predictions,
                'model_weights': weights,
                'algorithm_count': len(individual_predictions),
                'ensemble_metadata': ensemble['model_metadata']
            }
            
            logger.info(f"✅ Enhanced forecast generated: {len(ensemble_predictions)} points, "
                       f"{len(individual_predictions)} models, agreement: {result['model_agreement']:.2f}")
            
            return result
            
        except Exception as e:
            logger.error(f"❌ Error generating enhanced forecast: {str(e)}")
            return None
    
    def predict_with_model(self, model_name, model_data, df, feature_cols, target_column, forecast_hours):
        """
        Generate predictions using specific model type
        """
        try:
            if model_name == 'xgboost' or model_name == 'gradient_boost':
                model = model_data['model']
                scaler = model_data['scaler']
                
                predictions = []
                current_df = df.copy()
                
                for i in range(forecast_hours):
                    # Get features for current point
                    X = current_df[feature_cols].iloc[-1:].values
                    X_scaled = scaler.transform(X)
                    
                    # Predict next point
                    pred = model.predict(X_scaled)[0]
                    predictions.append(pred)
                    
                    # Update dataframe for next prediction (simplified)
                    next_timestamp = current_df['timestamp'].iloc[-1] + timedelta(hours=1)
                    next_row = current_df.iloc[-1].copy()
                    next_row['timestamp'] = next_timestamp
                    next_row[target_column] = pred
                    
                    # Update time features
                    next_row['hour'] = next_timestamp.hour
                    next_row['day_of_week'] = next_timestamp.dayofweek
                    
                    current_df = pd.concat([current_df, next_row.to_frame().T], ignore_index=True)
                
                return predictions
                
            elif model_name == 'lstm' and HAS_TENSORFLOW:
                model = model_data['model']
                feature_scaler = model_data['feature_scaler']
                target_scaler = model_data['target_scaler']
                lookback_window = model_data.get('lookback_window', 24)
                
                # Prepare LSTM input
                X_scaled = feature_scaler.transform(df[feature_cols])
                
                predictions = []
                current_sequence = X_scaled[-lookback_window:]
                
                for i in range(forecast_hours):
                    # Predict next point
                    X_input = current_sequence.reshape(1, lookback_window, -1)
                    pred_scaled = model.predict(X_input, verbose=0)[0]
                    pred = target_scaler.inverse_transform(pred_scaled.reshape(-1, 1))[0][0]
                    predictions.append(pred)
                    
                    # Update sequence (simplified - in practice you'd update all features)
                    next_features = current_sequence[-1].copy()
                    current_sequence = np.vstack([current_sequence[1:], next_features.reshape(1, -1)])
                
                return predictions
                
            elif model_name == 'prophet' and HAS_PROPHET:
                model = model_data['model']
                
                # Create future dataframe
                future_timestamps = []
                last_timestamp = df['timestamp'].max()
                for i in range(1, forecast_hours + 1):
                    future_timestamps.append(last_timestamp + timedelta(hours=i))
                
                future_df = pd.DataFrame({
                    'ds': future_timestamps,
                    'is_business_day': [(ts.dayofweek < 5) for ts in future_timestamps]
                })
                
                forecast = model.predict(future_df)
                return forecast['yhat'].tolist()
                
            elif model_name == 'arima' and HAS_STATSMODELS:
                model = model_data['model']
                forecast = model.forecast(steps=forecast_hours)
                return forecast.tolist()
            
        except Exception as e:
            logger.error(f"❌ Error predicting with {model_name}: {str(e)}")
            return None
    
    def get_model_health_status(self, server_id, target_column):
        """
        Get health status of ensemble model
        """
        try:
            ensemble_key = f'{server_id}_{target_column}'
            
            if ensemble_key not in self.models:
                return {'status': 'not_trained', 'message': 'Model not trained'}
            
            ensemble = self.models[ensemble_key]
            metadata = ensemble['model_metadata']
            performance_scores = ensemble['performance_scores']
            
            # Calculate overall health
            avg_performance = np.mean(list(performance_scores.values()))
            
            if avg_performance > self.performance_thresholds['excellent']:
                health_status = 'excellent'
            elif avg_performance > self.performance_thresholds['good']:
                health_status = 'good'
            elif avg_performance > self.performance_thresholds['acceptable']:
                health_status = 'acceptable'
            else:
                health_status = 'poor'
            
            # Check model age
            trained_at = metadata['trained_at']
            age_days = (datetime.now() - trained_at).days
            
            return {
                'status': health_status,
                'average_performance': avg_performance,
                'best_algorithm': metadata['best_algorithm'],
                'algorithm_count': len(performance_scores),
                'age_days': age_days,
                'data_points_used': metadata['data_points'],
                'needs_retraining': age_days > 7 or avg_performance < self.performance_thresholds['acceptable'],
                'performance_by_algorithm': performance_scores
            }
            
        except Exception as e:
            logger.error(f"❌ Error getting model health: {str(e)}")
            return {'status': 'error', 'message': str(e)} 