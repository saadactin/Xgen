@echo off
echo Starting ActMon Monitoring Service...
echo.

REM Change to the project directory
cd /d "%~dp0"

REM Start the monitoring service in daemon mode
echo Starting monitoring service in daemon mode...
python manage.py start_monitoring_automatically --daemon --interval 5

echo.
echo Monitoring service started successfully!
echo Press any key to exit...
pause > nul 