@echo off
echo Starting ActMon Connection Data Collection every 10 minutes...
echo.
echo This will:
echo - Collect connection data every 10 minutes
echo - Store data in IST timezone format
echo - Display historical data in Connection tab
echo - Run continuously until stopped
echo.
echo Press Ctrl+C to stop collection
echo.

cd /d "%~dp0"
python manage.py start_connection_collection

pause 