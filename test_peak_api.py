#!/usr/bin/env python
import os
import sys
import django
import requests
import json

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from database_monitoring.models import DatabaseServer
from database_monitoring.views.ml_views import get_peak_period_analysis

def test_peak_api():
    """Test the peak analysis API directly"""
    print("🔍 Testing Peak Analysis API (with time zone fix)...")
    
    # Get the first available server
    servers = DatabaseServer.objects.filter(is_active=True)
    if not servers:
        print("❌ No active servers found")
        return
    
    server = servers.first()
    print(f"📊 Testing with server: {server.name} (ID: {server.id})")
    
    # Test the backend function directly
    print("\n🔍 Testing backend function directly...")
    try:
        result = get_peak_period_analysis(server)
        print(f"✅ Backend function result:")
        print(f"   Error: {result.get('error', 'None')}")
        print(f"   Total peak periods found: {result.get('total_peak_periods_found', 0)}")
        print(f"   Peak analysis count: {len(result.get('peak_analysis', []))}")
        print(f"   Thresholds: {result.get('thresholds', {})}")
        
        if result.get('peak_analysis'):
            print(f"\n📋 Sample peak analysis:")
            for i, peak in enumerate(result['peak_analysis'][:3]):
                print(f"   Peak {i+1}: {peak['peak_time']} - CPU: {peak['cpu_usage']}%, Memory: {peak['memory_usage']}%")
                print(f"   Types: {peak['peak_types']}")
                print(f"   Queries found: {peak['total_queries_during_peak']}")
                print(f"   Query: {peak['max_time_query']['query_text'][:100]}...")
                if peak['probability_analysis']['overall_cause_probability'] > 0:
                    print(f"   Probability: {peak['probability_analysis']['overall_cause_probability']}%")
                print()
        else:
            print("❌ No peak analysis data returned")
            
    except Exception as e:
        print(f"❌ Error in backend function: {str(e)}")
        import traceback
        traceback.print_exc()
    
    # Test the API endpoint (if server is running)
    print(f"\n🔍 Testing API endpoint...")
    try:
        # Try to call the API endpoint
        url = f"http://localhost:8000/database/ml/{server.id}/peak-analysis/"
        print(f"   Calling URL: {url}")
        
        response = requests.get(url, timeout=10)
        print(f"   Response status: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print(f"   API Response:")
            print(f"     Error: {data.get('error', 'None')}")
            print(f"     Total peak periods found: {data.get('total_peak_periods_found', 0)}")
            print(f"     Peak analysis count: {len(data.get('peak_analysis', []))}")
            print(f"     Thresholds: {data.get('thresholds', {})}")
        else:
            print(f"   ❌ API returned status {response.status_code}")
            print(f"   Response text: {response.text[:200]}...")
            
    except requests.exceptions.ConnectionError:
        print("   ❌ Could not connect to API (server not running on localhost:8000)")
    except Exception as e:
        print(f"   ❌ Error calling API: {str(e)}")
    
    print(f"\n✅ Test completed!")

if __name__ == "__main__":
    test_peak_api() 