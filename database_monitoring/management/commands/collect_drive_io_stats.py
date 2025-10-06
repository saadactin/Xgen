#!/usr/bin/env python3
"""
Management command to collect drive I/O statistics from SQL Server
"""

import os
import sys
import django
from datetime import datetime, timedelta

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from django.core.management.base import BaseCommand
from django.utils import timezone
from database_monitoring.models import DatabaseServer, SQLDriveIOStats
from database_monitoring.utils import SQLServerConnector
import logging

logger = logging.getLogger(__name__)

class Command(BaseCommand):
    help = 'Collect drive I/O statistics from SQL Server instances'

    def add_arguments(self, parser):
        parser.add_argument(
            '--server-id',
            type=str,
            help='Specific server ID to collect data for (optional)'
        )
        parser.add_argument(
            '--cleanup-old',
            action='store_true',
            help='Clean up old drive I/O statistics (older than 30 days)'
        )

    def handle(self, *args, **options):
        self.stdout.write("🔄 Starting drive I/O statistics collection...")
        
        # Get servers to process
        if options['server_id']:
            try:
                servers = [DatabaseServer.objects.get(id=options['server_id'])]
                self.stdout.write(f"📊 Processing specific server: {servers[0].name}")
            except DatabaseServer.DoesNotExist:
                self.stdout.write(self.style.ERROR(f"❌ Server with ID {options['server_id']} not found"))
                return
        else:
            servers = DatabaseServer.objects.filter(is_active=True)
            self.stdout.write(f"📊 Processing {servers.count()} active servers")
        
        success_count = 0
        total_servers = len(servers)
        
        for server in servers:
            try:
                self.stdout.write(f"\n🔍 Processing server: {server.name}")
                
                # Create connector and get connection
                connector = SQLServerConnector(server)
                conn = connector._get_connection()
                cursor = conn.cursor()
                
                # Execute the drive I/O query with both read and write latency calculation
                drive_io_query = """
                SELECT
                    LEFT(mf.physical_name, 2) AS drive_letter,
                    DB_NAME(vfs.database_id) AS database_name,
                    mf.physical_name,
                    vfs.num_of_reads,
                    vfs.num_of_writes,
                    vfs.io_stall_read_ms,
                    vfs.io_stall_write_ms,
                    vfs.io_stall_read_ms + vfs.io_stall_write_ms AS total_io_stall_ms,
                    CASE 
                        WHEN SUM(vfs.num_of_reads) OVER (PARTITION BY LEFT(mf.physical_name, 2)) = 0 THEN 0 
                        ELSE SUM(vfs.io_stall_read_ms) OVER (PARTITION BY LEFT(mf.physical_name, 2)) * 1.0 / SUM(vfs.num_of_reads) OVER (PARTITION BY LEFT(mf.physical_name, 2))
                    END AS read_latency_ms,
                    CASE 
                        WHEN SUM(vfs.num_of_writes) OVER (PARTITION BY LEFT(mf.physical_name, 2)) = 0 THEN 0 
                        ELSE SUM(vfs.io_stall_write_ms) OVER (PARTITION BY LEFT(mf.physical_name, 2)) * 1.0 / SUM(vfs.num_of_writes) OVER (PARTITION BY LEFT(mf.physical_name, 2))
                    END AS write_latency_ms
                FROM sys.dm_io_virtual_file_stats(NULL, NULL) AS vfs
                JOIN sys.master_files AS mf
                    ON vfs.database_id = mf.database_id AND vfs.file_id = mf.file_id
                ORDER BY total_io_stall_ms DESC
                """
                
                print(f"  🔍 Executing drive I/O query...")
                cursor.execute(drive_io_query)
                query_rows = cursor.fetchall()
                
                print(f"  📋 Processing {len(query_rows)} drive I/O records...")
                
                # Get current 10-minute interval timestamp for collection
                now = timezone.now()
                # Round down to the nearest 10-minute interval
                minute_rounded = (now.minute // 10) * 10
                collection_timestamp = now.replace(minute=minute_rounded, second=0, microsecond=0)
                
                records_created = 0
                
                for row in query_rows:
                    try:
                        drive_letter = str(row[0]) if row[0] else ''
                        database_name = str(row[1]) if row[1] else ''
                        physical_name = str(row[2]) if row[2] else ''
                        num_of_reads = int(row[3]) if row[3] else 0
                        num_of_writes = int(row[4]) if row[4] else 0
                        io_stall_read_ms = float(row[5]) if row[5] else 0.0
                        io_stall_write_ms = float(row[6]) if row[6] else 0.0
                        total_io_stall_ms = float(row[7]) if row[7] else 0.0
                        read_latency_ms = float(row[8]) if row[8] else 0.0
                        write_latency_ms = float(row[9]) if row[9] else 0.0
                        
                        # Create or update the drive I/O stats record
                        drive_stat, created = SQLDriveIOStats.objects.get_or_create(
                            server=server,
                            drive_letter=drive_letter,
                            database_name=database_name,
                            collected_at=collection_timestamp,
                            defaults={
                                'physical_name': physical_name,
                                'num_of_reads': num_of_reads,
                                'num_of_writes': num_of_writes,
                                'io_stall_read_ms': io_stall_read_ms,
                                'io_stall_write_ms': io_stall_write_ms,
                                'total_io_stall_ms': total_io_stall_ms,
                                'read_latency_ms': read_latency_ms,
                                'write_latency_ms': write_latency_ms
                            }
                        )
                        
                        if not created:
                            # Update existing record
                            drive_stat.physical_name = physical_name
                            drive_stat.num_of_reads = num_of_reads
                            drive_stat.num_of_writes = num_of_writes
                            drive_stat.io_stall_read_ms = io_stall_read_ms
                            drive_stat.io_stall_write_ms = io_stall_write_ms
                            drive_stat.total_io_stall_ms = total_io_stall_ms
                            drive_stat.read_latency_ms = read_latency_ms
                            drive_stat.write_latency_ms = write_latency_ms
                            drive_stat.save()
                        
                        records_created += 1
                        
                    except Exception as e:
                        print(f"    ❌ Error processing drive I/O record: {str(e)}")
                        continue
                
                cursor.close()
                conn.close()
                
                print(f"  ✅ Collected {records_created} drive I/O statistics records")
                success_count += 1
                
            except Exception as e:
                self.stdout.write(f"  ❌ Error processing server {server.name}: {str(e)}")
                continue
        
        # Cleanup old records if requested
        if options['cleanup_old']:
            self.cleanup_old_records()
        
        self.stdout.write(f"\n📊 Drive I/O Statistics Collection Summary:")
        self.stdout.write(f"  ✅ Successfully processed: {success_count}/{total_servers} servers")
        
        if success_count > 0:
            self.stdout.write(self.style.SUCCESS(f"\n🎉 Drive I/O statistics collection completed successfully!"))
        else:
            self.stdout.write(self.style.ERROR(f"\n❌ No drive I/O statistics were collected."))

    def cleanup_old_records(self):
        """Clean up drive I/O statistics older than 30 days"""
        cutoff_date = timezone.now() - timedelta(days=30)
        deleted_count, _ = SQLDriveIOStats.objects.filter(collected_at__lt=cutoff_date).delete()
        
        if deleted_count > 0:
            self.stdout.write(f"  🗑️  Cleaned up {deleted_count} old drive I/O records (older than 30 days)")
        else:
            self.stdout.write(f"  ℹ️  No old drive I/O records to clean up") 