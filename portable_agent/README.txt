# ERP Monitor Agent - Portable Windows Package

## What's This?
A self-contained ERP monitoring agent that works on ANY Windows machine
without requiring Python installation.

## Files Included:
- python.exe + python311.dll    - Embedded Python runtime
- erp_monitor.py                 - The monitoring agent
- erp_monitor_config.ini         - Configuration file
- start_agent.bat               - Start the agent
- install_service.bat           - Install as Windows service (run as Admin)
- configure.bat                 - Edit configuration

## Quick Start:

1. **Configure the agent**:
   - Double-click `configure.bat`
   - Update server URL: http://10.240.88.12:8000
   - Save and close

2. **Run the agent**:
   - Double-click `start_agent.bat`
   - Agent will start monitoring and appear in your dashboard

3. **Install as service** (optional):
   - Right-click `install_service.bat` → "Run as Administrator"
   - Service will start automatically on Windows boot

## Configuration:

Edit `erp_monitor_config.ini`:

```ini
[server]
url = http://10.240.88.12:8000
api_key = 
verify_ssl = false

[location]
auto_detect = true
# Location ID will be auto-generated

[monitoring]
check_interval_seconds = 60
timeout_seconds = 30
heartbeat_interval_seconds = 300
```

## System Requirements:
- Windows 7/10/11 (64-bit)
- Network access to monitoring server
- ~50MB disk space

## Troubleshooting:
- Logs are saved to: erp_monitor.log
- Check Windows Event Viewer for service issues
- Ensure firewall allows outbound connections to monitoring server

## Deployment:
1. Copy this entire folder to target Windows machines
2. Run configure.bat on each machine
3. Run start_agent.bat or install_service.bat

No Python installation required! 🎉
