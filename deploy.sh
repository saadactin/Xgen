#!/bin/bash

# ============================================================
# ActMon Database Monitoring System - Production Deployment
# ============================================================

echo "🚀 Starting ActMon Deployment..."
echo "=================================="

# Exit on any error
set -e

# Color codes for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Function to print colored output
print_status() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

print_step() {
    echo -e "\n${BLUE}[STEP]${NC} $1"
}

# Check if Python is available
print_step "Checking Python environment"
if ! command -v python &> /dev/null; then
    if ! command -v python3 &> /dev/null; then
        print_error "Python is not installed or not in PATH"
        exit 1
    else
        PYTHON_CMD="python3"
    fi
else
    PYTHON_CMD="python"
fi

print_status "Using Python command: $PYTHON_CMD"

# Check if we're in a virtual environment
if [[ "$VIRTUAL_ENV" != "" ]]; then
    print_status "Virtual environment detected: $VIRTUAL_ENV"
else
    print_warning "No virtual environment detected. Consider using one for production."
fi

# 1. Install/Update Dependencies
print_step "Installing/Updating Dependencies"
if [ -f "requirements.txt" ]; then
    pip install -r requirements.txt --upgrade
    print_status "Dependencies updated successfully"
else
    print_warning "requirements.txt not found. Make sure all dependencies are installed."
fi

# 2. Database Migrations
print_step "Running Database Migrations"
$PYTHON_CMD manage.py makemigrations
$PYTHON_CMD manage.py migrate
print_status "Database migrations completed"

# 3. Collect Static Files
print_step "Collecting Static Files"
$PYTHON_CMD manage.py collectstatic --noinput
print_status "Static files collected"

# 4. Clean ML Models and Cache
print_step "Cleaning ML Models and Cache"
$PYTHON_CMD manage.py clear_ml_cache
print_status "ML cache cleared and fresh models trained"

# 5. Clean Duplicate Database Queries
print_step "Cleaning Duplicate Database Queries"
$PYTHON_CMD manage.py clean_duplicate_queries
print_status "Duplicate queries cleaned"

# 6. Verify ML Compatibility
print_step "Verifying ML Model Compatibility"
$PYTHON_CMD manage.py fix_ml_compatibility
print_status "ML compatibility verified"

# 7. Test Auto ML Training
print_step "Testing Auto ML Training"
$PYTHON_CMD manage.py auto_retrain_ml
print_status "Auto ML training tested successfully"

# 8. Create Superuser (if needed)
print_step "Creating Superuser (if needed)"
echo "Do you want to create a superuser? (y/N)"
read -r create_superuser
if [[ $create_superuser =~ ^[Yy]$ ]]; then
    $PYTHON_CMD manage.py createsuperuser
    print_status "Superuser created"
else
    print_status "Skipping superuser creation"
fi

# 9. Set up directory permissions
print_step "Setting up Directory Permissions"
chmod -R 755 static/
chmod -R 755 media/ 2>/dev/null || print_warning "Media directory not found, creating it"
mkdir -p media/
chmod -R 755 media/
chmod -R 755 ml_models/
print_status "Directory permissions set"

# 10. Environment-specific configuration
print_step "Environment Configuration"
if [ ! -f ".env" ]; then
    print_warning ".env file not found. Creating template..."
    cat > .env << EOF
# ActMon Production Environment Configuration
DEBUG=False
SECRET_KEY=your-secret-key-here
ALLOWED_HOSTS=your-domain.com,www.your-domain.com,localhost,127.0.0.1

# Database Configuration
DATABASE_URL=postgresql://username:password@localhost:5432/actmon_db

# Security Settings
SECURE_SSL_REDIRECT=True
SECURE_HSTS_SECONDS=31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS=True
SECURE_CONTENT_TYPE_NOSNIFF=True
SECURE_BROWSER_XSS_FILTER=True

