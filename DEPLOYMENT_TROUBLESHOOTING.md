# ActMon Deployment Troubleshooting Guide

## "Failed to load CPU data: undefined" Error

This error typically occurs when the frontend can't communicate with the backend API. Here's how to troubleshoot:

### 1. **Check Browser Console**
Open browser developer tools (F12) and check the Console tab for detailed error messages.

### 2. **Test API Directly**
Use the debug functions in the browser console:

```javascript
// Test CPU API for current server
testCpuAPI();

// Test CPU API for specific server ID
testCpuAPIForServer('681e81fe-6353-49cc-ae36-b7e5e4aabb5f');
```

### 3. **Common Issues and Solutions**

#### **A. CORS Issues**
**Symptoms:** Network errors in console, "Access to fetch blocked by CORS policy"

**Solution:** 
- Check if `CORS_ALLOW_ALL_ORIGINS = True` is set in `ActMon/settings.py`
- Ensure `corsheaders` middleware is enabled
- Restart Django server after changing CORS settings

#### **B. Authentication Issues**
**Symptoms:** 403 Forbidden errors, "Permission denied"

**Solution:**
- Ensure you're logged in to the application
- Check if the user has admin or database admin permissions
- Verify the user is assigned to the server (for database admins)

#### **C. Server Not Found**
**Symptoms:** 404 errors, "Server not found"

**Solution:**
- Verify the server ID exists in the database
- Check if the server has metric data

#### **D. Database Connection Issues**
**Symptoms:** 500 errors, database connection errors

**Solution:**
- Check database connection settings
- Verify PostgreSQL is running
- Check database credentials

### 4. **Run Debug Script**

Use the provided debug script to test the API:

```bash
# Test local API
python debug_api.py

# Test remote API
python debug_api.py http://your-server.com 681e81fe-6353-49cc-ae36-b7e5e4aabb5f
```

### 5. **Check Server Logs**

Look for errors in:
- Django development server logs
- Web server logs (Apache/Nginx)
- Database logs

### 6. **Verify Data Exists**

Check if the server has metric data:

```python
python manage.py shell -c "
from database_monitoring.models import DatabaseServer, SQLServerMetricHistory
server = DatabaseServer.objects.get(id='681e81fe-6353-49cc-ae36-b7e5e4aabb5f')
records = SQLServerMetricHistory.objects.filter(server=server)
print(f'Records: {records.count()}')
if records.exists():
    latest = records.order_by('-timestamp').first()
    print(f'Latest: {latest.timestamp}')
"
```

### 7. **Check Metric Collection**

Ensure metrics are being collected:

```bash
# Check if metric collection is running
python manage.py collect_metrics_continuous

# Or check the scheduler
python manage.py shell -c "
from django_apscheduler.models import DjangoJob
jobs = DjangoJob.objects.all()
for job in jobs:
    print(f'{job.id}: {job.next_run_time}')
"
```

### 8. **Network/Firewall Issues**

**Symptoms:** Timeout errors, connection refused

**Solution:**
- Check if the server is accessible from the client
- Verify firewall settings
- Check if the correct port is open

### 9. **Browser Cache Issues**

**Symptoms:** Old data showing, inconsistent behavior

**Solution:**
- Clear browser cache (Ctrl+Shift+Delete)
- Use incognito/private browsing mode
- Click the "Force Hard Refresh" button in the UI

### 10. **Environment-Specific Issues**

#### **Development vs Production**
- Ensure `DEBUG = False` in production
- Check `ALLOWED_HOSTS` includes your domain
- Verify static files are collected and served

#### **Different Timezones**
- Check if timezone settings are correct
- Verify `USE_TZ = False` is set
- Ensure timestamps are in the expected format

### 11. **Quick Fixes to Try**

1. **Restart Django server**
2. **Clear browser cache**
3. **Log out and log back in**
4. **Check if metric collection is running**
5. **Verify server has recent data**

### 12. **Debug Information to Collect**

When reporting issues, provide:

1. **Browser console errors**
2. **Network tab responses**
3. **Server logs**
4. **Debug script output**
5. **Database record count**
6. **User permissions**

### 13. **Emergency Fallback**

If all else fails:

1. **Restart the entire application**
2. **Check database connectivity**
3. **Verify all services are running**
4. **Check system resources (CPU, memory, disk)**

---

## **Quick Diagnostic Commands**

```bash
# Check server health
python debug_api.py

# Check database
python manage.py dbshell

# Check migrations
python manage.py showmigrations

# Check static files
python manage.py collectstatic --dry-run

# Check running processes
python manage.py shell -c "
from django_apscheduler.models import DjangoJob
print('Scheduled jobs:', DjangoJob.objects.count())
"
```

---

**Need more help?** Check the browser console for specific error messages and use the debug functions provided in the UI. 