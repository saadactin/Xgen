#!/usr/bin/env python3
"""
ERP URL Monitoring Agent for Linux
Monitors specified URLs and sends performance data to ActMon server

Author: ActMon System
Version: 1.0.0
"""

import os
import sys
import time
import json
import requests
import logging
import configparser
import threading
import schedule
import signal
import daemon
import lockfile
import uuid
from datetime import datetime, timedelta
from urllib.parse import urljoin
import ssl
import socket
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

# Configuration
CONFIG_FILE = '/tmp/erp-monitor-config.ini'
LOG_FILE = '/tmp/erp_monitor.log'
PID_FILE = '/tmp/erp-monitor.pid'

class ERPMonitorAgent:
    def __init__(self, config_file=CONFIG_FILE):
        self.config_file = config_file
        self.config = configparser.ConfigParser()
        self.setup_logging()
        self.load_config()
        self.session = self.setup_session()
        self.targets = []
        self.running = False
        
    def setup_logging(self):
        """Setup logging configuration"""
        # Create log directory if it doesn't exist
        log_dir = os.path.dirname(LOG_FILE)
        if not os.path.exists(log_dir):
            os.makedirs(log_dir, exist_ok=True)
            
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(LOG_FILE),
                logging.StreamHandler(sys.stdout)
            ]
        )
        self.logger = logging.getLogger(__name__)
    
    def interactive_setup(self):
        """Interactive setup for first-time configuration"""
        print("🚀 ERP Monitor Agent - First Time Setup")
        print("=" * 45)
        print("Configuration file not found. Let's set up your agent.\n")
        
        # Step 1: Check internet access
        print("🌐 Step 1: Internet Access Check")
        print("-" * 35)
        
        has_internet = input("Do you have internet access on this machine? (Y/n): ").strip().lower()
        
        location_data = None
        if has_internet in ['', 'y', 'yes', 'true', '1']:
            print("✅ Internet access confirmed. Testing connectivity...")
            
            if self.test_internet_connectivity():
                print("✅ Internet connectivity test passed!")
                
                # Ask if they want to use auto-detection
                use_auto = input("\nUse automatic location detection? (Y/n): ").strip().lower()
                
                if use_auto in ['', 'y', 'yes', 'true', '1']:
                    location_data = self.detect_location()
                    if not location_data or location_data['city'] == 'Unknown':
                        print("\n⚠️  Auto-detection failed. Falling back to manual configuration.")
                        location_data = self.ask_manual_location()
                else:
                    location_data = self.ask_manual_location()
            else:
                print("❌ Internet connectivity test failed. Using manual configuration.")
                location_data = self.ask_manual_location()
        else:
            print("✅ No internet access. Using manual configuration.")
            location_data = self.ask_manual_location()
        
        # Step 2: Server configuration
        print(f"\n🖥️  Step 2: Server Configuration")
        print("-" * 35)
        server_data = self.ask_server_details()
        
        # Step 3: Create configuration
        print(f"\n💾 Step 3: Creating Configuration")
        print("-" * 35)
        
        self.create_interactive_config(location_data, server_data)
        
        print(f"✅ Configuration created successfully!")
        print(f"📁 File: {self.config_file}")
        print(f"📍 Location: {location_data.get('office_name', location_data.get('city', 'Unknown'))}")
        
        print(f"\n🎯 Agent is ready to start!")
        print(f"Restarting agent with new configuration...\n")
        
        # Load the new configuration
        self.load_config()
    
    def test_internet_connectivity(self):
        """Test if internet is available by trying to reach common sites"""
        test_urls = [
            "https://www.google.com",
            "https://www.microsoft.com", 
            "http://www.example.com"
        ]
        
        for url in test_urls:
            try:
                response = requests.get(url, timeout=5)
                if response.status_code == 200:
                    return True
            except:
                continue
        return False
    
    def ask_manual_location(self):
        """Ask user for manual location input"""
        print("\n🏢 Manual Location Configuration")
        print("=" * 40)
        
        print("Please enter your office/location details:")
        
        # Get office name
        office_name = input("Office/Location Name (e.g., 'Mumbai Office', 'Headquarters'): ").strip()
        if not office_name:
            office_name = "Office"
        
        # Get city
        city = input("City (e.g., 'Mumbai', 'New York', 'London'): ").strip()
        if not city:
            city = "Unknown City"
        
        # Get country
        country = input("Country (e.g., 'India', 'USA', 'UK'): ").strip()
        if not country:
            country = "Unknown Country"
        
        # Get coordinates (optional)
        print(f"\n📍 GPS Coordinates (optional - for map display)")
        print(f"   You can find coordinates at: https://www.latlong.net/")
        
        latitude_input = input(f"Latitude (press Enter to skip): ").strip()
        longitude_input = input(f"Longitude (press Enter to skip): ").strip()
        
        # Validate coordinates
        try:
            latitude = float(latitude_input) if latitude_input else 0.0
            longitude = float(longitude_input) if longitude_input else 0.0
        except ValueError:
            print("⚠️  Invalid coordinates, using defaults (0, 0)")
            latitude = 0.0
            longitude = 0.0
        
        location_data = {
            'city': city,
            'country': country,
            'latitude': latitude,
            'longitude': longitude,
            'office_name': office_name,
            'ip': 'Manual Configuration'
        }
        
        print(f"\n✅ Manual location configured:")
        print(f"   🏢 Office: {office_name}")
        print(f"   📍 Location: {city}, {country}")
        print(f"   📐 Coordinates: {latitude}, {longitude}")
        
        return location_data
    
    def ask_server_details(self):
        """Ask user for server configuration"""
        print("\n🖥️  Server Configuration")
        print("=" * 30)
        
        # Default server URL
        default_server = "http://10.240.88.12:8000"
        server_input = input(f"Server URL (press Enter for {default_server}): ").strip()
        server_url = server_input if server_input else default_server
        
        # API Key (optional)
        api_key = input("API Key (press Enter to skip): ").strip()
        
        return {
            'server_url': server_url,
            'api_key': api_key
        }
    
    def create_interactive_config(self, location_data, server_data):
        """Create configuration file from interactive input"""
        config = configparser.ConfigParser()
        
        # Generate unique location ID
        location_id = str(uuid.uuid4())
        
        # Server section
        config['server'] = {
            'url': server_data['server_url'],
            'api_key': server_data['api_key'],
            'verify_ssl': 'false'
        }
        
        # Location section
        office_name = location_data.get('office_name', location_data.get('city', 'Office'))
        location_name = f"Agent - {office_name}, {location_data['country']}"
        
        config['location'] = {
            'id': location_id,
            'name': location_name,
            'auto_detect': 'false',  # We've already configured it
            'city': location_data['city'],
            'country': location_data['country'],
            'latitude': str(location_data['latitude']),
            'longitude': str(location_data['longitude']),
            'manual_city': office_name,
            'manual_country': location_data['country'],
            'manual_latitude': str(location_data['latitude']),
            'manual_longitude': str(location_data['longitude'])
        }
        
        # Monitoring section
        config['monitoring'] = {
            'check_interval_seconds': '30',
            'timeout_seconds': '15',
            'heartbeat_interval_seconds': '60',
            'max_retries': '3'
        }
        
        # Save configuration
        with open(self.config_file, 'w') as f:
            config.write(f)
        
        return location_id, location_name
        
    def detect_location(self):
        """Auto-detect current location using IP geolocation services"""
        location_data = {
            'city': 'Unknown',
            'country': 'Unknown',
            'latitude': 0.0,
            'longitude': 0.0,
            'ip': 'Unknown'
        }
        
        # List of free geolocation services to try
        services = [
            {
                'name': 'ipapi.co',
                'url': 'https://ipapi.co/json/',
                'keys': {'city': 'city', 'country': 'country_name', 'lat': 'latitude', 'lng': 'longitude', 'ip': 'ip'}
            },
            {
                'name': 'ipinfo.io',
                'url': 'https://ipinfo.io/json',
                'keys': {'city': 'city', 'country': 'country', 'lat': 'loc', 'lng': 'loc', 'ip': 'ip'}
            },
            {
                'name': 'ip-api.com',
                'url': 'http://ip-api.com/json/',
                'keys': {'city': 'city', 'country': 'country', 'lat': 'lat', 'lng': 'lon', 'ip': 'query'}
            }
        ]
        
        for service in services:
            try:
                self.logger.info(f"Trying location detection with {service['name']}...")
                response = requests.get(service['url'], timeout=10)
                response.raise_for_status()
                data = response.json()
                
                # Extract location data based on service format
                if service['name'] == 'ipinfo.io' and 'loc' in data:
                    # ipinfo.io returns lat,lng as a single string
                    lat_lng = data['loc'].split(',')
                    location_data['latitude'] = float(lat_lng[0])
                    location_data['longitude'] = float(lat_lng[1])
                else:
                    location_data['latitude'] = float(data.get(service['keys']['lat'], 0))
                    location_data['longitude'] = float(data.get(service['keys']['lng'], 0))
                
                location_data['city'] = data.get(service['keys']['city'], 'Unknown')
                location_data['country'] = data.get(service['keys']['country'], 'Unknown')
                location_data['ip'] = data.get(service['keys']['ip'], 'Unknown')
                
                self.logger.info(f"Location detected: {location_data['city']}, {location_data['country']} ({location_data['latitude']}, {location_data['longitude']})")
                self.logger.info(f"Public IP: {location_data['ip']}")
                return location_data
                
            except Exception as e:
                self.logger.warning(f"Failed to get location from {service['name']}: {str(e)}")
                continue
        
        self.logger.warning("Could not auto-detect location, using fallback values")
        return location_data
        
    def load_config(self):
        """Load configuration from file"""
        if not os.path.exists(self.config_file):
            self.logger.info(f"Config file {self.config_file} does not exist, starting interactive setup...")
            self.interactive_setup()
            return
        
        self.config.read(self.config_file)
        
        # Server configuration - Support environment variables
        default_server_url = os.environ.get('ACTMON_SERVER_URL', 'http://10.240.88.12:8000')
        self.server_url = self.config.get('server', 'url', fallback=default_server_url)
        self.api_key = self.config.get('server', 'api_key', fallback=os.environ.get('ACTMON_API_KEY', ''))
        
        # Location configuration
        self.location_id = self.config.get('location', 'id', fallback='')
        self.location_name = self.config.get('location', 'name', fallback='Linux Agent')
        
        # Check if manual location is configured
        manual_city = self.config.get('location', 'manual_city', fallback='').strip()
        manual_country = self.config.get('location', 'manual_country', fallback='').strip()
        
        if manual_city and manual_country:
            self.logger.info("Manual location configured, using manual location data...")
            
            # Use manual location data
            self.config.set('location', 'city', manual_city)
            self.config.set('location', 'country', manual_country)
            
            # Set manual coordinates if provided, otherwise use defaults
            manual_lat = self.config.get('location', 'manual_latitude', fallback='0')
            manual_lng = self.config.get('location', 'manual_longitude', fallback='0')
            self.config.set('location', 'latitude', manual_lat)
            self.config.set('location', 'longitude', manual_lng)
            
            # Generate location name
            manual_name = f"Agent - {manual_city}, {manual_country}"
            self.config.set('location', 'name', manual_name)
            self.location_name = manual_name
            
            # Save updated config
            with open(self.config_file, 'w') as f:
                self.config.write(f)
            
            self.logger.info(f"Manual location configured: {manual_name}")
            self.logger.info(f"Coordinates: {manual_lat}, {manual_lng}")
            
        else:
            # Check if auto-location is enabled
            auto_location = self.config.getboolean('location', 'auto_detect', fallback=True)
            
            if auto_location:
                self.logger.info("Auto-location detection enabled, detecting current location...")
                location_data = self.detect_location()
                
                # Update config with detected location
                self.config.set('location', 'city', location_data['city'])
                self.config.set('location', 'country', location_data['country'])
                self.config.set('location', 'latitude', str(location_data['latitude']))
                self.config.set('location', 'longitude', str(location_data['longitude']))
                
                # Update location name to include detected city
                if location_data['city'] != 'Unknown':
                    detected_name = f"Agent - {location_data['city']}, {location_data['country']}"
                    self.config.set('location', 'name', detected_name)
                    self.location_name = detected_name
                
                # Save updated config
                with open(self.config_file, 'w') as f:
                    self.config.write(f)
                self.logger.info("Config updated with detected location")
            else:
                self.logger.info("Auto-location detection disabled")
                # Use existing location data from config or defaults
                existing_city = self.config.get('location', 'city', fallback='Unknown Office')
                existing_country = self.config.get('location', 'country', fallback='Unknown')
                
                if existing_city == '' or existing_country == '':
                    # Set default values if empty
                    self.config.set('location', 'city', 'Unknown Office')
                    self.config.set('location', 'country', 'Unknown')
                    self.config.set('location', 'latitude', '0')
                    self.config.set('location', 'longitude', '0')
                    
                    default_name = "Agent - Unknown Office, Unknown"
                    self.config.set('location', 'name', default_name)
                    self.location_name = default_name
                    
                    # Save updated config
                    with open(self.config_file, 'w') as f:
                        self.config.write(f)
                    
                    self.logger.info("Using default location (configure manual_city and manual_country for custom location)")
        
        # Auto-generate location ID if missing
        if not self.location_id:
            self.logger.info("Location ID not found, auto-generating unique ID...")
            self.location_id = str(uuid.uuid4())
            self.config.set('location', 'id', self.location_id)
            
            # Save updated config with new location ID
            with open(self.config_file, 'w') as f:
                self.config.write(f)
            self.logger.info(f"Generated and saved location ID: {self.location_id}")
        
        # Monitoring configuration
        self.check_interval = self.config.getint('monitoring', 'check_interval_seconds', fallback=60)
        self.timeout = self.config.getint('monitoring', 'timeout_seconds', fallback=30)
        self.heartbeat_interval = self.config.getint('monitoring', 'heartbeat_interval_seconds', fallback=300)
            
    def create_default_config(self):
        """Create default configuration file"""
        config = configparser.ConfigParser()
        
        # Use configured server URL as default
        default_server_url = 'http://10.240.88.12:8000'
        
        config['server'] = {
            'url': default_server_url,
            'api_key': '',
            'verify_ssl': 'true'
        }
        
        config['location'] = {
            'id': '',
            'name': 'Linux Agent',
            'auto_detect': 'true',
            'city': '',
            'country': '',
            'latitude': '',
            'longitude': '',
            'manual_city': '',
            'manual_country': '',
            'manual_latitude': '',
            'manual_longitude': ''
        }
        
        config['monitoring'] = {
            'check_interval_seconds': '60',
            'timeout_seconds': '30',
            'heartbeat_interval_seconds': '300',
            'max_retries': '3'
        }
        
        # Create config directory if it doesn't exist
        config_dir = os.path.dirname(self.config_file)
        if not os.path.exists(config_dir):
            os.makedirs(config_dir, exist_ok=True)
        
        with open(self.config_file, 'w') as f:
            config.write(f)
            
        self.logger.info(f"Created default config file: {self.config_file}")
        self.logger.info("Please configure the settings and restart the agent.")
        
    def setup_session(self):
        """Setup HTTP session with retry strategy"""
        session = requests.Session()
        
        # Retry strategy
        retry_strategy = Retry(
            total=3,
            backoff_factor=1,
            status_forcelist=[429, 500, 502, 503, 504],
        )
        
        adapter = HTTPAdapter(max_retries=retry_strategy)
        session.mount("http://", adapter)
        session.mount("https://", adapter)
        
        # Set default timeout
        session.timeout = self.timeout
        
        return session
        
    def fetch_targets(self):
        """Fetch monitoring targets from server"""
        try:
            url = urljoin(self.server_url, '/database/api/erp/targets/')
            headers = {'Authorization': f'Bearer {self.api_key}'} if self.api_key else {}
            
            # Add location_id parameter to get targets assigned to this agent's location
            params = {}
            if self.location_id:
                params['location_id'] = self.location_id
                self.logger.debug(f"Requesting targets for location ID: {self.location_id}")
            
            response = self.session.get(url, headers=headers, params=params)
            response.raise_for_status()
            
            data = response.json()
            if data.get('success'):
                self.targets = data.get('targets', [])
                self.logger.info(f"Fetched {len(self.targets)} monitoring targets")
                if len(self.targets) == 0:
                    self.logger.warning("No targets assigned to this location. Check target-to-location assignments in admin panel.")
            else:
                self.logger.error("Failed to fetch targets from server")
                
        except Exception as e:
            self.logger.error(f"Error fetching targets: {str(e)}")
            
    def send_heartbeat(self):
        """Send heartbeat to server"""
        try:
            url = urljoin(self.server_url, '/database/api/erp/heartbeat/')
            data = {
                'location_id': self.location_id,
                'agent_version': '1.0.0',
                'timestamp': datetime.utcnow().isoformat(),
                'location_name': self.location_name,
                'city': self.config.get('location', 'city', fallback=''),
                'country': self.config.get('location', 'country', fallback=''),
                'latitude': self.config.get('location', 'latitude', fallback='0.0'),
                'longitude': self.config.get('location', 'longitude', fallback='0.0')
            }
            
            response = self.session.post(url, json=data)
            response.raise_for_status()
            
            result = response.json()
            if result.get('success'):
                self.logger.debug("Heartbeat sent successfully")
            else:
                self.logger.warning(f"Heartbeat failed: {result.get('error', 'Unknown error')}")
                
        except Exception as e:
            self.logger.error(f"Error sending heartbeat: {str(e)}")
            
    def monitor_url(self, target):
        """Monitor a single URL and collect performance metrics"""
        start_time = time.time()
        
        try:
            # Prepare request
            method = target.get('method', 'GET')
            url = target['url']
            headers = target.get('auth_headers', {})
            
            # Add timing hooks
            timing_data = {}
            
            def timing_hook(response, *args, **kwargs):
                timing_data['total_time'] = response.elapsed.total_seconds() * 1000
                
            # Perform request with detailed timing
            response = self.session.request(
                method=method,
                url=url,
                headers=headers,
                hooks={'response': timing_hook}
            )
            
            # Calculate metrics
            response_time_ms = timing_data.get('total_time', (time.time() - start_time) * 1000)
            
            # Validate response
            expected_status = target.get('expected_status_code', 200)
            content_pattern = target.get('expected_content_pattern', '')
            
            error_message = ''
            if response.status_code != expected_status:
                error_message = f"Unexpected status code: {response.status_code}"
            elif content_pattern and content_pattern not in response.text:
                error_message = f"Content pattern not found: {content_pattern}"
            
            # Prepare performance data
            performance_data = {
                'target_id': target['id'],
                'location_id': self.location_id,
                'response_time_ms': round(response_time_ms, 2),
                'status_code': response.status_code,
                'response_size_bytes': len(response.content),
                'content_type': response.headers.get('content-type', ''),
                'error_message': error_message,
                'timeout_occurred': False,
                'timestamp': datetime.utcnow().isoformat()
            }
            
            self.send_performance_data(performance_data)
            
            self.logger.debug(f"Monitored {target['name']}: {response_time_ms:.2f}ms, Status: {response.status_code}")
            
        except requests.exceptions.Timeout:
            self.logger.warning(f"Timeout monitoring {target['name']}")
            self.send_performance_data({
                'target_id': target['id'],
                'location_id': self.location_id,
                'response_time_ms': self.timeout * 1000,
                'status_code': 0,
                'error_message': 'Request timeout',
                'timeout_occurred': True,
                'timestamp': datetime.utcnow().isoformat()
            })
            
        except Exception as e:
            self.logger.error(f"Error monitoring {target['name']}: {str(e)}")
            self.send_performance_data({
                'target_id': target['id'],
                'location_id': self.location_id,
                'response_time_ms': 0,
                'status_code': 0,
                'error_message': str(e),
                'timeout_occurred': False,
                'timestamp': datetime.utcnow().isoformat()
            })
            
    def send_performance_data(self, data):
        """Send performance data to server"""
        try:
            url = urljoin(self.server_url, '/database/api/erp/performance/')
            response = self.session.post(url, json=data)
            response.raise_for_status()
            
            result = response.json()
            if not result.get('success'):
                self.logger.error(f"Failed to send performance data: {result.get('error')}")
                
        except Exception as e:
            self.logger.error(f"Error sending performance data: {str(e)}")
            
    def run_monitoring_cycle(self):
        """Run one monitoring cycle for all targets"""
        if not self.targets:
            self.fetch_targets()
        
        if not self.targets:
            self.logger.warning("No targets to monitor")
            return
            
        self.logger.info(f"Starting monitoring cycle for {len(self.targets)} targets")
        
        # Monitor each target
        for target in self.targets:
            if target.get('is_active', True):
                self.monitor_url(target)
                
        self.logger.info("Monitoring cycle completed")
        
    def signal_handler(self, signum, frame):
        """Handle termination signals"""
        self.logger.info(f"Received signal {signum}, shutting down...")
        self.stop()
        
    def start(self):
        """Start the monitoring agent"""
        self.logger.info("Starting ERP Monitoring Agent for Linux")
        self.logger.info(f"Location: {self.location_name} (ID: {self.location_id})")
        self.logger.info(f"Server: {self.server_url}")
        self.logger.info(f"Check interval: {self.check_interval} seconds")
        
        # Set up signal handlers
        signal.signal(signal.SIGTERM, self.signal_handler)
        signal.signal(signal.SIGINT, self.signal_handler)
        
        self.running = True
        
        # Write PID file
        try:
            with open(PID_FILE, 'w') as f:
                f.write(str(os.getpid()))
        except Exception as e:
            self.logger.warning(f"Could not write PID file: {e}")
        
        # Initial target fetch
        self.fetch_targets()
        
        # Schedule tasks
        schedule.every(self.check_interval).seconds.do(self.run_monitoring_cycle)
        schedule.every(self.heartbeat_interval).seconds.do(self.send_heartbeat)
        
        # Send initial heartbeat
        self.send_heartbeat()
        
        try:
            while self.running:
                schedule.run_pending()
                time.sleep(1)
                
        except KeyboardInterrupt:
            self.logger.info("Received interrupt signal, shutting down...")
            self.stop()
            
    def stop(self):
        """Stop the monitoring agent"""
        self.running = False
        
        # Clean up PID file
        try:
            if os.path.exists(PID_FILE):
                os.remove(PID_FILE)
        except Exception as e:
            self.logger.warning(f"Could not remove PID file: {e}")
            
        self.logger.info("ERP Monitoring Agent stopped")

