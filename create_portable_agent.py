#!/usr/bin/env python3
"""
Create a portable Windows agent package with embedded Python
This creates a self-contained directory that can run on any Windows machine
"""
import os
import sys
import urllib.request
import zipfile
import shutil
import subprocess

PYTHON_EMBED_URL = "https://www.python.org/ftp/python/3.11.8/python-3.11.8-embed-amd64.zip"
PORTABLE_DIR = "portable_agent"

def download_embedded_python():
    """Download and extract embedded Python"""
    print("📥 Downloading embedded Python...")
    
    if not os.path.exists(PORTABLE_DIR):
        os.makedirs(PORTABLE_DIR)
    
    python_zip = os.path.join(PORTABLE_DIR, "python-embed.zip")
    
    try:
        urllib.request.urlretrieve(PYTHON_EMBED_URL, python_zip)
        print("✅ Downloaded embedded Python")
        
        # Extract Python
        with zipfile.ZipFile(python_zip, 'r') as zip_ref:
            zip_ref.extractall(PORTABLE_DIR)
        
        # Remove zip file
        os.remove(python_zip)
        print("✅ Extracted embedded Python")
        return True
        
    except Exception as e:
        print(f"❌ Failed to download Python: {e}")
        return False

def create_get_pip():
    """Create get-pip script for embedded Python"""
    pth_file = os.path.join(PORTABLE_DIR, "python311._pth")
    
    # Enable site-packages
    with open(pth_file, 'a') as f:
        f.write("\nimport site\n")
    
    print("✅ Enabled site-packages for embedded Python")

def install_dependencies():
    """Install required Python packages"""
    print("📦 Installing dependencies...")
    
    python_exe = os.path.join(PORTABLE_DIR, "python.exe")
    
    # Download get-pip.py
    get_pip_url = "https://bootstrap.pypa.io/get-pip.py"
    get_pip_path = os.path.join(PORTABLE_DIR, "get-pip.py")
    
    try:
        urllib.request.urlretrieve(get_pip_url, get_pip_path)
        
        # Install pip
        subprocess.check_call([python_exe, get_pip_path, "--no-warn-script-location"])
        
        # Install required packages
        packages = ["requests", "schedule", "configparser"]
        for package in packages:
            subprocess.check_call([python_exe, "-m", "pip", "install", package, "--no-warn-script-location"])
        
        # Clean up
        os.remove(get_pip_path)
        
        print("✅ Installed all dependencies")
        return True
        
    except Exception as e:
        print(f"❌ Failed to install dependencies: {e}")
        return False

def copy_agent_files():
    """Copy the monitoring agent files"""
    print("📁 Copying agent files...")
    
    # Copy the Python agent
    src_agent = "agents/windows/erp_monitor_windows.py"
    dst_agent = os.path.join(PORTABLE_DIR, "erp_monitor.py")
    
    if os.path.exists(src_agent):
        shutil.copy2(src_agent, dst_agent)
        print("✅ Copied agent script")
    else:
        print("❌ Agent script not found")
        return False
    
    # Copy config file
    src_config = "agents/windows/erp_monitor_config.ini"
    dst_config = os.path.join(PORTABLE_DIR, "erp_monitor_config.ini")
    
    if os.path.exists(src_config):
        shutil.copy2(src_config, dst_config)
        print("✅ Copied config file")
    else:
        print("⚠️  Config file not found, will create default")
    
    return True

def create_batch_scripts():
    """Create Windows batch scripts for easy operation"""
    
    # Start agent script
    start_script = """@echo off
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
"""
    
    with open(os.path.join(PORTABLE_DIR, "start_agent.bat"), "w", encoding='utf-8') as f:
        f.write(start_script)
    
    # Install as service script
    service_script = """@echo off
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
if not exist "C:\\Program Files\\ERPMonitor" mkdir "C:\\Program Files\\ERPMonitor"

REM Copy files
xcopy /E /I /Y . "C:\\Program Files\\ERPMonitor\\"

REM Create Windows service using NSSM (if available) or SC
sc create "ERPMonitorAgent" binPath= "C:\\Program Files\\ERPMonitor\\start_agent.bat" DisplayName= "ERP Monitor Agent" start= auto
sc description "ERPMonitorAgent" "Monitors ERP URLs and reports performance metrics"

echo.
echo [SUCCESS] Service installed successfully!
echo To start: sc start ERPMonitorAgent
echo To stop:  sc stop ERPMonitorAgent
echo.
pause
"""
    
    with open(os.path.join(PORTABLE_DIR, "install_service.bat"), "w", encoding='utf-8') as f:
        f.write(service_script)
    
    # Configuration script
    config_script = """@echo off
echo Opening configuration file...
notepad.exe erp_monitor_config.ini
"""
    
    with open(os.path.join(PORTABLE_DIR, "configure.bat"), "w", encoding='utf-8') as f:
        f.write(config_script)
    
    print("✅ Created batch scripts")

def create_readme():
    """Create README file"""
    
    readme_content = """# ERP Monitor Agent - Portable Windows Package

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
"""
    
    with open(os.path.join(PORTABLE_DIR, "README.txt"), "w", encoding='utf-8') as f:
        f.write(readme_content)
    
    print("✅ Created README.txt")

def main():
    print("🏗️  Creating Portable Windows ERP Monitor Agent")
    print("=" * 55)
    
    # Clean existing directory
    if os.path.exists(PORTABLE_DIR):
        print(f"🧹 Cleaning existing {PORTABLE_DIR} directory...")
        shutil.rmtree(PORTABLE_DIR)
    
    # Download and setup embedded Python
    if not download_embedded_python():
        sys.exit(1)
    
    create_get_pip()
    
    if not install_dependencies():
        sys.exit(1)
    
    # Copy agent files
    if not copy_agent_files():
        sys.exit(1)
    
    # Create helper scripts
    create_batch_scripts()
    create_readme()
    
    print(f"\n🎉 Portable agent package created successfully!")
    print(f"📁 Package location: {PORTABLE_DIR}/")
    print(f"📦 Size: ~{get_folder_size(PORTABLE_DIR):.1f} MB")
    print("\n🚀 Deploy this folder to ANY Windows machine - no Python needed!")
    print("💡 Just run 'start_agent.bat' on the target machine!")

def get_folder_size(folder_path):
    """Get folder size in MB"""
    total_size = 0
    for dirpath, dirnames, filenames in os.walk(folder_path):
        for filename in filenames:
            filepath = os.path.join(dirpath, filename)
            total_size += os.path.getsize(filepath)
    return total_size / (1024 * 1024)

if __name__ == "__main__":
    main() 