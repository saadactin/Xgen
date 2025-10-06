#!/usr/bin/env python
"""
Debug script to test API endpoints and identify issues on deployed server
"""
import os
import sys
import django
import json
import requests
from datetime import datetime, timedelta

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from database_monitoring.models import DatabaseServer, SQLServerMetricHistory
from django.contrib.auth import get_user_model
from django.test import RequestFactory
from database_monitoring.views.monitoring_charts_views import cpu_monitoring_api

def test_local_api():
    """Test the API locally using Django test client"""
    print("=== Testing Local API ===")
    
    User = get_user_model()
    user = User.objects.first()
    
    if not user:
        print("❌ No users found in database")
        return
    
    print(f"✅ Using user: {user.username}")
    
    # Get all servers
    servers = DatabaseServer.objects.all()
    print(f"✅ Found {servers.count()} servers")
    
    for server in servers:
        print(f"\n--- Testing Server: {server.name} (ID: {server.id}) ---")
        
        # Check if server has data
        records = SQLServerMetricHistory.objects.filter(server=server)
        print(f"📊 Records count: {records.count()}")
        
        if records.exists():
            latest = records.order_by('-timestamp').first()
            print(f"📅 Latest record: {latest.timestamp}")
        else:
            print("⚠️  No metric records found for this server")
            continue
        
        # Test API
        try:
            rf = RequestFactory()
            request = rf.get('/')
            request.user = user
            
            response = cpu_monitoring_api(request, server.id)
            data = json.loads(response.content)
            
            print(f"🔗 API Status: {response.status_code}")
            print(f"✅ Success: {data.get('success')}")
            print(f"📊 Data points: {len(data.get('timestamps', []))}")
            print(f"📅 Latest timestamp: {data.get('timestamps', [])[-1] if data.get('timestamps') else 'None'}")
            
            if not data.get('success'):
                print(f"❌ Error: {data.get('error', 'Unknown error')}")
                print(f"📝 Message: {data.get('message', 'No message')}")
            
        except Exception as e:
            print(f"❌ API Error: {str(e)}")

def test_remote_api(base_url, server_id):
    """Test the API on a remote server"""
    print(f"\n=== Testing Remote API: {base_url} ===")
    
    url = f"{base_url}/database_monitoring/sqlserver/{server_id}/cpu-monitoring/"
    timestamp = int(datetime.now().timestamp() * 1000)
    url_with_cache = f"{url}?_t={timestamp}&cache={timestamp}"
    
    print(f"🔗 Testing URL: {url_with_cache}")
    
    try:
        response = requests.get(url_with_cache, timeout=30)
        print(f"📡 Response Status: {response.status_code}")
        print(f"📡 Response Headers: {dict(response.headers)}")
        
        if response.status_code == 200:
            try:
                data = response.json()
                print(f"✅ Success: {data.get('success')}")
                print(f"📊 Data points: {len(data.get('timestamps', []))}")
                print(f"📅 Latest timestamp: {data.get('timestamps', [])[-1] if data.get('timestamps') else 'None'}")
                
                if not data.get('success'):
                    print(f"❌ Error: {data.get('error', 'Unknown error')}")
                    print(f"📝 Message: {data.get('message', 'No message')}")
                
                return data
            except json.JSONDecodeError as e:
                print(f"❌ JSON Decode Error: {str(e)}")
                print(f"📄 Response content: {response.text[:500]}...")
        else:
            print(f"❌ HTTP Error: {response.status_code}")
            print(f"📄 Response content: {response.text[:500]}...")
            
    except requests.exceptions.RequestException as e:
        print(f"❌ Request Error: {str(e)}")
    
    return None

def check_server_health():
    """Check overall server health"""
    print("\n=== Server Health Check ===")
    
    # Check database connection
    try:
        server_count = DatabaseServer.objects.count()
        print(f"✅ Database connection: OK ({server_count} servers)")
    except Exception as e:
        print(f"❌ Database connection failed: {str(e)}")
        return
    
    # Check metric data
    try:
        total_records = SQLServerMetricHistory.objects.count()
        print(f"✅ Metric records: {total_records}")
        
        if total_records > 0:
            latest_record = SQLServerMetricHistory.objects.order_by('-timestamp').first()
            print(f"✅ Latest metric: {latest_record.timestamp}")
            
            # Check if data is recent (within last hour)
            one_hour_ago = datetime.now() - timedelta(hours=1)
            recent_records = SQLServerMetricHistory.objects.filter(timestamp__gte=one_hour_ago).count()
            print(f"✅ Recent records (last hour): {recent_records}")
        else:
            print("⚠️  No metric records found")
            
    except Exception as e:
        print(f"❌ Metric data check failed: {str(e)}")

if __name__ == "__main__":
    print("🔍 ActMon API Debug Tool")
    print("=" * 50)
    
    # Check server health
    check_server_health()
    
    # Test local API
    test_local_api()
    
    # Test remote API if URL provided
    if len(sys.argv) > 1:
        base_url = sys.argv[1]
        server_id = sys.argv[2] if len(sys.argv) > 2 else None
        
        if server_id:
            test_remote_api(base_url, server_id)
        else:
            print(f"\nUsage: python debug_api.py <base_url> [server_id]")
            print(f"Example: python debug_api.py http://your-server.com 681e81fe-6353-49cc-ae36-b7e5e4aabb5f")
    else:
        print(f"\nTo test remote API, run:")
        print(f"python debug_api.py <base_url> [server_id]")
        print(f"Example: python debug_api.py http://your-server.com 681e81fe-6353-49cc-ae36-b7e5e4aabb5f") 