def create_systemd_service():
    """Create systemd service file"""
    service_content = f"""[Unit]
Description=ERP Monitor Agent
After=network.target

[Service]
Type=simple
User=erp-monitor
Group=erp-monitor
ExecStart={sys.executable} {os.path.abspath(__file__)}
Restart=always
RestartSec=10
StandardOutput=journal
StandardError=journal
SyslogIdentifier=erp-monitor

[Install]
WantedBy=multi-user.target
"""
    
    service_file = '/etc/systemd/system/erp-monitor.service'
    
    try:
        with open(service_file, 'w') as f:
            f.write(service_content)
        
        print(f"Created systemd service file: {service_file}")
        print("To enable and start the service:")
        print("  sudo systemctl daemon-reload")
        print("  sudo systemctl enable erp-monitor")
        print("  sudo systemctl start erp-monitor")
        
        return True
        
    except PermissionError:
        print("Permission denied. Please run with sudo to create systemd service.")
        return False
    except Exception as e:
        print(f"Error creating systemd service: {e}")
        return False

def install_service():
    """Install as system service"""
    print("Installing ERP Monitor Agent as system service...")
    
    # Create user and group
    os.system("sudo useradd -r -s /bin/false erp-monitor 2>/dev/null || true")
    
    # Create directories
    os.system("sudo mkdir -p /etc/erp-monitor")
    os.system("sudo mkdir -p /var/log/erp-monitor")
    os.system("sudo chown erp-monitor:erp-monitor /var/log/erp-monitor")
    
    # Create systemd service
    if create_systemd_service():
        print("Service installation completed successfully!")
        return True
    else:
        return False

