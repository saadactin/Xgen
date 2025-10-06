#!/usr/bin/env python3
"""
Build script to create a standalone Windows executable for the ERP monitoring agent
This allows deployment on Windows machines without Python installed
"""
import os
import sys
import subprocess
import shutil

def install_pyinstaller():
    """Install PyInstaller if not already installed"""
    try:
        import PyInstaller
        print("✅ PyInstaller already installed")
        return True
    except ImportError:
        print("📦 Installing PyInstaller...")
        try:
            subprocess.check_call([sys.executable, "-m", "pip", "install", "pyinstaller"])
            print("✅ PyInstaller installed successfully")
            return True
        except subprocess.CalledProcessError as e:
            print(f"❌ Failed to install PyInstaller: {e}")
            return False

def build_executable():
    """Build the Windows executable"""
    
    # Ensure we're in the correct directory
    script_dir = os.path.dirname(os.path.abspath(__file__))
    os.chdir(script_dir)
    
    agent_script = "agents/windows/erp_monitor_windows.py"
    
    if not os.path.exists(agent_script):
        print(f"❌ Agent script not found: {agent_script}")
        return False
    
    print(f"🔨 Building executable from {agent_script}...")
    
    # PyInstaller command
    cmd = [
        "pyinstaller",
        "--onefile",                    # Create single executable
        "--noconsole",                  # No console window (runs in background)
        "--name", "ERPMonitorAgent",    # Executable name
        "--icon", "agents/windows/icon.ico" if os.path.exists("agents/windows/icon.ico") else None,
        "--add-data", "agents/windows/erp_monitor_config.ini.example;.",  # Include config template
        "--hidden-import", "requests",
        "--hidden-import", "configparser",
        "--hidden-import", "uuid",
        "--hidden-import", "schedule",
        "--distpath", "dist/windows",   # Output directory
        agent_script
    ]
    
    # Remove None values (when icon doesn't exist)
    cmd = [arg for arg in cmd if arg is not None]
    
    try:
        subprocess.check_call(cmd)
        print("✅ Executable built successfully!")
        
        # Copy config file to dist directory
        dist_dir = "dist/windows"
        if os.path.exists("agents/windows/erp_monitor_config.ini"):
            shutil.copy2("agents/windows/erp_monitor_config.ini", 
                        os.path.join(dist_dir, "erp_monitor_config.ini"))
            print("✅ Config file copied to distribution")
        
        print(f"\n📁 Executable location: {os.path.join(dist_dir, 'ERPMonitorAgent.exe')}")
        print("🚀 Ready for deployment to Windows machines without Python!")
        
        return True
        
    except subprocess.CalledProcessError as e:
        print(f"❌ Failed to build executable: {e}")
        return False

def create_installer_script():
    """Create a batch file for easy installation"""
    
    installer_content = """@echo off
echo Installing ERP Monitor Agent...

REM Create service directory
if not exist "C:\\Program Files\\ERPMonitor" mkdir "C:\\Program Files\\ERPMonitor"

REM Copy files
copy ERPMonitorAgent.exe "C:\\Program Files\\ERPMonitor\\"
copy erp_monitor_config.ini "C:\\Program Files\\ERPMonitor\\"

REM Install as Windows service (optional)
echo To install as Windows service, run:
echo sc create "ERPMonitorAgent" binPath= "C:\\Program Files\\ERPMonitor\\ERPMonitorAgent.exe"
echo sc start "ERPMonitorAgent"

echo.
echo Installation complete!
echo Configure settings in: C:\\Program Files\\ERPMonitor\\erp_monitor_config.ini
echo Then run: ERPMonitorAgent.exe
pause
"""
    
    with open("dist/windows/install.bat", "w") as f:
        f.write(installer_content)
    
    print("✅ Created install.bat for easy deployment")

def create_deployment_package():
    """Create a complete deployment package"""
    
    readme_content = """# ERP Monitor Agent - Windows Deployment Package

## What's Included:
- ERPMonitorAgent.exe - Standalone executable (no Python required)
- erp_monitor_config.ini - Configuration file
- install.bat - Installation script

## Installation Instructions:

1. **Extract this package** to any folder on the target Windows machine
2. **Edit configuration**: Open `erp_monitor_config.ini` and update:
   - Server URL: http://10.240.88.12:8000
   - Location settings as needed
3. **Run the agent**: Double-click `ERPMonitorAgent.exe`

## Alternative: Install as Windows Service

1. Run `install.bat` as Administrator
2. This will:
   - Copy files to Program Files
   - Optionally install as Windows service

## Configuration:

```ini
[server]
url = http://10.240.88.12:8000
api_key = 
verify_ssl = false

[location]
auto_detect = true
# ID will be auto-generated

[monitoring]
check_interval_seconds = 60
timeout_seconds = 30
heartbeat_interval_seconds = 300
```

## Troubleshooting:

- Agent logs are saved to: erp_monitor.log
- Check Windows Event Viewer for service issues
- Ensure network connectivity to server

## System Requirements:
- Windows 7/10/11 (64-bit)
- Network access to monitoring server
- No Python installation required!
"""
    
    with open("dist/windows/README.txt", "w") as f:
        f.write(readme_content)
    
    print("✅ Created README.txt with deployment instructions")

def main():
    print("🏗️  ERP Monitor Agent - Windows Executable Builder")
    print("=" * 55)
    
    # Install PyInstaller
    if not install_pyinstaller():
        sys.exit(1)
    
    # Build executable
    if not build_executable():
        sys.exit(1)
    
    # Create deployment files
    create_installer_script()
    create_deployment_package()
    
    print("\n🎉 Windows deployment package created successfully!")
    print("📦 Package location: dist/windows/")
    print("🚀 Deploy ERPMonitorAgent.exe to any Windows machine!")

if __name__ == "__main__":
    main() 