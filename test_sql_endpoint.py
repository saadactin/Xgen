#!/usr/bin/env python
import requests
import json

# Test the SQL statements endpoint
url = "http://localhost:8000/database/top-sql-statements-data/681e81fe-6353-49cc-ae36-b7e5e4aabb5f/"

try:
    response = requests.get(url)
    print(f"Status Code: {response.status_code}")
    print(f"Response Headers: {dict(response.headers)}")
    print(f"Response Text: {response.text[:500]}...")  # First 500 chars
    
    if response.status_code == 200:
        try:
            data = response.json()
            print(f"JSON Response: {json.dumps(data, indent=2)[:1000]}...")
        except json.JSONDecodeError as e:
            print(f"JSON Decode Error: {e}")
    else:
        print(f"Error Response: {response.text}")
        
except requests.exceptions.RequestException as e:
    print(f"Request Error: {e}") 