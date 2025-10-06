@echo off
echo Setting up ActMon Database Metrics Collection...
echo.

REM Navigate to ActMon directory
cd /d "E:\Ai Tool\ActMon"

REM Run metrics collection
echo [%date% %time%] Collecting database metrics...
python manage.py collect_metrics --verbose

echo [%date% %time%] Metrics collection completed. 