def run_daemon():
    """Run as daemon process"""
    with daemon.DaemonContext(
        pidfile=lockfile.FileLock(PID_FILE),
        working_directory='/',
        umask=0o002,
    ):
        agent = ERPMonitorAgent()
        agent.start()

def main():
    """Main entry point"""
    if len(sys.argv) > 1:
        if sys.argv[1] == '--install-service':
            return install_service()
        elif sys.argv[1] == '--daemon':
            return run_daemon()
        elif sys.argv[1] == '--help':
            print("ERP Monitor Agent for Linux")
            print("Usage:")
            print("  python erp_monitor_linux.py                    - Run as console application")
            print("  python erp_monitor_linux.py --install-service  - Install as system service")
            print("  python erp_monitor_linux.py --daemon           - Run as daemon process")
            print("")
            print("Service management:")
            print("  sudo systemctl start erp-monitor               - Start service")
            print("  sudo systemctl stop erp-monitor                - Stop service")
            print("  sudo systemctl status erp-monitor              - Check service status")
            print("  sudo systemctl enable erp-monitor              - Enable auto-start")
            print("  sudo journalctl -u erp-monitor -f              - View service logs")
            return
    
    # Run as console application
    agent = ERPMonitorAgent()
    agent.start()

if __name__ == '__main__':
    main() 