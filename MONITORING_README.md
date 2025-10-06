# ActMon Continuous Monitoring System

## Overview
ActMon now includes a built-in continuous monitoring system that automatically:
- Monitors server status every 10 minutes
- Collects SQL statement statistics every 10 minutes
- Updates server status in real-time
- Logs all activities to `continuous_monitor.log`

## Features

### ✅ Automatic Monitoring
- **Server Status**: Checks if servers are online/offline every 10 minutes
- **SQL Stats Collection**: Collects top SQL statements with performance metrics
- **Real-time Updates**: Updates server status immediately when changes are detected
- **Error Handling**: Graceful error handling with detailed logging

### ✅ Built-in Integration
- **Django Integration**: Automatically starts when Django runs
- **Background Threading**: Runs in background without blocking the main application
- **Graceful Shutdown**: Handles Ctrl+C and system signals properly
- **Logging**: Comprehensive logging to both file and console

## Usage

### Method 1: Automatic (Recommended)
The monitoring starts automatically when you run Django:
```bash
python manage.py runserver
```

### Method 2: Manual Start
Start monitoring manually:
```bash
python start_monitoring.py
```

### Method 3: Custom Interval
Start with custom monitoring interval:
```bash
python database_monitoring/continuous_monitor.py --interval 5
```

## Configuration

### Monitoring Interval
Default: 10 minutes
- Can be changed via command line argument
- Affects both server status checks and SQL stats collection

### Logging
- **File**: `continuous_monitor.log` in project root
- **Console**: Real-time output during manual execution
- **Level**: INFO (configurable)

### Database Updates
- **Server Status**: Updated immediately when status changes
- **SQL Stats**: Stored with timestamp for historical analysis
- **Metrics**: Collected for all online servers

## Monitoring Data

### Server Status
- `online`: Server is responding and accessible
- `offline`: Server is not responding
- `error`: Connection error occurred

### SQL Statement Stats
- **SQL Hash**: Unique identifier for each SQL statement
- **Average Elapsed Time**: Performance metric in milliseconds
- **Query Text**: Sample of the actual SQL query
- **Collection Time**: Timestamp when stats were collected

## Files

### Core Files
- `database_monitoring/continuous_monitor.py`: Main monitoring logic
- `database_monitoring/apps.py`: Django integration
- `start_monitoring.py`: Manual start script

### Log Files
- `continuous_monitor.log`: Monitoring activity log

### Database Models
- `SQLStatementStats`: Stores SQL performance data
- `DatabaseServer`: Server status and configuration

## Troubleshooting

### Monitoring Not Starting
1. Check Django logs for startup errors
2. Verify database connections
3. Check server configurations

### No SQL Stats Data
1. Ensure servers are online
2. Check SQL Server permissions
3. Verify query execution permissions

### High CPU Usage
1. Increase monitoring interval
2. Check for connection leaks
3. Monitor log file size

## Stopping Monitoring

### Automatic Mode
- Stop Django server: `Ctrl+C`
- Monitoring stops automatically

### Manual Mode
- Press `Ctrl+C` in the monitoring terminal
- Graceful shutdown with cleanup

## Performance Considerations

### Recommended Settings
- **Interval**: 10 minutes (good balance of data freshness and performance)
- **Log Level**: INFO (sufficient detail without overhead)
- **Threading**: Daemon threads (don't block application shutdown)

### Resource Usage
- **CPU**: Minimal (mostly idle between cycles)
- **Memory**: Low (cleanup after each cycle)
- **Network**: Only during active monitoring periods
- **Disk**: Log file growth (~1MB per day)

## Integration with Web Interface

The continuous monitoring feeds data to:
- **Dashboard**: Real-time server status
- **Detailed Instance View**: SQL performance charts
- **Alerts**: Automatic alert generation
- **Historical Analysis**: Trend analysis and forecasting

## Next Steps

1. **Start Django**: `python manage.py runserver`
2. **Check Logs**: Monitor `continuous_monitor.log`
3. **View Dashboard**: Access web interface
4. **Monitor SQL Stats**: Check detailed instance views

The system will automatically start collecting data and updating the web interface! 