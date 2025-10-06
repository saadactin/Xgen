# 🤖 Machine Learning Features for ActMon Database Monitoring

## Overview

ActMon now includes advanced machine learning capabilities that transform your database monitoring from reactive to **predictive**. These features help you anticipate problems before they occur, optimize performance proactively, and make data-driven capacity decisions.

## 🚀 Key ML Features

### 1. 📈 **Performance Forecasting**
- **CPU Usage Prediction**: Forecast CPU utilization trends up to 7 days
- **Memory Growth Analysis**: Predict memory consumption patterns
- **Connection Load Forecasting**: Anticipate connection pool usage
- **Read/Write Latency Trends**: Forecast disk I/O latency patterns

### 2. 🚨 **Anomaly Detection**
- **Multi-Algorithm Detection**: Uses Isolation Forest, One-Class SVM, and statistical methods
- **Context-Aware Analysis**: Considers business hours, recent changes, and system load
- **False Positive Reduction**: Smart filtering to reduce alert noise
- **Severity Classification**: Automatic severity assignment based on impact

### 3. ⚡ **Query Performance Prediction**
- **Execution Time Prediction**: Predict how long queries will take
- **Resource Usage Forecasting**: Estimate CPU and memory consumption
- **Performance Risk Assessment**: Identify potentially slow queries
- **Optimization Suggestions**: AI-generated recommendations for query improvement

### 4. 📊 **Capacity Planning**
- **Resource Exhaustion Forecasting**: Predict when resources will be depleted
- **Growth Trend Analysis**: Understand usage patterns and growth rates
- **Threshold Breach Prediction**: Know when critical levels will be reached
- **Actionable Recommendations**: Get specific suggestions for capacity management

### 5. 🎯 **Intelligent Alerting**
- **Priority Scoring**: ML-calculated alert priorities
- **Business Impact Assessment**: Understand real business impact
- **Context Enrichment**: Alerts include relevant system context
- **Auto-Remediation Suggestions**: Actionable resolution steps

## 🛠 Installation & Setup

### 1. Install ML Dependencies

```bash
pip install -r requirements.txt
```

The ML features require these additional packages:
- scikit-learn (machine learning algorithms)
- pandas & numpy (data processing)
- matplotlib & plotly (visualization)
- tensorflow (deep learning capabilities)
- statsmodels & prophet (time series analysis)

### 2. Train Initial Models

```bash
# Train models for all servers
python manage.py train_ml_models --all-servers

# Train models for specific server
python manage.py train_ml_models --server-id YOUR_SERVER_ID

# Force retrain existing models
python manage.py train_ml_models --all-servers --retrain-existing
```

### 3. Verify ML Setup

1. Go to **ML Insights Dashboard** from the main dashboard
2. Check that servers show "ML-Enabled" status
3. Open individual server ML dashboards to see features

## 📱 Using the ML Features

### Accessing ML Features

1. **System-wide ML Insights**: Click "ML Insights" on the main dashboard
2. **Server-specific ML**: Click "ML Dashboard" on any server detail page
3. **Performance Forecasting**: Available in ML dashboard with configurable time ranges
4. **Query Analysis**: Use the query prediction tool in ML dashboard

### ML Dashboard Components

#### Performance Forecasting
```
📈 24-Hour CPU Usage Forecast
🧠 Confidence intervals and trend analysis
⚠️ Automatic alerts for predicted issues
```

#### Anomaly Detection
```
🔍 Real-time anomaly scanning
📊 Multiple detection algorithms
🎯 Severity classification and context
```

#### Capacity Planning
```
📊 30-day resource forecasts
⚠️ Capacity exhaustion warnings
💡 Growth trend analysis
```

#### Query Performance Prediction
```
⚡ Paste SQL queries for analysis
🎯 Performance risk assessment
💡 Optimization suggestions
```

### Understanding ML Insights

#### Forecast Accuracy
- **Green**: High confidence predictions (R² > 0.8)
- **Yellow**: Medium confidence predictions (R² 0.6-0.8)
- **Red**: Low confidence predictions (R² < 0.6)

#### Anomaly Severity
- **High**: Multiple algorithms detected + business impact
- **Medium**: Single algorithm detection or moderate impact
- **Low**: Statistical anomalies with low impact

#### Capacity Status
- **Healthy**: No issues predicted in next 30 days
- **Warning**: Thresholds may be reached in 7-30 days
- **Critical**: Issues predicted within 7 days

## 🔧 Configuration

### Model Training Schedule

Models automatically retrain when:
- More than 7 days old
- Accuracy drops below thresholds
- Significant data pattern changes detected

### Threshold Configuration

Edit `database_monitoring/ml/capacity_planner.py`:

```python
self.thresholds = {
    'cpu_critical': 85,      # CPU usage critical threshold
    'cpu_warning': 70,       # CPU usage warning threshold
    'memory_critical': 90,   # Memory usage critical threshold
    'memory_warning': 75,    # Memory usage warning threshold
    # ... customize as needed
}
```

### Algorithm Selection

The system uses ensemble methods by default:
- **Forecasting**: Gradient Boosting + Linear Regression + Moving Average
- **Anomaly Detection**: Isolation Forest + One-Class SVM + Statistical Methods
- **Query Analysis**: Random Forest + TF-IDF + Feature Engineering

