@echo off
title ERP Monitor Agent
echo Starting ERP Monitor Agent...
echo.

cd /d "%~dp0"
python.exe erp_monitor.py

if errorlevel 1 (
    echo.
    echo [ERROR] Agent failed to start!
    echo Check the log file for details.
    pause
) else (
    echo.
    echo [SUCCESS] Agent stopped normally.
)
