#!/bin/bash

echo "Installing ERP Monitor Agent for Linux..."

# Check if Python is installed
if ! command -v python3 &> /dev/null; then
    echo "ERROR: Python 3 is not installed"
    echo "Please install Python 3.7+ using your package manager"
    echo "Ubuntu/Debian: sudo apt update && sudo apt install python3 python3-pip"
    echo "CentOS/RHEL: sudo yum install python3 python3-pip"
    exit 1
fi

# Check if pip is installed
if ! command -v pip3 &> /dev/null; then
    echo "ERROR: pip3 is not installed"
    echo "Please install pip3 using your package manager"
    exit 1
fi

# Install requirements
echo "Installing Python packages..."
pip3 install -r requirements.txt

# Create directories
echo "Creating directories..."
sudo mkdir -p /etc/erp-monitor
sudo mkdir -p /var/log/erp-monitor
sudo mkdir -p /var/run

# Create user if doesn't exist
if ! id "erp-monitor" &>/dev/null; then
    echo "Creating erp-monitor user..."
    sudo useradd -r -s /bin/false erp-monitor
fi

# Set permissions
sudo chown erp-monitor:erp-monitor /var/log/erp-monitor

# Copy configuration file
if [ ! -f "/etc/erp-monitor/config.ini" ]; then
    echo "Creating configuration file..."
    sudo cp erp_monitor_config.ini.example /etc/erp-monitor/config.ini
    echo
    echo "IMPORTANT: Please edit /etc/erp-monitor/config.ini with your configuration"
    echo "before running the agent."
    echo
fi

# Copy the agent script to system location
echo "Installing agent script..."
sudo cp erp_monitor_linux.py /usr/local/bin/
sudo chmod +x /usr/local/bin/erp_monitor_linux.py

echo
echo "Installation completed!"
echo
echo "To configure the agent:"
echo "1. Edit /etc/erp-monitor/config.ini with your server URL and location ID"
echo "2. Run: sudo /usr/local/bin/erp_monitor_linux.py"
echo
echo "To install as system service:"
echo "1. Run: sudo /usr/local/bin/erp_monitor_linux.py --install-service"
echo "2. Start the service: sudo systemctl start erp-monitor"
echo "3. Enable auto-start: sudo systemctl enable erp-monitor"
echo 