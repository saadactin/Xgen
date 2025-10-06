# Alert Testing Guide

This guide explains how to test alerts on different servers to ensure the alert system is working properly.

## Available Testing Scripts

### 1. Quick Alert Test (`quick_alert_test.py`)
**Purpose**: Simple, fast test to verify alerts are working on any server.

**Usage**:
```bash
# Basic test
python quick_alert_test.py

# Clean up test alerts
python quick_alert_test.py --cleanup
```

**What it does**:
- Creates 1 system alert
- Creates 1 database alert (if servers exist)
- Shows current alert counts
- Perfect for quick verification

### 2. Server-Specific Alert Test (`test_server_alerts.py`)
**Purpose**: Creates comprehensive test alerts for all active servers.

**Usage**:
```bash
# Create test alerts for all servers
python test_server_alerts.py

# Show alert summary only
python test_server_alerts.py --summary

# Clean up test alerts
python test_server_alerts.py --cleanup
```

**What it does**:
- Creates 3 alerts per server (Critical CPU, High Memory, Medium Connection)
- Creates system alerts for different server types
- Shows detailed summary by server
- Good for thorough testing

### 3. Comprehensive Alert Test (`test_alerts.py`)
**Purpose**: Full system testing including APIs and dashboard verification.

**Usage**:
```bash
# Full test with cleanup
python test_alerts.py

# Full test without cleanup (keep alerts for inspection)
python test_alerts.py --no-cleanup

# Clean up only
python test_alerts.py --cleanup-only

# Test against different URL
python test_alerts.py --url http://your-server:8000
```

**What it does**:
- Creates test alerts
- Tests API endpoints
- Verifies dashboard display
- Tests acknowledgment functionality
- Shows comprehensive summary

## Testing on Different Servers

### Method 1: Environment Variable
Set the server name as an environment variable:

```bash
# Windows
set SERVER_NAME=Production-Server-01
python quick_alert_test.py

# Linux/Mac
export SERVER_NAME=Production-Server-01
python quick_alert_test.py
```

### Method 2: Copy Scripts to Each Server
1. Copy the testing scripts to each server
2. Run them individually on each server
3. Check the central dashboard for alerts from all servers

### Method 3: Remote Execution
Run the scripts remotely on different servers:

```bash
# Using SSH (Linux/Mac)
ssh user@server1 "cd /path/to/actmon && python quick_alert_test.py"
ssh user@server2 "cd /path/to/actmon && python quick_alert_test.py"

# Using PowerShell (Windows)
Invoke-Command -ComputerName server1 -ScriptBlock { cd "E:\Ai Tool\ActMon"; python quick_alert_test.py }
```

## What to Check After Running Tests

### 1. Dashboard Verification
- Open the main dashboard
- Check the "Live Database Alerts" panel on the right
- Verify alerts appear with correct severity colors
- Check that alert counts are updated

### 2. Alert Details
- Click on alert cards to verify they link to detail pages
- Check that server names and timestamps are correct
- Verify severity levels are displayed properly

### 3. Real-time Updates
- Wait 30 seconds for auto-refresh
- Verify alerts update automatically
- Test pause/resume auto-refresh functionality

### 4. Acknowledgment Testing
- Try acknowledging alerts (if you have operator access)
- Verify alerts change status after acknowledgment

## Troubleshooting

### Alerts Not Appearing
1. **Check Django server is running**:
   ```bash
   python manage.py runserver
   ```

2. **Verify database connection**:
   ```bash
   python manage.py check
   ```

3. **Check alert models**:
   ```bash
   python manage.py shell
   >>> from monitoring.models import Alert
   >>> Alert.objects.count()
   ```

### API Errors
1. **Check API endpoints**:
   - System alerts: `/alerts/api/`
   - Database alerts: `/database/alerts/api/`

2. **Verify URL configuration**:
   - Check `urls.py` files
   - Ensure API views are properly configured

### Dashboard Issues
1. **Check JavaScript console** for errors
2. **Verify static files** are served correctly
3. **Check template syntax** in dashboard.html

## Alert Types and Severity

### System Alerts
- **Critical**: Red, immediate attention required
- **Warning**: Orange, attention needed soon
- **Info**: Blue, informational only

### Database Alerts
- **Critical**: Red, immediate action required
- **High**: Orange, high priority
- **Medium**: Yellow, moderate priority
- **Low**: Green, low priority

## Best Practices

1. **Test Regularly**: Run quick tests weekly to ensure alert system is working
2. **Clean Up**: Always clean up test alerts after verification
3. **Document Issues**: Note any problems found during testing
4. **Monitor Real Alerts**: Watch for real alerts from your servers
5. **Backup First**: Always backup your database before extensive testing

## Example Testing Workflow

```bash
# 1. Quick test on current server
python quick_alert_test.py

# 2. Check dashboard for alerts
# Open browser and verify alerts appear

# 3. Test on different servers
set SERVER_NAME=Server-A
python quick_alert_test.py

set SERVER_NAME=Server-B
python quick_alert_test.py

# 4. Verify all alerts appear on dashboard
# Check that alerts from different servers are visible

# 5. Clean up test alerts
python quick_alert_test.py --cleanup
```

## Support

If you encounter issues:
1. Check the Django logs for errors
2. Verify all dependencies are installed
3. Ensure database migrations are applied
4. Check that monitoring agents are running on target servers

The alert system should now be working properly across all your servers! 