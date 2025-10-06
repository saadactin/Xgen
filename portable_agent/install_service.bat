@echo off
echo Installing ERP Monitor Agent as Windows Service...
echo.

REM Check for admin rights
net session >nul 2>&1
if %errorLevel% neq 0 (
    echo [ERROR] This script requires Administrator privileges!
    echo Right-click and select "Run as Administrator"
    pause
    exit /b 1
)

cd /d "%~dp0"

REM Create service directory
if not exist "C:\Program Files\ERPMonitor" mkdir "C:\Program Files\ERPMonitor"

REM Copy files
xcopy /E /I /Y . "C:\Program Files\ERPMonitor\"

REM Create Windows service using NSSM (if available) or SC
sc create "ERPMonitorAgent" binPath= "C:\Program Files\ERPMonitor\start_agent.bat" DisplayName= "ERP Monitor Agent" start= auto
sc description "ERPMonitorAgent" "Monitors ERP URLs and reports performance metrics"

echo.
echo [SUCCESS] Service installed successfully!
echo To start: sc start ERPMonitorAgent
echo To stop:  sc stop ERPMonitorAgent
echo.
pause
