@echo off
echo Starting SQL Program Stats Collection Only (every 10 minutes)...
echo.
echo This will collect ONLY program CPU time data from all active SQL Server instances
echo every 10 minutes and store it in the database for the Program tab charts.
echo.
echo Press Ctrl+C to stop the collection.
echo.

python manage.py start_continuous_collections --program-stats-only

pause 