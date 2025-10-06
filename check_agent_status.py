#!/usr/bin/env python3
"""
Check ERP Monitor Agent Status
Tests connectivity and displays agent information
"""
import requests
import json
from datetime import datetime

def check_server_connectivity(server_url):
    """Test if server is reachable"""
    try:
        response = requests.get(f"{server_url}/database/api/erp/dashboard/", timeout=5)
        if response.status_code == 200:
            data = response.json()
            return True, data
        else:
            return False, f"HTTP {response.status_code}"
    except Exception as e:
        return False, str(e)

def check_agent_status():
    """Check status of all ERP monitoring components"""
    
    print("🔍 ERP Monitor Agent Status Check")
    print("=" * 45)
    
    # Check server connectivity
    server_url = "http://10.240.88.12:8000"
    print(f"\n🖥️  Server: {server_url}")
    
    server_ok, server_data = check_server_connectivity(server_url)
    
    if server_ok:
        print("✅ Server is reachable")
        
        # Parse dashboard data
        locations = server_data.get('locations', [])
        alerts = server_data.get('alerts', [])
        performance_data = server_data.get('performance_data', [])
        
        print(f"\n📊 Dashboard Data:")
        print(f"   📍 Locations: {len(locations)}")
        print(f"   🚨 Alerts: {len(alerts)}")
        print(f"   📈 Performance Records: {len(performance_data)}")
        
        if locations:
            print(f"\n📍 Active Locations:")
            for i, location in enumerate(locations, 1):
                status = "🟢 Online" if location.get('is_online') else "🔴 Offline"
                last_heartbeat = location.get('last_heartbeat', 'Never')
                print(f"   {i}. {location.get('name', 'Unknown')} - {status}")
                print(f"      ID: {location.get('id', 'N/A')}")
                print(f"      Last Heartbeat: {last_heartbeat}")
                print(f"      City: {location.get('city', 'Unknown')}")
                print()
        else:
            print("\n⚠️  No agents connected to server")
        
        # Test targets endpoint
        try:
            # Try with a sample location ID
            if locations:
                sample_location_id = locations[0].get('id')
                targets_response = requests.get(
                    f"{server_url}/database/api/erp/targets/",
                    params={'location_id': sample_location_id},
                    timeout=5
                )
                if targets_response.status_code == 200:
                    targets = targets_response.json()
                    print(f"🎯 Monitoring Targets: {len(targets)} configured")
                    
                    if targets:
                        print("   Configured targets:")
                        for target in targets:
                            print(f"   - {target.get('url', 'Unknown URL')}")
                    else:
                        print("   ⚠️  No targets assigned to this location")
                else:
                    print(f"❌ Failed to fetch targets: HTTP {targets_response.status_code}")
            
        except Exception as e:
            print(f"❌ Error checking targets: {str(e)}")
            
    else:
        print(f"❌ Server not reachable: {server_data}")
        print("\n💡 Troubleshooting:")
        print("   1. Check if server is running: python manage.py runserver 10.240.88.12:8000")
        print("   2. Check firewall settings")
        print("   3. Verify network connectivity")
    
    print(f"\n🕒 Status checked at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

if __name__ == "__main__":
    check_agent_status() 