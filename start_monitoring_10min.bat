@echo off
echo Starting ActMon Continuous Monitoring with SQL Stats Collection every 10 minutes...
echo.
echo This will:
echo - Monitor server status every 10 minutes
echo - Collect SQL statement stats every 10 minutes
echo - Run continuously until stopped
echo.
echo Press Ctrl+C to stop monitoring
echo.

cd /d "%~dp0"
python manage.py run_continuous_monitoring --interval 10 --sql-stats-interval 10

pause 