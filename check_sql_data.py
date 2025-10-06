#!/usr/bin/env python
import os
import sys
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from database_monitoring.models import DatabaseServer, SQLStatementStats
from django.utils import timezone
from datetime import timedelta

print("=== SQL Statement Data Collection Status ===")
print()

servers = DatabaseServer.objects.filter(is_active=True)

for server in servers:
    print(f"Server: {server.name} ({server.hostname})")
    
    # Check total records
    total_records = SQLStatementStats.objects.filter(server=server).count()
    print(f"  Total SQL statement records: {total_records}")
    
    # Check records in last 1 hour
    one_hour_ago = timezone.now() - timedelta(hours=1)
    recent_records = SQLStatementStats.objects.filter(
        server=server, 
        collected_at__gte=one_hour_ago
    ).count()
    print(f"  Records in last 1 hour: {recent_records}")
    
    # Check last collection time
    latest_record = SQLStatementStats.objects.filter(server=server).order_by('-collected_at').first()
    if latest_record:
        print(f"  Last collection time: {latest_record.collected_at}")
        time_diff = timezone.now() - latest_record.collected_at
        print(f"  Time since last collection: {time_diff}")
    else:
        print(f"  Last collection time: No records found")
    
    print() 