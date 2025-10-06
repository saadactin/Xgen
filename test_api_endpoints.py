#!/usr/bin/env python3
"""
Test script to verify ML API endpoints are working correctly
"""
import os
import sys
import django
import requests
from urllib.parse import urljoin

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from database_monitoring.models import DatabaseServer

def test_ml_endpoints():
    print("🧪 Testing ML API Endpoints")
    print("=" * 50)
    
    # Get a server
    try:
        server = DatabaseServer.objects.first()
        if not server:
            print("❌ No servers found in database")
            return
        print(f"📊 Testing server: {server.name} (ID: {server.id})")
    except Exception as e:
        print(f"❌ Error getting server: {e}")
        return
    
    # Base URL for testing
    base_url = "http://localhost:8000"
    
    # List of ML endpoints to test
    endpoints = [
        f"/database/ml/{server.id}/future-predictions/",
        f"/database/ml/{server.id}/business-metrics/",
        f"/database/ml/{server.id}/technical-metrics/",
        f"/database/ml/{server.id}/forecast/",
        f"/database/ml/{server.id}/anomalies/",
        f"/database/ml/{server.id}/query-analysis/",
        f"/database/ml/{server.id}/capacity-planning/",
        f"/database/ml/{server.id}/model-status/",
    ]
    
    results = []
    
    for endpoint in endpoints:
        url = urljoin(base_url, endpoint)
        print(f"\n🔍 Testing: {endpoint}")
        
        try:
            response = requests.get(url, timeout=10)
            status = response.status_code
            
            if status == 200:
                print(f"✅ {endpoint} - OK (200)")
                try:
                    data = response.json()
                    if 'success' in data:
                        print(f"   📊 Response: {data.get('success', 'Unknown')}")
                    else:
                        print("   📄 Valid JSON response")
                except:
                    print("   📄 Non-JSON response")
            elif status == 404:
                print(f"❌ {endpoint} - NOT FOUND (404)")
            elif status == 500:
                print(f"❌ {endpoint} - SERVER ERROR (500)")
            else:
                print(f"⚠️ {endpoint} - {status}")
            
            results.append((endpoint, status))
            
        except requests.exceptions.RequestException as e:
            print(f"❌ {endpoint} - CONNECTION ERROR: {e}")
            results.append((endpoint, "ERROR"))
    
    # Summary
    print(f"\n📊 SUMMARY")
    print("-" * 30)
    success_count = len([r for r in results if isinstance(r[1], int) and r[1] == 200])
    total_count = len(results)
    
    print(f"✅ Working endpoints: {success_count}/{total_count}")
    
    if success_count < total_count:
        print("\n❌ Failed endpoints:")
        for endpoint, status in results:
            if status != 200:
                print(f"   - {endpoint}: {status}")
    
    print(f"\n🎯 Test completed for server: {server.name}")

if __name__ == "__main__":
    test_ml_endpoints() 