# ERP Monitoring Agents

This directory contains monitoring agents for different operating systems that monitor ERP page performance and report data to the ActMon central server.

## Overview

The ERP monitoring system consists of:

1. **Monitoring Agents** - Deployed at different locations to monitor URLs
2. **Central API Server** - ActMon server that receives and processes performance data
3. **Dashboard** - Web interface to visualize performance and manage alerts

## Agent Features

- **Multi-location monitoring** - Deploy agents in different geographic locations
- **URL performance monitoring** - Monitor response times, status codes, and content validation
- **Baseline comparison** - Compare actual performance against defined baselines
- **Alert generation** - Automatic alerts when thresholds are exceeded
- **Heartbeat monitoring** - Track agent health and connectivity
- **Service installation** - Run as Windows service or Linux daemon

## Directory Structure

```
agents/
├── windows/
│   ├── erp_monitor_windows.py      # Windows monitoring agent
│   ├── requirements.txt            # Python dependencies
│   ├── install.bat                 # Windows installation script
│   └── erp_monitor_config.ini.example
└── linux/
    ├── erp_monitor_linux.py        # Linux monitoring agent
    ├── requirements.txt            # Python dependencies
    ├── install.sh                  # Linux installation script
    └── erp_monitor_config.ini.example
```

## Windows Installation

### Prerequisites
- Windows 10/11 or Windows Server 2016+
- Python 3.7 or higher
- Network access to ActMon server

### Quick Installation
1. Download the `windows/` folder to your Windows machine
2. Run `install.bat` as Administrator
3. Edit `erp_monitor_config.ini` with your configuration
4. Run the agent: `python erp_monitor_windows.py`

### Service Installation
```batch
# Install as Windows service (run as Administrator)
python erp_monitor_windows.py --install-service

# Start the service
net start ERPMonitorAgent

# Or use Services.msc GUI
```

### Configuration
Edit `erp_monitor_config.ini`:

```ini
[server]
url = http://your-actmon-server:8000
api_key = your-api-key-if-needed

[location]
id = your-location-uuid-from-actmon
name = Mumbai Office
city = Mumbai
country = India
latitude = 19.0760
longitude = 72.8777

[monitoring]
check_interval_seconds = 60
timeout_seconds = 30
heartbeat_interval_seconds = 300
```

## Linux Installation

### Prerequisites
- Linux distribution (Ubuntu 18.04+, CentOS 7+, etc.)
- Python 3.7 or higher
- sudo access
- Network access to ActMon server

### Quick Installation
```bash
# Download and extract the agent files
cd linux/
chmod +x install.sh
sudo ./install.sh

# Edit configuration
sudo nano /etc/erp-monitor/config.ini

# Run the agent
sudo /usr/local/bin/erp_monitor_linux.py
```

### Service Installation
```bash
# Install as systemd service
sudo /usr/local/bin/erp_monitor_linux.py --install-service

# Start and enable the service
sudo systemctl start erp-monitor
sudo systemctl enable erp-monitor

# Check status
sudo systemctl status erp-monitor

# View logs
sudo journalctl -u erp-monitor -f
```

## Configuration Guide

### 1. Server Configuration
- **url**: Full URL to your ActMon server (e.g., `http://actmon.yourcompany.com:8000`)
- **api_key**: Optional API key for authentication
- **verify_ssl**: Set to `false` if using self-signed certificates

### 2. Location Configuration
Before running the agent, you need to create a location in the ActMon dashboard:

1. Go to ActMon Dashboard → ERP Monitoring → Locations
2. Create a new location with name, city, country, and coordinates
3. Copy the generated UUID to the agent configuration

### 3. Monitoring Configuration
- **check_interval_seconds**: How often to check URLs (default: 60 seconds)
- **timeout_seconds**: Request timeout (default: 30 seconds)
- **heartbeat_interval_seconds**: How often to send heartbeat (default: 300 seconds)

## Usage Examples

### Running as Console Application
```bash
# Windows
python erp_monitor_windows.py

# Linux
python3 erp_monitor_linux.py
```

### Running as Service
```bash
# Windows (as Administrator)
python erp_monitor_windows.py install
net start ERPMonitorAgent

# Linux
sudo systemctl start erp-monitor
```

### Viewing Logs
```bash
# Windows
type erp_monitor.log

# Linux
sudo tail -f /var/log/erp-monitor/erp_monitor.log
# or
sudo journalctl -u erp-monitor -f
```

## Monitoring Targets

The agents automatically fetch monitoring targets from the ActMon server. To add targets:

1. Go to ActMon Dashboard → ERP Monitoring → Targets
2. Add new URL targets with:
   - Name and description
   - URL to monitor
   - HTTP method (GET, POST, etc.)
   - Expected status code
   - Content validation pattern (optional)
   - Authentication headers (if needed)

## Performance Metrics

The agents collect the following metrics for each URL:

- **Response time** (total, DNS lookup, connection, SSL handshake, etc.)
- **HTTP status code**
- **Response size**
- **Content type**
- **Error messages**
- **Timeout detection**

## Baseline Management

Baselines define expected performance for each URL at each location:

1. Go to ActMon Dashboard → ERP Monitoring → Baselines
2. Set baseline response time for each URL/location combination
3. Define warning and critical thresholds
4. Enable auto-updating baselines

## Troubleshooting

### Agent Not Connecting
1. Check network connectivity to ActMon server
2. Verify server URL in configuration
3. Check firewall settings
4. Test URL manually: `curl http://your-actmon-server:8000/database_monitoring/api/erp/heartbeat/`

### No Targets Found
1. Ensure location ID is correct in configuration
2. Check that targets are created in ActMon dashboard
3. Verify targets are marked as active

### High Resource Usage
1. Increase check_interval_seconds
2. Reduce number of concurrent targets
3. Increase timeout_seconds if needed

### Permission Issues (Linux)
```bash
# Fix log directory permissions
sudo chown -R erp-monitor:erp-monitor /var/log/erp-monitor

# Fix configuration file permissions
sudo chmod 644 /etc/erp-monitor/config.ini
```

## API Endpoints

The agents communicate with these ActMon endpoints:

- `POST /database_monitoring/api/erp/heartbeat/` - Send heartbeat
- `POST /database_monitoring/api/erp/performance/` - Submit performance data
- `GET /database_monitoring/api/erp/targets/` - Fetch monitoring targets

## Security Considerations

1. **Network Security**: Use HTTPS for production deployments
2. **Authentication**: Use API keys for additional security
3. **Firewall**: Allow outbound HTTPS/HTTP to ActMon server
4. **User Permissions**: Run agents with minimal required permissions
5. **Configuration**: Protect configuration files from unauthorized access

## Support

For issues and questions:

1. Check the logs for error messages
2. Verify configuration settings
3. Test network connectivity
4. Review ActMon server logs
5. Contact your system administrator

## Version History

- **1.0.0** - Initial release with basic URL monitoring
  - Multi-platform support (Windows, Linux)
  - Service/daemon installation
  - Baseline comparison
  - Alert generation
  - Heartbeat monitoring 