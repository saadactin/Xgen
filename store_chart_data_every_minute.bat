@echo off
echo Starting Chart Data Storage Service...
echo This will store chart data every minute for all active servers.
echo Press Ctrl+C to stop.
echo.

:loop
echo [%date% %time%] Storing chart data for all servers...
python manage.py store_chart_data
echo [%date% %time%] Chart data storage completed. Waiting 60 seconds...
echo.
timeout /t 60 /nobreak > nul
goto loop 