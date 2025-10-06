#!/usr/bin/env python3
"""
Portable ERP URL Monitoring Agent
Monitors specified URLs and sends performance data to ActMon server

Author: ActMon System
Version: 1.0.0 - Portable Edition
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
import uuid
from datetime import datetime, timedelta
from urllib.parse import urljoin
import ssl
import socket
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

# Configuration
CONFIG_FILE = 'erp_monitor_config.ini'
LOG_FILE = 'erp_monitor.log'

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
        print(f"Starting monitoring...\n")
        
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
        
        self.logger.info(f"Loading config from: {os.path.abspath(self.config_file)}")
        self.config.read(self.config_file)
        
        # Server configuration - Support environment variables
        default_server_url = os.environ.get('ACTMON_SERVER_URL', 'http://10.240.88.12:8000')
        self.server_url = self.config.get('server', 'url', fallback=default_server_url)
        self.api_key = self.config.get('server', 'api_key', fallback=os.environ.get('ACTMON_API_KEY', ''))
        
        # Location configuration
        self.location_id = self.config.get('location', 'id', fallback='')
        self.location_name = self.config.get('location', 'name', fallback='Portable Agent')
        
        # Auto-generate location ID if missing
        if not self.location_id:
            self.location_id = str(uuid.uuid4())
            self.config.set('location', 'id', self.location_id)
            
            # Save updated config
            with open(self.config_file, 'w') as f:
                self.config.write(f)
            self.logger.info(f"Generated new location ID: {self.location_id}")
        
        # Monitoring configuration
        self.check_interval = self.config.getint('monitoring', 'check_interval_seconds', fallback=30)
        self.timeout = self.config.getint('monitoring', 'timeout_seconds', fallback=15)
        self.heartbeat_interval = self.config.getint('monitoring', 'heartbeat_interval_seconds', fallback=60)
        self.max_retries = self.config.getint('monitoring', 'max_retries', fallback=3)
        
        self.logger.info(f"Agent configured: {self.location_name} (ID: {self.location_id})")
        self.logger.info(f"Server: {self.server_url}")
        
    def setup_session(self):
        """Setup HTTP session with retry strategy"""
        session = requests.Session()
        
        # Retry strategy
        retry_strategy = Retry(
            total=self.max_retries,
            status_forcelist=[429, 500, 502, 503, 504],
            allowed_methods=["HEAD", "GET", "OPTIONS", "POST"]
        )
        
        adapter = HTTPAdapter(max_retries=retry_strategy)
        session.mount("http://", adapter)
        session.mount("https://", adapter)
        
        # Set default headers
        session.headers.update({
            'User-Agent': f'ERP-Monitor-Agent/1.0.0 (Portable)',
            'Content-Type': 'application/json'
        })
        
        return session
        
    def fetch_targets(self):
        """Fetch monitoring targets from server"""
        try:
            url = urljoin(self.server_url, '/database/api/erp/targets/')
            params = {'location_id': self.location_id}
            
            response = self.session.get(url, params=params, timeout=self.timeout)
            response.raise_for_status()
            
            targets = response.json()
            self.targets = targets
            self.logger.info(f"Fetched {len(targets)} monitoring targets")
            
            return targets
            
        except Exception as e:
            self.logger.error(f"Failed to fetch targets: {str(e)}")
            return []
    
    def send_heartbeat(self):
        """Send heartbeat to server with location data"""
        try:
            url = urljoin(self.server_url, '/database/api/erp/heartbeat/')
            
            heartbeat_data = {
                'location_id': self.location_id,
                'agent_version': '1.0.0',
                'timestamp': datetime.utcnow().isoformat(),
                'location_name': self.location_name,
                'city': self.config.get('location', 'city', fallback='Unknown'),
                'country': self.config.get('location', 'country', fallback='Unknown'),
                'latitude': self.config.get('location', 'latitude', fallback='0'),
                'longitude': self.config.get('location', 'longitude', fallback='0')
            }
            
            response = self.session.post(url, json=heartbeat_data, timeout=self.timeout)
            response.raise_for_status()
            
            self.logger.info("Heartbeat sent successfully")
            
        except Exception as e:
            self.logger.error(f"Failed to send heartbeat: {str(e)}")

    def monitor_url(self, target):
        """Monitor a single URL and return performance data"""
        url = target['url']
        method = target.get('method', 'GET').upper()
        expected_status = target.get('expected_status_code', 200)
        
        start_time = time.time()
        
        try:
            # Track detailed timing
            response_times = {}
            
            def timing_hook(response, *args, **kwargs):
                response_times['total'] = response.elapsed.total_seconds() * 1000
                
            # Send request with timing hook
            if method == 'GET':
                response = self.session.get(url, timeout=self.timeout, hooks={'response': timing_hook})
            elif method == 'POST':
                response = self.session.post(url, timeout=self.timeout, hooks={'response': timing_hook})
            else:
                response = self.session.request(method, url, timeout=self.timeout, hooks={'response': timing_hook})
            
            total_time = time.time() - start_time
            response_time_ms = response_times.get('total', total_time * 1000)
            
            # Determine status
            if response.status_code == expected_status:
                status = 'success'
                error_message = None
            else:
                status = 'warning'
                error_message = f"Unexpected status code: {response.status_code} (expected {expected_status})"
            
            return {
                'url': url,
                'status': status,
                'response_time_ms': round(response_time_ms, 2),
                'status_code': response.status_code,
                'error_message': error_message,
                'timestamp': datetime.utcnow().isoformat(),
                'location_id': self.location_id
            }
            
        except requests.exceptions.Timeout:
            return {
                'url': url,
                'status': 'timeout',
                'response_time_ms': self.timeout * 1000,
                'status_code': 0,
                'error_message': f"Request timed out after {self.timeout} seconds",
                'timestamp': datetime.utcnow().isoformat(),
                'location_id': self.location_id
            }
        except Exception as e:
            return {
                'url': url,
                'status': 'error',
                'response_time_ms': 0,
                'status_code': 0,
                'error_message': str(e),
                'timestamp': datetime.utcnow().isoformat(),
                'location_id': self.location_id
            }

    def send_performance_data(self, data):
        """Send performance data to server"""
        try:
            url = urljoin(self.server_url, '/database/api/erp/monitoring-data/')
            
            response = self.session.post(url, json=data, timeout=self.timeout)
            response.raise_for_status()
            
            self.logger.debug(f"Performance data sent for {data['url']}: {data['status']} ({data['response_time_ms']}ms)")
            
        except Exception as e:
            self.logger.error(f"Failed to send performance data: {str(e)}")

    def run_monitoring_cycle(self):
        """Run one monitoring cycle"""
        self.logger.info("Starting monitoring cycle...")
        
        # Fetch latest targets
        targets = self.fetch_targets()
        
        if not targets:
            self.logger.warning("No targets to monitor")
            return
        
        # Monitor each target
        for target in targets:
            data = self.monitor_url(target)
            self.send_performance_data(data)
            
        self.logger.info(f"Completed monitoring cycle for {len(targets)} targets")

    def start(self):
        """Start the monitoring agent"""
        self.logger.info("Starting ERP Monitor Agent...")
        self.logger.info(f"Location: {self.location_name}")
        self.logger.info(f"Check interval: {self.check_interval} seconds")
        
        self.running = True
        
        # Send initial heartbeat
        self.send_heartbeat()
        
        # Schedule monitoring and heartbeat tasks
        schedule.every(self.check_interval).seconds.do(self.run_monitoring_cycle)
        schedule.every(self.heartbeat_interval).seconds.do(self.send_heartbeat)
        
        # Main loop
        try:
            while self.running:
                schedule.run_pending()
                time.sleep(1)
        except KeyboardInterrupt:
            self.logger.info("Received interrupt signal, stopping agent...")
            self.stop()
            
    def stop(self):
        """Stop the monitoring agent"""
        self.running = False
        self.logger.info("ERP Monitor Agent stopped")

def main():
    """Main entry point"""
    agent = ERPMonitorAgent()
    try:
        agent.start()
    except Exception as e:
        agent.logger.error(f"Agent crashed: {str(e)}")
        return 1
    return 0

if __name__ == "__main__":
    sys.exit(main()) 