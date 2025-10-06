# SQL Program Stats Collection

This document explains how to set up and use the SQL Program CPU Time Analysis feature that collects data every 10 minutes.

## Overview

The Program CPU Time Analysis feature collects data from SQL Server's `sys.dm_exec_sessions` to track:
- Program/application names
- CPU time usage per program
- Memory usage per program
- Session information
- User login names and host names

This data is collected every 10 minutes and stored in the `SQLProgramStats` model for display in the Program tab charts.

## Data Collection

### What Data is Collected

The system collects the following information every 10 minutes:

```sql
SELECT 
    sp.session_id,
    sp.login_name,
    sp.host_name,
    sp.program_name,
    sp.cpu_time AS cpu_time_ms,
    CAST(sp.cpu_time AS FLOAT) / 1000 AS cpu_time_sec,
    sp.memory_usage * 8 AS memory_kb,
    sp.status,
    sp.last_request_start_time,
    sp.last_request_end_time,
    sp.client_interface_name
FROM sys.dm_exec_sessions sp
WHERE sp.is_user_process = 1
ORDER BY sp.cpu_time DESC
```

### Data Storage

Data is stored in the `SQLProgramStats` model with the following fields:
- `program_name`: Name of the application/program
- `session_id`: SQL Server session ID
- `login_name`: User login name
- `host_name`: Client host name
- `cpu_time_ms`: CPU time in milliseconds
- `cpu_time_sec`: CPU time in seconds
- `memory_kb`: Memory usage in KB
- `status`: Session status
- `collected_at`: Timestamp (rounded to 10-minute intervals)

## Starting Data Collection

### Option 1: Program Stats Only (Recommended)

To collect only program stats every 10 minutes:

```bash
# Using the batch file (Windows)
start_program_stats_only.bat

# Using the management command
python manage.py start_continuous_collections --program-stats-only

# Using the Python script
python start_program_stats_collection.py
```

### Option 2: All Stats Collection

To collect all stats (program stats, wait stats, user stats, drive I/O) every 10 minutes:

```bash
# Using the management command
python manage.py start_continuous_collections
```

### Option 3: One-time Collection

To collect data once and exit:

```bash
# Program stats only
python manage.py collect_sql_program_stats --once

# All stats
python manage.py start_continuous_collections --once
```

## Testing the Collection

### Test Current Data

To check if data collection is working:

```bash
python test_program_stats.py
```

This will:
- Show existing program stats records
- Test connections to all active servers
- Attempt to collect new data
- Display summary statistics

### Manual Testing

You can also test individual components:

```bash
# Test program stats collection for a specific server
python manage.py collect_sql_program_stats --once

# Check the database for records
python manage.py shell
```

In the Django shell:
```python
from database_monitoring.models import SQLProgramStats
from django.utils import timezone
from datetime import timedelta

# Check total records
print(f"Total records: {SQLProgramStats.objects.count()}")

# Check recent records
recent = SQLProgramStats.objects.filter(
    collected_at__gte=timezone.now() - timedelta(hours=1)
).count()
print(f"Records in last hour: {recent}")

# Show sample data
for record in SQLProgramStats.objects.order_by('-collected_at')[:5]:
    print(f"{record.program_name}: {record.cpu_time_sec:.2f}s at {record.collected_at}")
```

## Integration with Main Monitoring

The program stats collection is already integrated into the main monitoring system:

1. **Main Metrics Collection**: The `collect_all_metrics()` function in `database_monitoring/utils.py` includes program stats collection
2. **Continuous Monitoring**: The `run_continuous_monitoring` command includes program stats collection
3. **Auto Collection**: The `run_auto_collection` command runs every 10 minutes and includes program stats

## Frontend Display

The collected data is displayed in the Program tab of the detailed instance page:

1. **Time Series Chart**: Shows program CPU time over time in 10-minute intervals
2. **Interactive Features**: 
   - Click on chart segments to see program details
   - Time range buttons (24h, 7d, 30d)
   - Tooltips with detailed information
3. **Data Format**: Stacked bar chart showing CPU time by program

## Troubleshooting

### No Data Appearing

1. **Check if collection is running**:
   ```bash
   python test_program_stats.py
   ```

2. **Check server connections**:
   ```bash
   python manage.py shell
   ```
   ```python
   from database_monitoring.models import DatabaseServer
   for server in DatabaseServer.objects.filter(is_active=True):
       print(f"{server.name}: {server.status}")
   ```

3. **Check for errors in logs**:
   - Look for error messages in the console output
   - Check Django logs for database errors

### Common Issues

1. **No user processes**: If there are no user processes running on SQL Server, no data will be collected (this is normal)

2. **Connection issues**: Ensure SQL Server is accessible and credentials are correct

3. **Permission issues**: The SQL Server user needs access to `sys.dm_exec_sessions`

4. **Database errors**: Check if the `SQLProgramStats` table exists and is accessible

### Performance Considerations

- Data is collected every 10 minutes, not continuously
- Old data is automatically cleaned up (older than 30 days)
- The collection process is designed to be lightweight
- Multiple servers can be monitored simultaneously

## Monitoring the Collection

### Check Collection Status

```bash
# Check if collection is running
python test_program_stats.py

# Check recent data
python manage.py shell
```

```python
from database_monitoring.models import SQLProgramStats
from django.utils import timezone
from datetime import timedelta

# Check data from last hour
hour_ago = timezone.now() - timedelta(hours=1)
recent_data = SQLProgramStats.objects.filter(collected_at__gte=hour_ago)
print(f"Records in last hour: {recent_data.count()}")

# Check data by server
for server in DatabaseServer.objects.filter(is_active=True):
    server_data = recent_data.filter(server=server)
    print(f"{server.name}: {server_data.count()} records")
```

### Log Files

The collection process logs information to:
- Console output (when running manually)
- Django logs (when running as a service)
- Database (collection timestamps and record counts)

## Scheduling

For production use, consider setting up the collection as a scheduled task:

### Windows Task Scheduler

1. Create a new scheduled task
2. Set trigger to run every 10 minutes
3. Action: Start a program
4. Program: `python`
5. Arguments: `manage.py start_continuous_collections --program-stats-only`

### Linux Cron

Add to crontab:
```bash
# Run every 10 minutes
*/10 * * * * cd /path/to/actmon && python manage.py start_continuous_collections --program-stats-only
```

## Data Retention

- Data is stored indefinitely by default
- Consider implementing data cleanup for old records
- The system can handle large amounts of historical data

## Security Considerations

- Only user processes are collected (system processes are filtered out)
- Sensitive information like connection strings is not logged
- Database credentials should be properly secured
- Consider implementing data encryption for sensitive environments 