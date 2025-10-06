#!/usr/bin/env python3
"""
Test script to check program stats data and collection
"""

import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from django.utils import timezone
from datetime import timedelta
from database_monitoring.models import DatabaseServer, SQLProgramStats
from database_monitoring.utils import SQLServerConnector

def test_program_stats():
    print("🔍 Testing SQL Program Stats Collection")
    print("=" * 50)
    
    # Check if we have active servers
    servers = DatabaseServer.objects.filter(is_active=True)
    print(f"📊 Found {servers.count()} active servers")
    
    if not servers.exists():
        print("❌ No active servers found")
        return
    
    # Check existing program stats data
    total_records = SQLProgramStats.objects.count()
    print(f"📋 Total SQLProgramStats records: {total_records}")
    
    if total_records > 0:
        # Show recent data
        recent_records = SQLProgramStats.objects.order_by('-collected_at')[:5]
        print(f"\n📅 Recent program stats records:")
        for record in recent_records:
            print(f"  - {record.program_name} | {record.cpu_time_sec:.2f}s | {record.collected_at}")
        
        # Check data from last 24 hours
        day_ago = timezone.now() - timedelta(hours=24)
        recent_count = SQLProgramStats.objects.filter(collected_at__gte=day_ago).count()
        print(f"\n📈 Records in last 24 hours: {recent_count}")
        
        # Check data from last hour
        hour_ago = timezone.now() - timedelta(hours=1)
        recent_hour_count = SQLProgramStats.objects.filter(collected_at__gte=hour_ago).count()
        print(f"📈 Records in last hour: {recent_hour_count}")
        
        # Check 10-minute intervals
        ten_min_ago = timezone.now() - timedelta(minutes=10)
        recent_ten_min_count = SQLProgramStats.objects.filter(collected_at__gte=ten_min_ago).count()
        print(f"📈 Records in last 10 minutes: {recent_ten_min_count}")
        
    else:
        print("❌ No program stats records found")
    
    # Test collection for each server
    print(f"\n🔄 Testing program stats collection...")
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
            
            # Collect program stats
            result = connector.collect_sql_program_stats()
            if result > 0:
                print(f"  ✅ Collected {result} program stats records")
            else:
                print(f"  ⚠️  No program stats collected (this might be normal if no user processes)")
                
        except Exception as e:
            print(f"  ❌ Error: {str(e)}")
    
    print(f"\n🎯 Summary:")
    print(f"  - Active servers: {servers.count()}")
    print(f"  - Total records: {total_records}")
    if total_records > 0:
        print(f"  - Records in last hour: {recent_hour_count}")
        print(f"  - Records in last 10 minutes: {recent_ten_min_count}")
    
    print(f"\n💡 To start continuous collection every 10 minutes:")
    print(f"   Run: python start_program_stats_collection.py")
    print(f"   Or: start_program_stats_collection.bat")

if __name__ == "__main__":
    test_program_stats() 