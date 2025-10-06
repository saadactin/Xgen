#!/usr/bin/env python3
"""
Test script for MySQL and MongoDB monitoring functionality
This script creates sample database servers and tests the monitoring capabilities.
"""

import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from database_monitoring.models import DatabaseType, DatabaseServer
from database_monitoring.utils import get_database_connector
from django.contrib.auth import get_user_model

User = get_user_model()

def create_sample_mysql_server():
    """Create a sample MySQL server for testing"""
    try:
        mysql_type = DatabaseType.objects.get(name='mysql')
        admin_user = User.objects.first()  # Get the first admin user
        
        if not admin_user:
            print("❌ No admin user found. Please create a user first.")
            return None
            
        # Create a MySQL server (you can modify these values for actual MySQL server)
        mysql_server, created = DatabaseServer.objects.get_or_create(
            hostname='localhost',
            port=3306,
            database_type=mysql_type,
            defaults={
                'name': 'Test MySQL Server',
                'username': 'root',  # Change to your MySQL username
                'password': 'password',  # Change to your MySQL password  
                'environment': 'testing',
                'location': 'Local Development',
                'description': 'Test MySQL server for monitoring',
                'created_by': admin_user,
            }
        )
        
        if created:
            print(f"✅ Created MySQL server: {mysql_server.name}")
        else:
            print(f"📍 MySQL server already exists: {mysql_server.name}")
            
        return mysql_server
        
    except DatabaseType.DoesNotExist:
        print("❌ MySQL database type not found")
        return None
    except Exception as e:
        print(f"❌ Error creating MySQL server: {e}")
        return None

def create_sample_mongodb_server():
    """Create a sample MongoDB server for testing"""
    try:
        mongodb_type = DatabaseType.objects.get(name='mongodb')
        admin_user = User.objects.first()  # Get the first admin user
        
        if not admin_user:
            print("❌ No admin user found. Please create a user first.")
            return None
            
        # Create a MongoDB server (you can modify these values for actual MongoDB server)
        mongodb_server, created = DatabaseServer.objects.get_or_create(
            hostname='localhost',
            port=27017,
            database_type=mongodb_type,
            defaults={
                'name': 'Test MongoDB Server',
                'username': '',  # Leave empty if no auth, or set your MongoDB username
                'password': '',  # Leave empty if no auth, or set your MongoDB password
                'environment': 'testing',
                'location': 'Local Development',
                'description': 'Test MongoDB server for monitoring',
                'created_by': admin_user,
            }
        )
        
        if created:
            print(f"✅ Created MongoDB server: {mongodb_server.name}")
        else:
            print(f"📍 MongoDB server already exists: {mongodb_server.name}")
            
        return mongodb_server
        
    except DatabaseType.DoesNotExist:
        print("❌ MongoDB database type not found")
        return None
    except Exception as e:
        print(f"❌ Error creating MongoDB server: {e}")
        return None

def test_mysql_connection(server):
    """Test MySQL server connection"""
    print(f"\n🔍 Testing MySQL connection for {server.name}...")
    try:
        connector = get_database_connector(server)
        success, message = connector.test_connection()
        
        if success:
            print(f"✅ MySQL Connection Test: {message}")
            return True
        else:
            print(f"❌ MySQL Connection Test: {message}")
            return False
            
    except Exception as e:
        print(f"❌ Error testing MySQL connection: {e}")
        return False

def test_mongodb_connection(server):
    """Test MongoDB server connection"""
    print(f"\n🔍 Testing MongoDB connection for {server.name}...")
    try:
        connector = get_database_connector(server)
        success, message = connector.test_connection()
        
        if success:
            print(f"✅ MongoDB Connection Test: {message}")
            return True
        else:
            print(f"❌ MongoDB Connection Test: {message}")
            return False
            
    except Exception as e:
        print(f"❌ Error testing MongoDB connection: {e}")
        return False

