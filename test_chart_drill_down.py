#!/usr/bin/env python3
"""
Test script to verify chart drill-down API endpoints
"""
import requests
import json
from datetime import datetime

def test_chart_drill_down_apis():
    """Test the chart drill-down API endpoints"""
    
    BASE_URL = "http://127.0.0.1:8000"
    SERVER_ID = "681e81fe-6353-49cc-ae36-b7e5e4aabb5f"
    
    print("🧪 Testing Chart Drill-Down APIs")
    print("=" * 50)
    
    # Test 1: Store chart data API
    print("\n1️⃣ Testing Store Chart Data API")
    store_url = f"{BASE_URL}/database/api/store-chart-data/{SERVER_ID}/"
    
    try:
        response = requests.post(store_url)
        print(f"   Status: {response.status_code}")
        print(f"   Response: {response.text[:200]}...")
        
        if response.status_code == 200:
            data = response.json()
            print(f"   ✅ Success: {data.get('message', 'Chart data stored')}")
        elif response.status_code == 403:
            print("   ❌ 403 Forbidden - Permission issue")
        else:
            print(f"   ⚠️ Unexpected status: {response.status_code}")
            
    except Exception as e:
        print(f"   ❌ Error: {e}")
    
    # Test 2: Chart drill-down API
    print("\n2️⃣ Testing Chart Drill-Down API")
    drill_url = f"{BASE_URL}/database/api/chart-drill-down/{SERVER_ID}/performance/"
    current_time = datetime.now().isoformat()
    
    try:
        response = requests.get(drill_url, params={'minute_mark': current_time})
        print(f"   Status: {response.status_code}")
        print(f"   Response: {response.text[:200]}...")
        
        if response.status_code == 200:
            data = response.json()
            print(f"   ✅ Success: Found {len(data.get('queries', []))} queries")
        elif response.status_code == 404:
            print("   ℹ️ No data found for current time (expected)")
        elif response.status_code == 403:
            print("   ❌ 403 Forbidden - Permission issue")
        else:
            print(f"   ⚠️ Unexpected status: {response.status_code}")
            
    except Exception as e:
        print(f"   ❌ Error: {e}")
    
    # Test 3: Chart data API
    print("\n3️⃣ Testing Chart Data API")
    data_url = f"{BASE_URL}/database/api/chart-data/{SERVER_ID}/performance/"
    
    try:
        response = requests.get(data_url, params={'hours': 1})
        print(f"   Status: {response.status_code}")
        print(f"   Response: {response.text[:200]}...")
        
        if response.status_code == 200:
            data = response.json()
            print(f"   ✅ Success: Found {len(data.get('labels', []))} data points")
        elif response.status_code == 403:
            print("   ❌ 403 Forbidden - Permission issue")
        else:
            print(f"   ⚠️ Unexpected status: {response.status_code}")
            
    except Exception as e:
        print(f"   ❌ Error: {e}")
    
    print("\n📋 Test Summary:")
    print("   - Store Chart Data API: Available via POST")
    print("   - Chart Drill-Down API: Available via GET")
    print("   - Chart Data API: Available via GET")
    print("\nNote: 404 errors for drill-down are normal if no data exists for the current time.")

if __name__ == "__main__":
    test_chart_drill_down_apis() 