## 📊 API Endpoints

### ML Data APIs
```
GET /database/ml/{server_id}/forecast/?hours=24
GET /database/ml/{server_id}/anomalies/
GET /database/ml/{server_id}/capacity-planning/?days=30
POST /database/ml/{server_id}/query-prediction/
POST /database/ml/{server_id}/train-models/
GET /database/ml/{server_id}/model-status/
```

### Example API Usage

```javascript
// Get 48-hour performance forecast
fetch('/database/ml/server-123/forecast/?hours=48')
  .then(response => response.json())
  .then(data => {
    console.log('CPU forecast:', data.forecasts.cpu_usage_percent);
    console.log('Memory forecast:', data.forecasts.memory_usage_percent);
  });

// Predict query performance
fetch('/database/ml/server-123/query-prediction/', {
  method: 'POST',
  headers: {'Content-Type': 'application/json'},
  body: JSON.stringify({
    query_text: 'SELECT * FROM users WHERE created_at > ?',
    execution_context: {
      hour: 14,
      day_of_week: 1,
      is_business_hour: true
    }
  })
})
.then(response => response.json())
.then(data => {
  console.log('Predicted duration:', data.predictions.predicted_duration_ms);
  console.log('Risk level:', data.risk_assessment.level);
});
```

## 🎯 Best Practices

### Data Quality
- **Ensure Consistent Collection**: ML requires regular metric collection
- **Minimum Data Requirements**: 
  - 50+ data points for forecasting
  - 100+ data points for anomaly detection
  - 100+ queries for query performance models

### Model Maintenance
- **Regular Retraining**: Models retrain automatically every 7 days
- **Monitor Accuracy**: Check ML health status regularly
- **Update Thresholds**: Adjust based on your environment's needs

### Interpretation Guidelines
- **Forecasts**: Focus on trends rather than exact values
- **Anomalies**: Investigate high-severity anomalies first
- **Capacity Planning**: Act on predictions 5-7 days in advance
- **Query Predictions**: Use for optimization, not absolute timing

## 🔍 Troubleshooting

### Common Issues

#### "No ML Models Available"
```bash
# Solution: Train models
python manage.py train_ml_models --server-id YOUR_SERVER_ID
```

#### "Insufficient Data for Training"
```bash
# Ensure metrics collection is running
python manage.py collect_metrics --server-id YOUR_SERVER_ID

# Check data exists
# Go to server detail page and verify metrics are being collected
```

#### Poor Forecast Accuracy
- **Check data quality**: Ensure consistent metric collection
- **Review time range**: More historical data improves accuracy
- **Consider seasonality**: Some patterns require longer training periods

#### High False Positive Rate
- **Adjust thresholds**: Modify anomaly detection sensitivity
- **Check context**: Ensure business hours and system context are correct
- **Review model training**: May need more diverse training data

### Debug Information

Enable ML debug logging in `settings.py`:

```python
LOGGING = {
    'loggers': {
        'database_monitoring.ml': {
            'level': 'DEBUG',
            'handlers': ['console'],
        },
    },
}
```

## 🚦 Performance Impact

### Resource Usage
- **Model Training**: CPU-intensive, runs in background
- **Prediction Generation**: Lightweight, < 100ms typical response
- **Model Storage**: ~10-50MB per server depending on data volume

### Scaling Considerations
- **Small Deployments** (1-10 servers): Minimal impact
- **Medium Deployments** (10-50 servers): Monitor training schedule
- **Large Deployments** (50+ servers): Consider distributed training

## 🔮 Future Enhancements

### Planned Features
- **Deep Learning Models**: LSTM networks for complex patterns
- **Cross-Server Analysis**: Learn from similar server patterns
- **Automated Remediation**: Self-healing capabilities
- **Custom Model Training**: Domain-specific model customization
- **Advanced Visualizations**: Interactive ML insights
- **Integration APIs**: External system integration

### Roadmap
- **Q1**: Enhanced anomaly detection with seasonal adjustment
- **Q2**: Automated query optimization recommendations
- **Q3**: Distributed training for large deployments
- **Q4**: Advanced capacity planning with budget integration

## 📞 Support

### Getting Help
1. **Check logs**: Enable debug logging for detailed information
2. **Review documentation**: This README covers most common scenarios
3. **Test with sample data**: Use the sample data generation tools
4. **Community support**: Create issues in the project repository

### Contributing
We welcome contributions to the ML features:
- **Algorithm improvements**: Better prediction accuracy
- **New model types**: Additional ML capabilities
- **Performance optimization**: Faster training and prediction
- **Documentation**: Usage examples and best practices

---

## 🎉 Conclusion

The ML features in ActMon transform your database monitoring from reactive to proactive. By predicting issues before they occur, you can:

- **Prevent Downtime**: Address capacity issues before they impact users
- **Optimize Performance**: Identify and fix slow queries proactively
- **Reduce Alert Fatigue**: Smart alerting focuses on real issues
- **Plan Capacity**: Make informed decisions about resource allocation

Start by training models for your most critical servers, then expand ML coverage as you see the benefits. The system learns and improves over time, making your database monitoring increasingly intelligent and effective.

**Happy monitoring! 🚀** 