#!/usr/bin/env python
import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from database_monitoring.models import SQLStatementStats, DatabaseServer

def check_sql_stats():
    print("🔍 Checking SQLStatementStats data...")
    
    total_records = SQLStatementStats.objects.count()
    print(f"📊 Total SQLStatementStats records: {total_records}")
    
    if total_records > 0:
        print("\n📋 Sample records:")
        for stat in SQLStatementStats.objects.all()[:5]:
            print(f"  SQL Hash: {stat.sql_hash}")
            print(f"  Avg Elapsed Time: {stat.avg_elapsed_time_sec}ms")
            print(f"  Query Text: {stat.query_text[:100]}...")
            print(f"  Server: {stat.server.name}")
            print(f"  Collected At: {stat.collected_at}")
            print("  ---")
    else:
        print("❌ No SQLStatementStats records found")
        
        # Check if we have servers
        servers = DatabaseServer.objects.filter(is_active=True)
        print(f"\n🔍 Found {servers.count()} active servers:")
        for server in servers:
            print(f"  - {server.name}")

if __name__ == "__main__":
    check_sql_stats() 