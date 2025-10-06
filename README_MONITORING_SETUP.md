# ActMon Database Monitoring - Quick Setup Guide

## Problem Solved ✅

You no longer need to manually run `python manage.py test_live_collection --server-id YOUR_SERVER_ID` for each database server. 

The system now **automatically collects both server metrics AND query performance data** for all servers with a single command.

## Quick Setup (2 minutes)

### Option 1: Interactive Setup (Recommended)
```bash
python setup_monitoring.py
```
This will guide you through testing connections and setting up monitoring for all your servers.

### Option 2: Direct Command
```bash
# Collect metrics and query performance for ALL servers
python manage.py collect_metrics --verbose

# Or for a specific server
python manage.py collect_metrics --server-id YOUR_SERVER_ID --verbose
```

### Option 3: Comprehensive Setup
```bash
# Test all connections first
python manage.py start_monitoring --test-only

# Then set up full monitoring
python manage.py start_monitoring
```

## What Gets Collected Now

For **each server**, the system automatically collects:

1. **Server Metrics** (for performance charts):
   - CPU usage, Memory usage, Connections
   - Buffer cache hit ratio, I/O statistics
   - Lock waits, batch requests, etc.

2. **Query Performance Data** (for Top Problem Categories):
   - CPU-intensive queries
   - I/O-intensive queries  
   - Frequently executed queries
   - Long-running queries

## Automation Options

### Windows (Task Scheduler)
Create a task that runs every 15 minutes:
```
Program: python.exe
Arguments: manage.py collect_metrics
Start in: E:\Ai Tool\ActMon
```

### Linux/Mac (Cron Job)
Add to crontab (`crontab -e`):
```bash
# Collect metrics every 15 minutes
*/15 * * * * cd /path/to/ActMon && python manage.py collect_metrics
```

### Manual Collection
```bash
# Run this whenever you want fresh data
python manage.py collect_metrics
```

## Web Interface Features

### Enhanced "Collect Metrics" Button
- Click the **"Collect Metrics"** button on any server detail page
- Now collects BOTH server metrics AND query performance data
- Shows detailed results including query collection status

### Dashboard Features Now Working
- ✅ **Top Problem Categories** - Shows CPU hogs, I/O intensive queries, etc.
- ✅ **Performance Charts** - Real-time server metrics
- ✅ **Server Status** - Live connection monitoring
- ✅ **Historical Data** - Trends over time

## Troubleshooting

### "No Performance Data Available"
- **Cause**: Server has no recent query activity
- **Solution**: Execute some SQL queries on your server, then run `python manage.py collect_metrics`

### "Connection Failed"
- **Cause**: Database server is offline or unreachable
- **Solution**: Check server status, credentials, and network connectivity

### "No Query Data Found"
- **Cause**: SQL Server DMVs are empty (server restart or no activity)
- **Solution**: This is normal - run some queries on the server to generate data

## Commands Reference

| Command | Purpose |
|---------|---------|
| `python setup_monitoring.py` | Interactive setup for all servers |
| `python manage.py collect_metrics` | Collect data for all servers |
| `python manage.py collect_metrics --server-id ID` | Collect data for specific server |
| `python manage.py start_monitoring --test-only` | Test connections only |
| `python manage.py start_monitoring` | Full setup with data collection |

## Success Indicators

✅ **Working Correctly When:**
- Dashboard shows "Top Problem Categories" with query data
- Server detail pages show performance charts
- "Collect Metrics" button reports query collection success
- `collect_metrics` command reports "X queries collected"

❌ **Needs Attention When:**
- "No Performance Data Available" message appears
- Query collection shows 0 queries consistently
- Connection tests fail

---

**🎉 You're all set!** The system now automatically handles monitoring for all your database servers. Just run `python manage.py collect_metrics` regularly (or set up automation) to keep your data fresh.