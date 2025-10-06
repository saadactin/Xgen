#!/usr/bin/env python
"""
Simple script to test deployed server API endpoints
"""
import requests
import json
import sys
from datetime import datetime

def test_api_endpoint(base_url, server_id):
    """Test the CPU monitoring API endpoint"""
    print(f"Testing API at: {base_url}")
    print(f"Server ID: {server_id}")
    print("-" * 50)
    
    # Test CPU API
    cpu_url = f"{base_url}/database_monitoring/sqlserver/{server_id}/cpu-monitoring/"
    timestamp = int(datetime.now().timestamp() * 1000)
    cpu_url_with_cache = f"{cpu_url}?_t={timestamp}&cache={timestamp}"
    
    print(f"Testing CPU API: {cpu_url_with_cache}")
    
    try:
        # First, try without authentication
        response = requests.get(cpu_url_with_cache, timeout=10)
        print(f"Response Status: {response.status_code}")
        print(f"Response Headers: {dict(response.headers)}")
        
        if response.status_code == 200:
            try:
                data = response.json()
                print("✅ API Response:")
                print(f"  Success: {data.get('success')}")
                print(f"  Data points: {len(data.get('timestamps', []))}")
                if data.get('timestamps'):
                    print(f"  Latest timestamp: {data.get('timestamps')[-1]}")
                print(f"  Error: {data.get('error', 'None')}")
                print(f"  Message: {data.get('message', 'None')}")
                return True
            except json.JSONDecodeError as e:
                print(f"❌ JSON Decode Error: {e}")
                print(f"Response content: {response.text[:200]}...")
        elif response.status_code == 403:
            print("❌ Authentication required (403 Forbidden)")
            print("This means the API is working but you need to be logged in")
        elif response.status_code == 404:
            print("❌ Server not found (404)")
            print("Check if the server ID is correct")
        else:
            print(f"❌ HTTP Error: {response.status_code}")
            print(f"Response content: {response.text[:200]}...")
            
    except requests.exceptions.ConnectionError:
        print("❌ Connection Error: Cannot connect to server")
        print("Check if the server is running and accessible")
    except requests.exceptions.Timeout:
        print("❌ Timeout Error: Request timed out")
    except requests.exceptions.RequestException as e:
        print(f"❌ Request Error: {e}")
    
    return False

def test_server_health(base_url):
    """Test basic server health"""
    print(f"Testing server health at: {base_url}")
    print("-" * 30)
    
    try:
        response = requests.get(base_url, timeout=5)
        print(f"Server response: {response.status_code}")
        if response.status_code == 200:
            print("✅ Server is accessible")
            return True
        else:
            print(f"⚠️  Server returned status: {response.status_code}")
            return False
    except requests.exceptions.RequestException as e:
        print(f"❌ Cannot access server: {e}")
        return False

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python test_deployed_server.py <base_url> [server_id]")
        print("Example: python test_deployed_server.py http://your-server.com 681e81fe-6353-49cc-ae36-b7e5e4aabb5f")
        sys.exit(1)
    
    base_url = sys.argv[1].rstrip('/')
    server_id = sys.argv[2] if len(sys.argv) > 2 else "681e81fe-6353-49cc-ae36-b7e5e4aabb5f"
    
    print("🔍 ActMon Deployed Server Test")
    print("=" * 50)
    
    # Test server health
    if test_server_health(base_url):
        # Test API
        test_api_endpoint(base_url, server_id)
    else:
        print("\n❌ Cannot access server. Check:")
        print("  - Server is running")
        print("  - URL is correct")
        print("  - Network connectivity")
        print("  - Firewall settings") 