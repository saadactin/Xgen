#!/usr/bin/env python3
"""
Setup Manual Location for ERP Monitor Agent
Use this script to configure manual location for environments without internet access
"""
import configparser
import os
import sys

def setup_manual_location():
    """Interactive setup for manual location configuration"""
    
    print("🏢 ERP Monitor Agent - Manual Location Setup")
    print("=" * 50)
    print("Use this for environments with restricted internet access\n")
    
    # Find config files
    config_files = []
    
    # Check common locations
    possible_configs = [
        "erp_monitor_config.ini",
        "agents/windows/erp_monitor_config.ini", 
        "agents/linux/erp_monitor_config.ini",
        "portable_agent/erp_monitor_config.ini"
    ]
    
    for config_path in possible_configs:
        if os.path.exists(config_path):
            config_files.append(config_path)
    
    if not config_files:
        print("❌ No config files found!")
        print("Please run this script from the ActMon directory")
        return
    
    print("📋 Found configuration files:")
    for i, config_file in enumerate(config_files, 1):
        print(f"   {i}. {config_file}")
    
    # Select config file
    if len(config_files) == 1:
        selected_config = config_files[0]
        print(f"\n✅ Using: {selected_config}")
    else:
        print(f"\n❓ Select config file to update (1-{len(config_files)}):")
        try:
            choice = int(input("Enter choice: "))
            if 1 <= choice <= len(config_files):
                selected_config = config_files[choice - 1]
                print(f"✅ Selected: {selected_config}")
            else:
                print("❌ Invalid choice")
                return
        except ValueError:
            print("❌ Invalid input")
            return
    
    # Load existing config
    config = configparser.ConfigParser()
    config.read(selected_config)
    
    print(f"\n🔧 Configuring manual location for: {selected_config}")
    print("-" * 50)
    
    # Get location information
    print("Enter your office/location details:")
    
    office_name = input("Office/Location Name (e.g., 'Mumbai Office'): ").strip()
    if not office_name:
        office_name = "Office"
    
    country = input("Country (e.g., 'India', 'USA', 'UK'): ").strip()
    if not country:
        country = "Unknown"
    
    # Optional coordinates
    print("\n📍 GPS Coordinates (optional - press Enter to skip):")
    latitude = input("Latitude (e.g., 19.0760): ").strip()
    longitude = input("Longitude (e.g., 72.8777): ").strip()
    
    if not latitude:
        latitude = "0"
    if not longitude:
        longitude = "0"
    
    try:
        # Validate coordinates
        float(latitude)
        float(longitude)
    except ValueError:
        print("⚠️  Invalid coordinates, using defaults (0, 0)")
        latitude = "0"
        longitude = "0"
    
    # Update configuration
    if 'location' not in config:
        config.add_section('location')
    
    # Set manual location
    config.set('location', 'auto_detect', 'false')
    config.set('location', 'manual_city', office_name)
    config.set('location', 'manual_country', country)
    config.set('location', 'manual_latitude', latitude)
    config.set('location', 'manual_longitude', longitude)
    
    # Add manual location fields if they don't exist
    if not config.has_option('location', 'manual_city'):
        config.set('location', 'manual_city', '')
    if not config.has_option('location', 'manual_country'):
        config.set('location', 'manual_country', '')
    if not config.has_option('location', 'manual_latitude'):
        config.set('location', 'manual_latitude', '')
    if not config.has_option('location', 'manual_longitude'):
        config.set('location', 'manual_longitude', '')
    
    # Save configuration
    try:
        with open(selected_config, 'w') as f:
            config.write(f)
        
        print(f"\n✅ Configuration updated successfully!")
        print(f"📁 File: {selected_config}")
        print(f"🏢 Location: Agent - {office_name}, {country}")
        print(f"📍 Coordinates: {latitude}, {longitude}")
        print(f"🌐 Auto-detection: Disabled")
        
        print(f"\n🚀 Next steps:")
        print(f"   1. Start your agent: python erp_monitor.py")
        print(f"   2. Check your dashboard - agent should appear with manual location")
        print(f"   3. Manual location works without internet access to location APIs")
        
    except Exception as e:
        print(f"❌ Failed to save configuration: {e}")

def show_current_config():
    """Show current location configuration"""
    
    config_files = [
        "erp_monitor_config.ini",
        "agents/windows/erp_monitor_config.ini", 
        "agents/linux/erp_monitor_config.ini",
        "portable_agent/erp_monitor_config.ini"
    ]
    
    print("📋 Current Location Configuration:")
    print("=" * 40)
    
    for config_file in config_files:
        if os.path.exists(config_file):
            config = configparser.ConfigParser()
            config.read(config_file)
            
            print(f"\n📁 {config_file}:")
            
            if config.has_section('location'):
                auto_detect = config.get('location', 'auto_detect', fallback='true')
                manual_city = config.get('location', 'manual_city', fallback='')
                manual_country = config.get('location', 'manual_country', fallback='')
                
                print(f"   🌐 Auto-detect: {auto_detect}")
                
                if manual_city and manual_country:
                    print(f"   🏢 Manual location: {manual_city}, {manual_country}")
                    manual_lat = config.get('location', 'manual_latitude', fallback='0')
                    manual_lng = config.get('location', 'manual_longitude', fallback='0')
                    print(f"   📍 Coordinates: {manual_lat}, {manual_lng}")
                else:
                    print(f"   🏢 Manual location: Not configured")
                
                # Show current detected location
                city = config.get('location', 'city', fallback='')
                country = config.get('location', 'country', fallback='')
                if city and country:
                    print(f"   🎯 Current location: {city}, {country}")
            else:
                print(f"   ❌ No location section found")

def main():
    if len(sys.argv) > 1 and sys.argv[1] == 'show':
        show_current_config()
    else:
        setup_manual_location()

if __name__ == "__main__":
    main() 