#!/usr/bin/env python3
"""
Test script to check user wait stats data and collection
"""

import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from django.utils import timezone
from datetime import timedelta
from database_monitoring.models import DatabaseServer, SQLUserWaitStats
from database_monitoring.utils import SQLServerConnector

def test_user_wait_stats():
    print("🔍 Testing SQL User Wait Stats Collection")
    print("=" * 50)
    
    # Check if we have active servers
    servers = DatabaseServer.objects.filter(is_active=True)
    print(f"📊 Found {servers.count()} active servers")
    
    if not servers.exists():
        print("❌ No active servers found")
        return
    
    # Check existing user wait stats data
    total_records = SQLUserWaitStats.objects.count()
    print(f"📋 Total SQLUserWaitStats records: {total_records}")
    
    if total_records > 0:
        # Show recent data
        recent_records = SQLUserWaitStats.objects.order_by('-collected_at')[:5]
        print(f"\n📅 Recent user wait stats records:")
        for record in recent_records:
            print(f"  - {record.login_name} | {record.wait_type} | {record.avg_wait_time_ms:.2f}ms | {record.collected_at}")
        
        # Check data from last 24 hours
        day_ago = timezone.now() - timedelta(hours=24)
        recent_count = SQLUserWaitStats.objects.filter(collected_at__gte=day_ago).count()
        print(f"\n📈 Records in last 24 hours: {recent_count}")
        
        # Check data from last hour
        hour_ago = timezone.now() - timedelta(hours=1)
        recent_hour_count = SQLUserWaitStats.objects.filter(collected_at__gte=hour_ago).count()
        print(f"📈 Records in last hour: {recent_hour_count}")
        
        # Check 10-minute intervals
        ten_min_ago = timezone.now() - timedelta(minutes=10)
        recent_ten_min_count = SQLUserWaitStats.objects.filter(collected_at__gte=ten_min_ago).count()
        print(f"📈 Records in last 10 minutes: {recent_ten_min_count}")
        
        # Show unique users and wait types
        unique_users = SQLUserWaitStats.objects.values_list('login_name', flat=True).distinct().count()
        unique_wait_types = SQLUserWaitStats.objects.values_list('wait_type', flat=True).distinct().count()
        print(f"👥 Unique users: {unique_users}")
        print(f"⏱️  Unique wait types: {unique_wait_types}")
        
    else:
        print("❌ No user wait stats records found")
    
    # Test collection for each server
    print(f"\n🔄 Testing user wait stats collection...")
    for server in servers:
        print(f"\n📊 Testing server: {server.name}")
        try:
            connector = SQLServerConnector(server)
            
            # Test connection first
            success, message = connector.test_connection()
            if not success:
                print(f"  ❌ Connection failed: {message}")
                continue
            
            print(f"  ✅ Connection successful")
            
            # Collect user wait stats
            result = connector.collect_sql_user_wait_stats()
            if result > 0:
                print(f"  ✅ Collected {result} user wait stats records")
            else:
                print(f"  ⚠️  No user wait stats collected (this might be normal if no active requests)")
                
        except Exception as e:
            print(f"  ❌ Error: {str(e)}")
    
    print(f"\n🎯 Summary:")
    print(f"  - Active servers: {servers.count()}")
    print(f"  - Total records: {total_records}")
    if total_records > 0:
        print(f"  - Records in last hour: {recent_hour_count}")
        print(f"  - Records in last 10 minutes: {recent_ten_min_count}")
        print(f"  - Unique users: {unique_users}")
        print(f"  - Unique wait types: {unique_wait_types}")
    
    print(f"\n💡 To start continuous collection every 10 minutes:")
    print(f"   Run: python manage.py start_continuous_collections")
    print(f"   Or: python manage.py collect_sql_user_wait_stats --continuous")

if __name__ == "__main__":
    test_user_wait_stats() 