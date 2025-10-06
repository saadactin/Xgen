@echo off
echo Installing ERP Monitor Agent for Windows...

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH
    echo Please install Python 3.7+ from https://python.org
    pause
    exit /b 1
)

REM Install requirements
echo Installing Python packages...
pip install -r requirements.txt

REM Copy configuration file
if not exist "erp_monitor_config.ini" (
    echo Creating configuration file...
    copy "erp_monitor_config.ini.example" "erp_monitor_config.ini"
    echo.
    echo IMPORTANT: Please edit erp_monitor_config.ini with your configuration
    echo before running the agent.
    echo.
)

REM Create log directory
if not exist "logs" mkdir logs

echo.
echo Installation completed!
echo.
echo To configure the agent:
echo 1. Edit erp_monitor_config.ini with your server URL and location ID
echo 2. Run: python erp_monitor_windows.py
echo.
echo To install as Windows service:
echo 1. Run as administrator: python erp_monitor_windows.py --install-service
echo 2. Use Services.msc to start the service
echo.
pause 