#!/usr/bin/env python3
"""
Management command to clean up duplicate DatabaseQuery records
"""
import logging
from django.core.management.base import BaseCommand
from django.db.models import Count

from database_monitoring.models import DatabaseQuery

logger = logging.getLogger(__name__)

class Command(BaseCommand):
    help = 'Clean up duplicate DatabaseQuery records that share the same server and query_hash'

    def add_arguments(self, parser):
        parser.add_argument(
            '--server-id',
            type=str,
            help='Specific server ID to clean duplicates for',
        )
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Show what would be cleaned without actually doing it',
        )

    def handle(self, *args, **options):
        """Clean up duplicate query records"""
        self.stdout.write(
            self.style.WARNING('🧹 Cleaning duplicate DatabaseQuery records...')
        )
        
        # Find duplicates (same server + query_hash)
        base_query = DatabaseQuery.objects.values('server', 'query_hash').annotate(
            count=Count('id')
        ).filter(count__gt=1)
        
        if options['server_id']:
            base_query = base_query.filter(server_id=options['server_id'])
        
        duplicates = list(base_query)
        
        if not duplicates:
            self.stdout.write(
                self.style.SUCCESS('✅ No duplicate records found')
            )
            return
        
        self.stdout.write(f'\n📂 Found {len(duplicates)} sets of duplicate records:')
        
        total_deleted = 0
        
        for duplicate_set in duplicates:
            server_id = duplicate_set['server']
            query_hash = duplicate_set['query_hash']
            count = duplicate_set['count']
            
            # Get all records for this server+query_hash combination
            duplicate_records = DatabaseQuery.objects.filter(
                server_id=server_id,
                query_hash=query_hash
            ).order_by('-last_execution', '-id')  # Keep the most recent one
            
            # Keep the first (most recent) record, delete the rest
            records_to_keep = duplicate_records.first()
            records_to_delete = duplicate_records.exclude(id=records_to_keep.id)
            
            delete_count = records_to_delete.count()
            
            self.stdout.write(
                f'  • Server {str(server_id)[:8]}... Query {query_hash}: {count} records ({delete_count} to delete)'
            )
            
            if not options['dry_run']:
                # Delete the duplicates
                deleted_ids = list(records_to_delete.values_list('id', flat=True))
                records_to_delete.delete()
                total_deleted += delete_count
                
                self.stdout.write(
                    f'    ✅ Deleted {delete_count} duplicate records, kept record ID {records_to_keep.id}'
                )
            else:
                total_deleted += delete_count
                self.stdout.write(
                    f'    🔍 Would delete {delete_count} records, would keep record ID {records_to_keep.id}'
                )
        
        # Summary
        if options['dry_run']:
            self.stdout.write(
                self.style.WARNING(f'\n🔍 DRY RUN: Would delete {total_deleted} duplicate records')
            )
            self.stdout.write('Run without --dry-run to actually clean up duplicates')
        else:
            self.stdout.write(
                self.style.SUCCESS(f'\n✅ Cleanup complete! Deleted {total_deleted} duplicate records')
            )
            
        self.stdout.write(
            f'\n💡 This should resolve "get() returned more than one DatabaseQuery" errors'
        ) 