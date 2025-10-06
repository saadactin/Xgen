@echo off
echo Starting ActMon Auto Collection Service...
echo This will collect metrics every 10 minutes
echo Press Ctrl+C to stop
echo.

cd /d "%~dp0"
python manage.py run_auto_collection

pause 