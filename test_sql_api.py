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

def test_sql_api():
    print("🧪 Testing SQL Statements API...")
    
    # Get the first active server
    server = DatabaseServer.objects.filter(is_active=True).first()
    if not server:
        print("❌ No active servers found")
        return
    
    print(f"🎯 Testing with server: {server.name} (ID: {server.id})")
    
    # Test the API endpoint
    try:
        from django.test import Client
        from django.contrib.auth.models import User
        
        # Create a test client
        client = Client()
        
        # Create a test user and login
        from monitoring.models import User
        user, created = User.objects.get_or_create(
            username='testuser',
            defaults={'email': 'test@example.com'}
        )
        if created:
            user.set_password('testpass')
            user.save()
        
        client.login(username='testuser', password='testpass')
        
        # Make the API call
        url = f'/database/servers/{server.id}/top-sql-statements-data/'
        response = client.get(url)
        
        print(f"📡 API Response Status: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print(f"✅ API Response: {json.dumps(data, indent=2)}")
            
            if data.get('sql_statements'):
                print(f"\n📊 Found {len(data['sql_statements'])} time periods")
                for period in data['sql_statements'][:2]:  # Show first 2 periods
                    print(f"\n⏰ Period: {period['period']}")
                    print(f"📋 SQL Statements: {len(period['sql_statements'])}")
                    for i, stmt in enumerate(period['sql_statements'][:3]):  # Show first 3 statements
                        print(f"  {i+1}. Hash: {stmt['sql_hash']}")
                        print(f"     Avg Time: {stmt['avg_elapsed_time']}ms")
                        print(f"     Query: {stmt['query_text'][:50]}...")
            else:
                print("❌ No SQL statements data in response")
        else:
            print(f"❌ API Error: {response.content.decode()}")
            
    except Exception as e:
        print(f"💥 Error testing API: {e}")

if __name__ == "__main__":
    test_sql_api() 