@echo off
echo Starting SQL Program Stats Collection (every 10 minutes)...
echo.
echo This will collect program CPU time data from all active SQL Server instances
echo every 10 minutes and store it in the database for the Program tab charts.
echo.
echo Press Ctrl+C to stop the collection.
echo.

python start_program_stats_collection.py

pause 