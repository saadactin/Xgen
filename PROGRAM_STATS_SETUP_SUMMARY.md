# Program CPU Time Analysis - Setup Summary

## ✅ What Was Implemented

Your request to store Program CPU Time Analysis data every 10 minutes has been **fully implemented**! Here's what's now available:

### 🔧 Backend Infrastructure
- ✅ **SQLProgramStats Model** - Stores program CPU time data every 10 minutes
- ✅ **Data Collection Function** - `collect_sql_program_stats()` in SQLServerConnector
- ✅ **Management Commands** - Multiple ways to start collection
- ✅ **API Endpoint** - `program_time_series_data` serves data to frontend
- ✅ **Integration** - Already integrated into main monitoring system

### 📊 Data Collected Every 10 Minutes
- Program/application names
- CPU time usage (milliseconds and seconds)
- Memory usage (KB)
- Session information (ID, status, login, host)
- Timestamp (rounded to 10-minute intervals)

### 🚀 How to Start Collection

#### Option 1: Program Stats Only (Recommended)
```bash
# Windows batch file
start_program_stats_only.bat

# Or management command
python manage.py start_continuous_collections --program-stats-only
```

#### Option 2: All Stats (Program + Wait + User + Drive I/O)
```bash
python manage.py start_continuous_collections
```

#### Option 3: One-time Collection
```bash
python manage.py collect_sql_program_stats --once
```

### 🧪 Testing & Monitoring

#### Test Current Status
```bash
python test_program_stats.py
```

#### Monitor Live Collection
```bash
python monitor_program_stats.py
```

### 📈 Frontend Display
The Program tab in your detailed instance page now shows:
- **Time Series Chart** - Program CPU time over 10-minute intervals
- **Interactive Features** - Click segments for details, time range buttons
- **Real-time Data** - Updates as new data is collected

## 🎯 Current Status

Based on the test run:
- ✅ **2 active servers** connected
- ✅ **89 total records** already collected
- ✅ **Collection working** - Just collected 39 new records
- ✅ **Continuous collection started** - Running in background

## 📋 Files Created/Modified

### New Files:
- `start_program_stats_collection.py` - Python script for continuous collection
- `start_program_stats_collection.bat` - Windows batch file
- `start_program_stats_only.bat` - Windows batch file (program stats only)
- `test_program_stats.py` - Test script
- `monitor_program_stats.py` - Monitoring script
- `database_monitoring/management/commands/start_continuous_collections.py` - Management command
- `PROGRAM_STATS_COLLECTION.md` - Comprehensive documentation
- `PROGRAM_STATS_SETUP_SUMMARY.md` - This summary

### Existing Files (Already Working):
- `database_monitoring/models.py` - SQLProgramStats model
- `database_monitoring/utils.py` - Collection function
- `database_monitoring/views/detailed_instance_views.py` - API endpoint
- `templates/database_monitoring/detailed_instance.html` - Frontend display

## 🚀 Next Steps

1. **Start the collection** (if not already running):
   ```bash
   start_program_stats_only.bat
   ```

2. **Monitor the collection**:
   ```bash
   python monitor_program_stats.py
   ```

3. **View the data** in your ActMon dashboard:
   - Go to any server's detailed instance page
   - Click the "Program" tab
   - You should see the CPU time analysis chart

4. **For production**, consider setting up as a Windows scheduled task to run every 10 minutes

## 💡 Key Features

- **Automatic 10-minute intervals** - Data is collected and stored every 10 minutes
- **Multiple server support** - Works with all your active SQL Server instances
- **Error handling** - Graceful handling of connection issues
- **Performance optimized** - Lightweight collection process
- **Real-time display** - Charts update as new data arrives
- **Historical data** - Stores data indefinitely for trend analysis

Your Program CPU Time Analysis is now **fully operational** and collecting data every 10 minutes! 🎉 