# Email Configuration (for alerts)
EMAIL_HOST=smtp.your-provider.com
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_HOST_USER=your-email@domain.com
EMAIL_HOST_PASSWORD=your-email-password

# Logging
LOG_LEVEL=INFO
LOG_FILE=/var/log/actmon/actmon.log
EOF
    print_warning "Please edit .env file with your production settings"
else
    print_status ".env file exists"
fi

# 11. Create systemd service file (Linux)
print_step "Creating Systemd Service File"
if [[ "$OSTYPE" == "linux-gnu"* ]]; then
    CURRENT_USER=$(whoami)
    CURRENT_DIR=$(pwd)
    
    sudo tee /etc/systemd/system/actmon.service > /dev/null << EOF
[Unit]
Description=ActMon Database Monitoring System
After=network.target

[Service]
Type=exec
User=$CURRENT_USER
Group=$CURRENT_USER
WorkingDirectory=$CURRENT_DIR
Environment=PATH=$CURRENT_DIR/venv/bin
ExecStart=$CURRENT_DIR/venv/bin/python manage.py runserver 0.0.0.0:8000
ExecReload=/bin/kill -s HUP \$MAINPID
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
EOF

    print_status "Systemd service file created at /etc/systemd/system/actmon.service"
    
    # Create log directory
    sudo mkdir -p /var/log/actmon
    sudo chown $CURRENT_USER:$CURRENT_USER /var/log/actmon
    
    print_status "Log directory created at /var/log/actmon"
else
    print_warning "Not on Linux. Skipping systemd service creation."
fi

# 12. Create monitoring cron jobs
print_step "Setting up Monitoring Cron Jobs"
CRON_FILE="/tmp/actmon_cron"
cat > $CRON_FILE << EOF
# ActMon Monitoring Cron Jobs
# Auto-retrain ML models daily at 2 AM
0 2 * * * cd $CURRENT_DIR && $PYTHON_CMD manage.py auto_retrain_ml >> /var/log/actmon/cron.log 2>&1

# Collect metrics every 5 minutes
*/5 * * * * cd $CURRENT_DIR && $PYTHON_CMD manage.py collect_metrics >> /var/log/actmon/metrics.log 2>&1

# Clean old data weekly on Sunday at 3 AM
0 3 * * 0 cd $CURRENT_DIR && $PYTHON_CMD manage.py cleanup_old_data >> /var/log/actmon/cleanup.log 2>&1
EOF

print_status "Cron jobs template created. To install, run:"
print_status "crontab $CRON_FILE"

# 13. Security checks
print_step "Running Security Checks"
$PYTHON_CMD manage.py check --deploy
print_status "Security checks completed"

# 14. Final verification
print_step "Final System Verification"
echo "Testing management commands..."
$PYTHON_CMD manage.py check
print_status "System check passed"

echo ""
echo "🎉 ActMon Deployment Completed Successfully!"
echo "==========================================="
echo ""
echo "📋 Next Steps:"
echo "1. Edit .env file with your production settings"
echo "2. Configure your web server (nginx/apache) to serve the application"
echo "3. Install cron jobs: crontab $CRON_FILE"
if [[ "$OSTYPE" == "linux-gnu"* ]]; then
    echo "4. Start the service: sudo systemctl enable actmon && sudo systemctl start actmon"
fi
echo "5. Configure your SQL Server connections in the admin panel"
echo "6. Test the monitoring functionality"
echo ""
echo "📖 Important URLs:"
echo "- Admin Panel: http://your-domain/admin/"
echo "- Main Dashboard: http://your-domain/"
echo "- Database Monitoring: http://your-domain/database/"
echo ""
echo "🔐 Security Notes:"
echo "- Change the SECRET_KEY in .env"
echo "- Set up SSL certificates"
echo "- Configure firewall rules"
echo "- Set up database backups"
echo ""
print_status "Deployment completed successfully! 🚀" 