#!/usr/bin/env python3
"""
Test the view response for MongoDB to see what template and data is being used
"""

import os
import sys
import django

# Setup Django FIRST
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

# Now import Django modules
from django.test import RequestFactory
from django.contrib.auth.models import AnonymousUser
from database_monitoring.models import DatabaseServer
from database_monitoring.views.multi_database_views import multi_database_detailed_view
from django.contrib.auth import get_user_model

User = get_user_model()

def test_mongodb_view():
    """Test MongoDB view response"""
    print("🔍 Testing MongoDB View Response")
    print("=" * 50)
    
    # Find MongoDB server
    mongo_server = DatabaseServer.objects.filter(database_type__name='mongodb').first()
    if not mongo_server:
        print("❌ No MongoDB server found")
        return
    
    print(f"📍 Testing server: {mongo_server.name} (ID: {mongo_server.id})")
    
    # Create a mock request
    factory = RequestFactory()
    request = factory.get(f'/database/detailed-instance/{mongo_server.id}/')
    
    # Set up the user (you need to be logged in)
    admin_user = User.objects.first()
    request.user = admin_user
    
    try:
        # Call the view
        response = multi_database_detailed_view(request, mongo_server.id)
        
        print(f"✅ View executed successfully")
        print(f"   - Response status: {response.status_code}")
        print(f"   - Content type: {response.get('Content-Type', 'Not set')}")
        
        # Check if it's using the right template by looking for MongoDB-specific content
        content = response.content.decode('utf-8')
        
        # Look for MongoDB-specific indicators
        if 'mongodb-icon' in content:
            print("✅ MongoDB-specific template is being used")
        elif 'mysql-icon' in content:
            print("❌ MySQL template is being used instead!")
        elif 'sqlserver_detail' in content:
            print("❌ SQL Server template is being used instead!")
        elif 'database_monitoring/mongodb_detailed_instance.html' in content:
            print("✅ MongoDB template referenced")
        else:
            print("⚠️ Template type unclear")
        
        # Look for specific MongoDB content
        mongodb_indicators = [
            'MongoDB Database',
            'fa-leaf',  # MongoDB icon
            'Replica Set',
            'Operations',
            'WiredTiger'
        ]
        
        found_indicators = []
        for indicator in mongodb_indicators:
            if indicator in content:
                found_indicators.append(indicator)
        
        print(f"   - MongoDB indicators found: {found_indicators}")
        
        # Look for metrics data
        if 'metrics_summary' in content:
            print("✅ Metrics summary data is present")
        else:
            print("❌ No metrics summary data found")
        
        return True
        
    except Exception as e:
        print(f"❌ Error testing view: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_mysql_view():
    """Test MySQL view response"""
    print("\n🔍 Testing MySQL View Response")
    print("=" * 50)
    
    # Find MySQL server
    mysql_server = DatabaseServer.objects.filter(database_type__name='mysql').first()
    if not mysql_server:
        print("❌ No MySQL server found")
        return
    
    print(f"📍 Testing server: {mysql_server.name} (ID: {mysql_server.id})")
    
    # Create a mock request
    factory = RequestFactory()
    request = factory.get(f'/database/detailed-instance/{mysql_server.id}/')
    
    # Set up the user (you need to be logged in)
    admin_user = User.objects.first()
    request.user = admin_user
    
    try:
        # Call the view
        response = multi_database_detailed_view(request, mysql_server.id)
        
        print(f"✅ View executed successfully")
        print(f"   - Response status: {response.status_code}")
        
        # Check if it's using the right template by looking for MySQL-specific content
        content = response.content.decode('utf-8')
        
        # Look for MySQL-specific indicators
        mysql_indicators = [
            'MySQL Database',
            'fa-mysql',  # MySQL icon
            'InnoDB',
            'Buffer Pool',
            'Replication'
        ]
        
        found_indicators = []
        for indicator in mysql_indicators:
            if indicator in content:
                found_indicators.append(indicator)
        
        print(f"   - MySQL indicators found: {found_indicators}")
        
        if 'mysql-icon' in content:
            print("✅ MySQL-specific template is being used")
        else:
            print("❌ MySQL-specific template NOT being used")
        
        return True
        
    except Exception as e:
        print(f"❌ Error testing view: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == '__main__':
    test_mongodb_view()
    test_mysql_view()