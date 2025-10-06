#!/usr/bin/env python3
"""
Interactive ERP Monitor Agent Setup
Asks user about internet access and configures location accordingly
"""
import os
import sys
import configparser
import uuid
import requests
from datetime import datetime

def test_internet_connectivity():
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

def detect_location_via_api():
    """Try to detect location using multiple geolocation APIs"""
    print("🌍 Attempting automatic location detection...")
    
    services = [
        {
            'name': 'ipapi.co',
            'url': 'https://ipapi.co/json/',
            'extract': lambda data: {
                'city': data.get('city', 'Unknown'),
                'country': data.get('country_name', 'Unknown'),
                'latitude': data.get('latitude', 0),
                'longitude': data.get('longitude', 0),
                'ip': data.get('ip', 'Unknown')
            }
        },
        {
            'name': 'ipinfo.io',
            'url': 'https://ipinfo.io/json',
            'extract': lambda data: {
                'city': data.get('city', 'Unknown'),
                'country': data.get('country', 'Unknown'),
                'latitude': float(data.get('loc', '0,0').split(',')[0]),
                'longitude': float(data.get('loc', '0,0').split(',')[1]),
                'ip': data.get('ip', 'Unknown')
            }
        },
        {
            'name': 'ip-api.com',
            'url': 'http://ip-api.com/json/',
            'extract': lambda data: {
                'city': data.get('city', 'Unknown'),
                'country': data.get('country', 'Unknown'),
                'latitude': data.get('lat', 0),
                'longitude': data.get('lon', 0),
                'ip': data.get('query', 'Unknown')
            }
        }
    ]
    
    for service in services:
        try:
            print(f"   Trying {service['name']}...")
            response = requests.get(service['url'], timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                location_data = service['extract'](data)
                
                print(f"✅ Location detected successfully!")
                print(f"   📍 Location: {location_data['city']}, {location_data['country']}")
                print(f"   🌐 Public IP: {location_data['ip']}")
                print(f"   📐 Coordinates: {location_data['latitude']}, {location_data['longitude']}")
                
                return location_data
                
        except Exception as e:
            print(f"   ❌ {service['name']} failed: {str(e)}")
            continue
    
    print("❌ Could not detect location automatically")
    return None

def ask_manual_location():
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

def ask_server_details():
    """Ask user for server configuration"""
    print("\n🖥️  Server Configuration")
    print("=" * 30)
    
    # Default server URL
    default_server = "http://10.240.88.12:8000"
    server_input = input(f"Server URL (press Enter for {default_server}): ").strip()
    server_url = server_input if server_input else default_server
    
    # API Key (optional)
    api_key = input("API Key (press Enter to skip): ").strip()
    
    # SSL verification
    ssl_verify = input("Verify SSL certificates? (y/N): ").strip().lower()
    verify_ssl = ssl_verify in ['y', 'yes', 'true', '1']
    
    return {
        'server_url': server_url,
        'api_key': api_key,
        'verify_ssl': verify_ssl
    }

def ask_monitoring_settings():
    """Ask user for monitoring configuration"""
    print("\n⚙️  Monitoring Configuration")
    print("=" * 35)
    
    # Check interval
    interval_input = input("Check interval in seconds (default: 30): ").strip()
    try:
        check_interval = int(interval_input) if interval_input else 30
    except ValueError:
        check_interval = 30
    
    # Timeout
    timeout_input = input("Request timeout in seconds (default: 15): ").strip()
    try:
        timeout = int(timeout_input) if timeout_input else 15
    except ValueError:
        timeout = 15
    
    # Heartbeat interval
    heartbeat_input = input("Heartbeat interval in seconds (default: 60): ").strip()
    try:
        heartbeat_interval = int(heartbeat_input) if heartbeat_input else 60
    except ValueError:
        heartbeat_interval = 60
    
    return {
        'check_interval': check_interval,
        'timeout': timeout,
        'heartbeat_interval': heartbeat_interval
    }

def create_config(location_data, server_data, monitoring_data, config_file):
    """Create the configuration file"""
    config = configparser.ConfigParser()
    
    # Generate unique location ID
    location_id = str(uuid.uuid4())
    
    # Server section
    config['server'] = {
        'url': server_data['server_url'],
        'api_key': server_data['api_key'],
        'verify_ssl': str(server_data['verify_ssl']).lower()
    }
    
    # Location section
    location_name = f"Agent - {location_data['office_name']}, {location_data['country']}"
    
    config['location'] = {
        'id': location_id,
        'name': location_name,
        'auto_detect': 'false',  # We've already configured it
        'city': location_data['city'],
        'country': location_data['country'],
        'latitude': str(location_data['latitude']),
        'longitude': str(location_data['longitude']),
        'manual_city': location_data['office_name'],
        'manual_country': location_data['country'],
        'manual_latitude': str(location_data['latitude']),
        'manual_longitude': str(location_data['longitude'])
    }
    
    # Monitoring section
    config['monitoring'] = {
        'check_interval_seconds': str(monitoring_data['check_interval']),
        'timeout_seconds': str(monitoring_data['timeout']),
        'heartbeat_interval_seconds': str(monitoring_data['heartbeat_interval']),
        'max_retries': '3'
    }
    
    # Save configuration
    os.makedirs(os.path.dirname(config_file), exist_ok=True)
    with open(config_file, 'w') as f:
        config.write(f)
    
    return location_id, location_name

def main():
    print("🚀 ERP Monitor Agent - Interactive Setup")
    print("=" * 45)
    print("This setup will configure your monitoring agent for your environment.\n")
    
    # Step 1: Check internet access
    print("🌐 Step 1: Internet Access Check")
    print("-" * 35)
    
    has_internet = input("Do you have internet access on this machine? (Y/n): ").strip().lower()
    
    if has_internet in ['', 'y', 'yes', 'true', '1']:
        print("✅ Internet access confirmed. Testing connectivity...")
        
        if test_internet_connectivity():
            print("✅ Internet connectivity test passed!")
            
            # Ask if they want to use auto-detection
            use_auto = input("\nUse automatic location detection? (Y/n): ").strip().lower()
            
            if use_auto in ['', 'y', 'yes', 'true', '1']:
                location_data = detect_location_via_api()
                if not location_data:
                    print("\n⚠️  Auto-detection failed. Falling back to manual configuration.")
                    location_data = ask_manual_location()
            else:
                location_data = ask_manual_location()
        else:
            print("❌ Internet connectivity test failed. Using manual configuration.")
            location_data = ask_manual_location()
    else:
        print("✅ No internet access. Using manual configuration.")
        location_data = ask_manual_location()
    
    # Step 2: Server configuration
    print(f"\n🖥️  Step 2: Server Configuration")
    print("-" * 35)
    server_data = ask_server_details()
    
    # Step 3: Monitoring settings
    print(f"\n⚙️  Step 3: Monitoring Settings")
    print("-" * 35)
    monitoring_data = ask_monitoring_settings()
    
    # Step 4: Choose configuration file location
    print(f"\n📁 Step 4: Configuration File")
    print("-" * 35)
    
    config_options = [
        ("portable_agent/erp_monitor_config.ini", "Portable Agent (Recommended)"),
        ("agents/windows/erp_monitor_config.ini", "Windows Agent"),
        ("agents/linux/erp_monitor_config.ini", "Linux Agent"),
        ("erp_monitor_config.ini", "Current Directory")
    ]
    
    print("Where would you like to save the configuration?")
    for i, (path, desc) in enumerate(config_options, 1):
        exists = "✅" if os.path.exists(path) else "➕"
        print(f"   {i}. {desc} - {path} {exists}")
    
    choice_input = input(f"\nChoose option (1-{len(config_options)}) or press Enter for option 1: ").strip()
    
    try:
        choice = int(choice_input) if choice_input else 1
        if 1 <= choice <= len(config_options):
            config_file = config_options[choice - 1][0]
        else:
            config_file = config_options[0][0]
    except ValueError:
        config_file = config_options[0][0]
    
    # Step 5: Create configuration
    print(f"\n💾 Step 5: Creating Configuration")
    print("-" * 35)
    
    location_id, location_name = create_config(location_data, server_data, monitoring_data, config_file)
    
    print(f"✅ Configuration created successfully!")
    print(f"📁 File: {config_file}")
    print(f"🆔 Location ID: {location_id}")
    print(f"📍 Location: {location_name}")
    
    # Step 6: Next steps
    print(f"\n🎯 Next Steps:")
    print("-" * 15)
    print(f"1. Start your monitoring server:")
    print(f"   python manage.py runserver {server_data['server_url'].split('://')[-1]}")
    print(f"")
    print(f"2. Run the agent:")
    if config_file.startswith("portable_agent"):
        print(f"   cd portable_agent")
        print(f"   .\\python.exe erp_monitor.py")
    elif config_file.startswith("agents/windows"):
        print(f"   cd agents\\windows")
        print(f"   python erp_monitor_windows.py")
    elif config_file.startswith("agents/linux"):
        print(f"   cd agents/linux")
        print(f"   python erp_monitor_linux.py")
    else:
        print(f"   python erp_monitor.py")
    print(f"")
    print(f"3. Check the dashboard:")
    print(f"   Open: {server_data['server_url']}/database/erp/")
    print(f"")
    print(f"4. Your agent should appear as: {location_name}")
    
    print(f"\n🎉 Setup completed successfully!")

if __name__ == "__main__":
    main() 