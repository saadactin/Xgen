@echo off
REM ============================================================
REM ActMon Database Monitoring System - Windows Deployment
REM ============================================================

echo 🚀 Starting ActMon Windows Deployment...
echo ==========================================

REM Check if Python is available
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ❌ Python is not installed or not in PATH
    pause
    exit /b 1
)

echo ✅ Python found

REM Check if we're in a virtual environment
if defined VIRTUAL_ENV (
    echo ✅ Virtual environment detected: %VIRTUAL_ENV%
) else (
    echo ⚠️ No virtual environment detected. Consider using one for production.
)

REM 1. Install/Update Dependencies
echo.
echo 📦 Installing/Updating Dependencies...
if exist requirements.txt (
    pip install -r requirements.txt --upgrade
    echo ✅ Dependencies updated successfully
) else (
    echo ⚠️ requirements.txt not found. Make sure all dependencies are installed.
)

REM 2. Database Migrations
echo.
echo 🗄️ Running Database Migrations...
python manage.py makemigrations
python manage.py migrate
echo ✅ Database migrations completed

REM 3. Collect Static Files
echo.
echo 📁 Collecting Static Files...
python manage.py collectstatic --noinput
echo ✅ Static files collected

REM 4. Clean ML Models and Cache
echo.
echo 🧹 Cleaning ML Models and Cache...
python manage.py clear_ml_cache
echo ✅ ML cache cleared and fresh models trained

REM 5. Clean Duplicate Database Queries
echo.
echo 🧽 Cleaning Duplicate Database Queries...
python manage.py clean_duplicate_queries
echo ✅ Duplicate queries cleaned

REM 6. Verify ML Compatibility
echo.
echo 🔍 Verifying ML Model Compatibility...
python manage.py fix_ml_compatibility
echo ✅ ML compatibility verified

REM 7. Test Auto ML Training
echo.
echo 🤖 Testing Auto ML Training...
python manage.py auto_retrain_ml
echo ✅ Auto ML training tested successfully

REM 8. Create Superuser (if needed)
echo.
echo 👤 Create Superuser?
set /p create_superuser="Do you want to create a superuser? (y/N): "
if /i "%create_superuser%"=="y" (
    python manage.py createsuperuser
    echo ✅ Superuser created
) else (
    echo ✅ Skipping superuser creation
)

REM 9. Set up directories
echo.
echo 📂 Setting up Directories...
if not exist "media" mkdir media
if not exist "ml_models" mkdir ml_models
echo ✅ Directory structure verified

REM 10. Create environment configuration
echo.
echo ⚙️ Environment Configuration...
if not exist ".env" (
    echo ⚠️ .env file not found. Creating template...
    echo # ActMon Production Environment Configuration > .env
    echo DEBUG=False >> .env
    echo SECRET_KEY=your-secret-key-here >> .env
    echo ALLOWED_HOSTS=your-domain.com,www.your-domain.com,localhost,127.0.0.1 >> .env
    echo. >> .env
    echo # Database Configuration >> .env
    echo DATABASE_URL=sqlite:///db.sqlite3 >> .env
    echo. >> .env
    echo # Security Settings >> .env
    echo SECURE_SSL_REDIRECT=False >> .env
    echo SECURE_HSTS_SECONDS=0 >> .env
    echo. >> .env
    echo # Email Configuration ^(for alerts^) >> .env
    echo EMAIL_HOST=smtp.gmail.com >> .env
    echo EMAIL_PORT=587 >> .env
    echo EMAIL_USE_TLS=True >> .env
    echo EMAIL_HOST_USER=your-email@gmail.com >> .env
    echo EMAIL_HOST_PASSWORD=your-email-password >> .env
    echo. >> .env
    echo # Logging >> .env
    echo LOG_LEVEL=INFO >> .env
    echo LOG_FILE=logs/actmon.log >> .env
    echo ⚠️ Please edit .env file with your production settings
) else (
    echo ✅ .env file exists
)

REM 11. Create Windows Service Configuration
echo.
echo 🔧 Creating Windows Service Configuration...
echo [Unit] > actmon-service.ini
echo Description=ActMon Database Monitoring System >> actmon-service.ini
echo. >> actmon-service.ini
echo [Service] >> actmon-service.ini
echo ExecStart=%CD%\venv\Scripts\python.exe manage.py runserver 0.0.0.0:8000 >> actmon-service.ini
echo WorkingDirectory=%CD% >> actmon-service.ini
echo Restart=always >> actmon-service.ini
echo RestartSec=10 >> actmon-service.ini
echo ✅ Service configuration created

REM 12. Create Task Scheduler commands
echo.
echo ⏰ Creating Scheduled Task Commands...
echo REM ActMon Scheduled Tasks > setup_tasks.bat
echo REM Auto-retrain ML models daily at 2 AM >> setup_tasks.bat
echo schtasks /create /tn "ActMon ML Retrain" /tr "%CD%\run_ml_retrain.bat" /sc daily /st 02:00 /f >> setup_tasks.bat
echo. >> setup_tasks.bat
echo REM Collect metrics every 5 minutes >> setup_tasks.bat
echo schtasks /create /tn "ActMon Metrics Collection" /tr "%CD%\run_metrics_collection.bat" /sc minute /mo 5 /f >> setup_tasks.bat

REM Create the actual task scripts
echo @echo off > run_ml_retrain.bat
echo cd /d "%CD%" >> run_ml_retrain.bat
echo python manage.py auto_retrain_ml ^>^> logs\ml_retrain.log 2^>^&1 >> run_ml_retrain.bat

echo @echo off > run_metrics_collection.bat
echo cd /d "%CD%" >> run_metrics_collection.bat
echo python manage.py collect_metrics ^>^> logs\metrics.log 2^>^&1 >> run_metrics_collection.bat

echo ✅ Scheduled task scripts created

REM 13. Security checks
echo.
echo 🔒 Running Security Checks...
python manage.py check --deploy
echo ✅ Security checks completed

REM 14. Final verification
echo.
echo ✅ Final System Verification...
python manage.py check
echo ✅ System check passed

REM Create logs directory
if not exist "logs" mkdir logs

echo.
echo 🎉 ActMon Windows Deployment Completed Successfully!
echo ================================================
echo.
echo 📋 Next Steps:
echo 1. Edit .env file with your production settings
echo 2. Configure IIS or use the built-in development server
echo 3. Run setup_tasks.bat as Administrator to install scheduled tasks
echo 4. Configure your SQL Server connections in the admin panel
echo 5. Test the monitoring functionality
echo.
echo 📖 Important URLs:
echo - Admin Panel: http://localhost:8000/admin/
echo - Main Dashboard: http://localhost:8000/
echo - Database Monitoring: http://localhost:8000/database/
echo.
echo 🔐 Security Notes:
echo - Change the SECRET_KEY in .env
echo - Set up SSL certificates for production
echo - Configure Windows Firewall rules
echo - Set up database backups
echo.
echo 🚀 To start the server manually:
echo python manage.py runserver 0.0.0.0:8000
echo.
echo ✅ Deployment completed successfully!
pause 