def test_mysql_metrics_collection(server):
    """Test MySQL metrics collection"""
    print(f"\n📊 Testing MySQL metrics collection for {server.name}...")
    try:
        connector = get_database_connector(server)
        metrics = connector.collect_metrics()
        
        if metrics:
            print(f"✅ MySQL metrics collected successfully!")
            print(f"   - Threads Connected: {metrics.threads_connected}")
            print(f"   - Max Connections: {metrics.max_connections}")
            print(f"   - Slow Queries: {metrics.slow_queries}")
            print(f"   - Buffer Pool Hit Ratio: {(metrics.innodb_buffer_pool_read_requests - metrics.innodb_buffer_pool_reads) / max(metrics.innodb_buffer_pool_read_requests, 1) * 100:.2f}%")
            return True
        else:
            print("❌ Failed to collect MySQL metrics")
            return False
            
    except Exception as e:
        print(f"❌ Error collecting MySQL metrics: {e}")
        return False

def test_mongodb_metrics_collection(server):
    """Test MongoDB metrics collection"""
    print(f"\n📊 Testing MongoDB metrics collection for {server.name}...")
    try:
        connector = get_database_connector(server)
        metrics = connector.collect_metrics()
        
        if metrics:
            print(f"✅ MongoDB metrics collected successfully!")
            print(f"   - Current Connections: {metrics.current_connections}")
            print(f"   - Available Connections: {metrics.available_connections}")
            print(f"   - Resident Memory: {metrics.resident_memory_mb}MB")
            print(f"   - Data Size: {metrics.data_size_mb:.2f}MB")
            print(f"   - Insert Operations: {metrics.insert_operations}")
            print(f"   - Query Operations: {metrics.query_operations}")
            return True
        else:
            print("❌ Failed to collect MongoDB metrics")
            return False
            
    except Exception as e:
        print(f"❌ Error collecting MongoDB metrics: {e}")
        return False

def main():
    """Main test function"""
    print("🚀 Testing MySQL and MongoDB Monitoring Functionality")
    print("=" * 60)
    
    # Create sample servers
    print("\n📝 Creating sample database servers...")
    mysql_server = create_sample_mysql_server()
    mongodb_server = create_sample_mongodb_server()
    
    if not mysql_server and not mongodb_server:
        print("❌ No servers created. Exiting.")
        return
    
    # Test connections
    mysql_connected = False
    mongodb_connected = False
    
    if mysql_server:
        mysql_connected = test_mysql_connection(mysql_server)
    
    if mongodb_server:
        mongodb_connected = test_mongodb_connection(mongodb_server)
    
    # Test metrics collection (only if connected)
    print("\n" + "=" * 60)
    print("📊 Testing Metrics Collection")
    
    if mysql_server and mysql_connected:
        test_mysql_metrics_collection(mysql_server)
    elif mysql_server:
        print("\n⏭️ Skipping MySQL metrics collection (connection failed)")
    
    if mongodb_server and mongodb_connected:
        test_mongodb_metrics_collection(mongodb_server)
    elif mongodb_server:
        print("\n⏭️ Skipping MongoDB metrics collection (connection failed)")
    
    # Summary
    print("\n" + "=" * 60)
    print("📋 Test Summary:")
    
    if mysql_server:
        status = "✅ Connected" if mysql_connected else "❌ Connection Failed"
        print(f"   MySQL Server ({mysql_server.hostname}:{mysql_server.port}): {status}")
        print(f"   Access URL: http://localhost:8000/database/detailed-instance/{mysql_server.id}/")
    
    if mongodb_server:
        status = "✅ Connected" if mongodb_connected else "❌ Connection Failed"
        print(f"   MongoDB Server ({mongodb_server.hostname}:{mongodb_server.port}): {status}")
        print(f"   Access URL: http://localhost:8000/database/detailed-instance/{mongodb_server.id}/")
    
    print("\n💡 To test with your actual databases:")
    print("   1. Update the connection details in this script")
    print("   2. Ensure your MySQL/MongoDB servers are running")
    print("   3. Run this script again")
    print("\n🌐 Dashboard URL: http://localhost:8000/database/")

if __name__ == '__main__':
    main()