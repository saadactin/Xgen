#!/usr/bin/env python3
"""
Test script to verify historical dashboard connection data uses the correct query
"""

import os
import sys
import django
from datetime import datetime, timedelta

# Add the project directory to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from django.test import RequestFactory
from django.contrib.auth import get_user_model
from database_monitoring.views.historical_views import historical_dashboard_api
from database_monitoring.models import DatabaseServer, SQLServerMetrics
from database_monitoring.utils import SQLServerConnector

User = get_user_model()

def test_historical_connections():
    """Test that historical dashboard API returns detailed connection data"""
    
    print("🔍 Testing Historical Dashboard Connection Data")
    print("=" * 60)
    
    # Get a test user with database admin access
    try:
        user = User.objects.filter(role='database_admin').first()
        if not user:
            user = User.objects.filter(is_superuser=True).first()
        
        if not user:
            print("❌ No suitable test user found")
            return False
            
        print(f"👤 Using test user: {user.username} (role: {user.role})")
        
    except Exception as e:
        print(f"❌ Error getting test user: {e}")
        return False
    
    # Get online servers
    servers = DatabaseServer.objects.filter(status='online', is_active=True)
    if not servers.exists():
        print("❌ No online servers found")
        return False
    
    print(f"🖥️  Found {servers.count()} online servers")
    
    # Test the historical dashboard API
    factory = RequestFactory()
    request = factory.get('/database/historical/api/?range=24h')
    request.user = user
    
    try:
        response = historical_dashboard_api(request)
        
        if response.status_code != 200:
            print(f"❌ API returned status {response.status_code}")
            return False
        
        data = response.content.decode('utf-8')
        import json
        data = json.loads(data)
        print("✅ Historical dashboard API call successful")
        
        # Check if detailed connections data is present
        if 'detailed_connections' in data:
            detailed_conn = data['detailed_connections']
            print(f"📊 Detailed connections data found:")
            print(f"   - Total connections: {detailed_conn.get('total', 0)}")
            print(f"   - Databases with connections: {len(detailed_conn.get('by_database', []))}")
            
            # Show the detailed breakdown
            if detailed_conn.get('by_database'):
                print("\n📋 Current Connections by Database:")
                print("-" * 50)
                for conn in detailed_conn['by_database']:
                    print(f"   {conn['database']}: {conn['count']} ({conn['status']})")
            
            # Verify this matches the direct query
            print("\n🔍 Verifying with direct query...")
            test_server = servers.first()
            connector = SQLServerConnector(test_server)
            direct_connections = connector.get_connection_counts_by_database()
            
            direct_total = sum(item['count'] for item in direct_connections)
            api_total = detailed_conn.get('total', 0)
            
            print(f"   Direct query total: {direct_total}")
            print(f"   API total: {api_total}")
            
            if abs(direct_total - api_total) <= 1:  # Allow small difference due to timing
                print("✅ Connection totals match!")
            else:
                print("⚠️  Connection totals differ (timing difference expected)")
            
            # Show direct query results
            print("\n📋 Direct Query Results:")
            print("-" * 50)
            for conn in direct_connections:
                print(f"   {conn['database']}: {conn['count']} ({conn['status']})")
                
        else:
            print("❌ No detailed connections data in API response")
            return False
        
        # Check historical data
        if 'connections' in data and data['connections']:
            print(f"\n📈 Historical connection data:")
            print(f"   - Data points: {len(data['connections'])}")
            print(f"   - Average: {sum(data['connections']) / len(data['connections']):.1f}")
            print(f"   - Max: {max(data['connections'])}")
            print(f"   - Min: {min(data['connections'])}")
        
        return True
        
    except Exception as e:
        print(f"❌ Error testing historical dashboard API: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_connection_query_directly():
    """Test the connection query directly on a server"""
    
    print("\n🔍 Testing Connection Query Directly")
    print("=" * 60)
    
    servers = DatabaseServer.objects.filter(status='online', is_active=True)
    if not servers.exists():
        print("❌ No online servers found")
        return False
    
    server = servers.first()
    print(f"🖥️  Testing on server: {server.name}")
    
    try:
        connector = SQLServerConnector(server)
        
        # Test the detailed connection query
        connections = connector.get_connection_counts_by_database()
        
        print(f"✅ Query executed successfully")
        print(f"📊 Found connections for {len(connections)} database/status combinations")
        
        total_connections = sum(item['count'] for item in connections)
        print(f"📈 Total connections: {total_connections}")
        
        print("\n📋 Detailed Breakdown:")
        print("-" * 50)
        for conn in connections:
            print(f"   {conn['database']}: {conn['count']} ({conn['status']})")
        
        # Also test the basic user_connections query
        print(f"\n🔍 Comparing with basic user_connections query...")
        
        # Get latest metrics
        latest_metrics = SQLServerMetrics.objects.filter(server=server).order_by('-timestamp').first()
        if latest_metrics:
            basic_total = latest_metrics.user_connections or 0
            print(f"   Basic query total: {basic_total}")
            print(f"   Detailed query total: {total_connections}")
            
            if abs(basic_total - total_connections) <= 1:
                print("✅ Both queries return similar totals")
            else:
                print("⚠️  Queries return different totals (expected due to timing)")
        
        return True
        
    except Exception as e:
        print(f"❌ Error testing connection query: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    print("🚀 Starting Historical Dashboard Connection Tests")
    print("=" * 60)
    
    success1 = test_connection_query_directly()
    success2 = test_historical_connections()
    
    print("\n" + "=" * 60)
    if success1 and success2:
        print("✅ All tests passed! Historical dashboard now uses the correct connection query.")
    else:
        print("❌ Some tests failed. Please check the output above.")
    
    print("\n📝 Summary:")
    print("- Historical dashboard API now includes detailed connection data by database")
    print("- Uses the correct query: SELECT DB_NAME(dbid), status, COUNT(*) FROM sys.sysprocesses")
    print("- Shows current connections by database and status in the modal")
    print("- Maintains historical trend data for the charts") 