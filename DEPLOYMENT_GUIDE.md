# 🚀 ActMon Deployment Guide

This guide will help you deploy ActMon Database Monitoring System on your server with all the necessary cleanup and setup steps.

## 📋 **Pre-Deployment Checklist**

### **System Requirements**
- **Python 3.8+** (Python 3.10+ recommended)
- **Database**: SQLite (development) or PostgreSQL/MySQL (production)
- **Memory**: Minimum 4GB RAM (8GB+ recommended for ML features)
- **Storage**: Minimum 10GB free space
- **Network**: Access to SQL Server instances you want to monitor

### **Dependencies**
- Django 4.2+
- scikit-learn 1.3+
- pandas 2.0+
- numpy 1.24+
- pyodbc (for SQL Server connections)
- Chart.js (included via CDN)

## 🧹 **Pre-Deployment Cleanup Steps**

### **1. Clean Existing ML Models and Cache**
```bash
# This clears all cached models and retrains them with consistent features
python manage.py clear_ml_cache
```

### **2. Clean Duplicate Database Queries**
```bash
# This removes duplicate query records that can cause ML training issues
python manage.py clean_duplicate_queries
```

### **3. Fix ML Model Compatibility**
```bash
# This ensures all ML models are compatible with the current feature set
python manage.py fix_ml_compatibility
```

### **4. Test Auto ML Training**
```bash
# This verifies that the ML system is working correctly
python manage.py auto_retrain_ml
```

## 🛠️ **Deployment Methods**

### **Method 1: Automated Deployment (Recommended)**

#### **For Linux/macOS:**
```bash
# Make the script executable
chmod +x deploy.sh

# Run the deployment script
./deploy.sh
```

#### **For Windows:**
```batch
# Run the deployment script
deploy_windows.bat
```

### **Method 2: Manual Deployment**

#### **Step 1: Environment Setup**
```bash
# Create virtual environment (recommended)
python -m venv actmon_env
source actmon_env/bin/activate  # Linux/macOS
# OR
actmon_env\Scripts\activate  # Windows

# Install dependencies
pip install -r requirements.txt
```

#### **Step 2: Database Setup**
```bash
# Run migrations
python manage.py makemigrations
python manage.py migrate

# Create superuser
python manage.py createsuperuser
```

#### **Step 3: Static Files**
```bash
# Collect static files for production
python manage.py collectstatic --noinput
```

#### **Step 4: ML System Setup**
```bash
# Clean and setup ML system
python manage.py clear_ml_cache
python manage.py clean_duplicate_queries
python manage.py fix_ml_compatibility
python manage.py auto_retrain_ml
```

#### **Step 5: Security Check**
```bash
# Run Django security checks
python manage.py check --deploy
```

## ⚙️ **Production Configuration**

### **Environment Variables (.env file)**
```env
# Core Django Settings
DEBUG=False
SECRET_KEY=your-very-secure-secret-key-here
ALLOWED_HOSTS=your-domain.com,www.your-domain.com,localhost,127.0.0.1

# Database Configuration
DATABASE_URL=postgresql://username:password@localhost:5432/actmon_db
# OR for SQLite (not recommended for production)
# DATABASE_URL=sqlite:///db.sqlite3

# Security Settings (HTTPS only)
SECURE_SSL_REDIRECT=True
SECURE_HSTS_SECONDS=31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS=True
SECURE_CONTENT_TYPE_NOSNIFF=True
SECURE_BROWSER_XSS_FILTER=True
SECURE_FRAME_DENY=True

# Email Configuration (for alerts)
EMAIL_HOST=smtp.your-provider.com
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_HOST_USER=your-email@domain.com
EMAIL_HOST_PASSWORD=your-email-password

# Logging
LOG_LEVEL=INFO
LOG_FILE=/var/log/actmon/actmon.log
```

## 🔄 **Automated Monitoring Setup**

### **Linux/macOS Cron Jobs**
```bash
# Edit crontab
crontab -e

# Add these lines:
# Auto-retrain ML models daily at 2 AM
0 2 * * * cd /path/to/actmon && python manage.py auto_retrain_ml >> /var/log/actmon/cron.log 2>&1

# Collect metrics every 5 minutes
*/5 * * * * cd /path/to/actmon && python manage.py collect_metrics >> /var/log/actmon/metrics.log 2>&1

# Clean old data weekly on Sunday at 3 AM
0 3 * * 0 cd /path/to/actmon && python manage.py cleanup_old_data >> /var/log/actmon/cleanup.log 2>&1
```

### **Windows Scheduled Tasks**
```batch
# Run as Administrator
setup_tasks.bat

# Or manually create tasks:
schtasks /create /tn "ActMon ML Retrain" /tr "C:\path\to\actmon\run_ml_retrain.bat" /sc daily /st 02:00
schtasks /create /tn "ActMon Metrics Collection" /tr "C:\path\to\actmon\run_metrics_collection.bat" /sc minute /mo 5
```

## 🐧 **Linux Production Setup (systemd)**

### **1. Create systemd Service**
```bash
# The deployment script creates this automatically
sudo systemctl enable actmon
sudo systemctl start actmon
sudo systemctl status actmon
```

### **2. Nginx Configuration**
```nginx
server {
    listen 80;
    server_name your-domain.com;
    
    location /static/ {
        alias /path/to/actmon/static/;
    }
    
    location /media/ {
        alias /path/to/actmon/media/;
    }
    
    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

## 🪟 **Windows Production Setup (IIS)**

### **1. Install Required Components**
- IIS with CGI/FastCGI
- Python 3.8+
- wfastcgi module: `pip install wfastcgi`

### **2. Configure IIS**
```xml
<!-- web.config -->
<?xml version="1.0" encoding="UTF-8"?>
<configuration>
    <system.webServer>
        <handlers>
            <add name="Python FastCGI" 
                 path="*" 
                 verb="*" 
                 modules="FastCgiModule" 
                 scriptProcessor="C:\path\to\python.exe|C:\path\to\actmon\wfastcgi.py" 
                 resourceType="Unspecified" />
        </handlers>
    </system.webServer>
</configuration>
```

## 🔒 **Security Considerations**

### **Essential Security Steps**
1. **Change SECRET_KEY**: Generate a new secret key for production
2. **Set DEBUG=False**: Never run with DEBUG=True in production
3. **Configure ALLOWED_HOSTS**: Restrict to your domain(s)
4. **Enable HTTPS**: Use SSL certificates (Let's Encrypt recommended)
5. **Database Security**: Use strong passwords, restrict access
6. **Firewall Rules**: Only allow necessary ports (80, 443, SSH)
7. **Regular Updates**: Keep Python, Django, and dependencies updated

### **SQL Server Connection Security**
1. **Use SQL Server Authentication**: Create dedicated monitoring user
2. **Minimal Permissions**: Grant only `db_datareader` and necessary view permissions
3. **Network Security**: Use VPN or private networks when possible
4. **Connection Encryption**: Enable SSL for SQL Server connections

## 📊 **Post-Deployment Verification**

### **1. Test Basic Functionality**
```bash
# Check system status
python manage.py check

# Test database connection
python manage.py dbshell

# Verify ML system
python manage.py auto_retrain_ml
```

### **2. Test Web Interface**
- Visit: `http://your-domain/admin/` (Admin panel)
- Visit: `http://your-domain/` (Main dashboard)
- Visit: `http://your-domain/database/` (Database monitoring)

### **3. Add SQL Server Connections**
1. Go to Admin Panel → Database Servers → Add Database Server
2. Fill in connection details
3. Test connection
4. Start collecting metrics

### **4. Verify ML Features**
1. Go to Database Monitoring → SQL Server Detail
2. Click "ML Dashboard"
3. Check forecasting and anomaly detection
4. Verify real-time drill-down functionality

## 🚨 **Troubleshooting Common Issues**

### **ML Feature Mismatch Errors**
```bash
# If you see "Feature mismatch" errors:
python manage.py clear_ml_cache
python manage.py fix_ml_compatibility
```

### **Database Connection Issues**
1. Check SQL Server is running and accessible
2. Verify username/password
3. Ensure SQL Server authentication is enabled
4. Check network connectivity and firewall

### **Permission Errors**
```bash
# Fix file permissions (Linux)
chmod -R 755 static/
chmod -R 755 media/
chmod -R 755 ml_models/

# Fix ownership (Linux)
chown -R www-data:www-data /path/to/actmon/
```

## 📝 **Maintenance Tasks**

### **Daily**
- Monitor application logs
- Check system resources
- Verify automated metric collection

### **Weekly**
- Review ML model performance
- Clean old log files
- Check disk space usage

### **Monthly**
- Update dependencies (test first!)
- Review security settings
- Backup database

## 🆘 **Support and Monitoring**

### **Log Locations**
- **Application logs**: `/var/log/actmon/` (Linux) or `logs/` (Windows)
- **ML training logs**: `ml_models/logs/`
- **Django logs**: Check Django `LOGGING` configuration

### **Key Metrics to Monitor**
- Application response time
- Memory usage (especially for ML features)
- Disk space (models and logs can grow)
- Database connection health
- ML model accuracy and performance

---

## ✅ **Quick Start Summary**

1. **Clone and setup**: Get the code and install dependencies
2. **Run cleanup**: `python manage.py clear_ml_cache`
3. **Deploy**: Run `deploy.sh` (Linux) or `deploy_windows.bat` (Windows)
4. **Configure**: Edit `.env` file with your settings
5. **Start service**: Use systemd (Linux) or Task Scheduler (Windows)
6. **Add servers**: Configure SQL Server connections via admin panel
7. **Verify**: Test all functionality including ML features

🎉 **You're ready to monitor your SQL Server infrastructure with ActMon!** 