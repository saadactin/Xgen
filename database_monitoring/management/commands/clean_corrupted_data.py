from django.core.management.base import BaseCommand
from database_monitoring.models import DatabaseQuery
from django.db.models import Q, Count
from django.utils import timezone
import logging

logger = logging.getLogger(__name__)

class Command(BaseCommand):
    help = 'Find and clean corrupted query performance data from ActMon database'
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Show what would be deleted without actually deleting',
        )
        parser.add_argument(
            '--server',
            type=str,
            help='Clean only specific server (optional)',
        )
        parser.add_argument(
            '--aggressive',
            action='store_true',
            help='Use more aggressive corruption detection',
        )
    
    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('🔍 Analyzing Corrupted Data in ActMon Database'))
        self.stdout.write('=' * 80)
        
        # Define corruption criteria
        if options['aggressive']:
            corruption_filters = Q(
                Q(execution_count__gte=100000) |  # >100k executions is suspicious
                Q(total_cpu_ms__gte=3600000) |   # >1 hour total CPU time
                Q(avg_duration_ms__gte=300000) | # >5 minutes average duration
                Q(max_duration_ms__gte=1800000) | # >30 minutes max duration
                Q(total_reads__gte=100000000) |  # >100M reads
                Q(total_writes__gte=10000000)    # >10M writes
            )
            self.stdout.write('🎯 Using AGGRESSIVE corruption detection')
        else:
            corruption_filters = Q(
                Q(execution_count__gte=10000000) |  # >10M executions (clearly corrupted)
                Q(total_cpu_ms__gte=86400000) |     # >24 hours total CPU time
                Q(avg_duration_ms__gte=3600000) |   # >1 hour average duration
                Q(max_duration_ms__gte=7200000) |   # >2 hours max duration
                Q(total_reads__gte=2000000000) |    # >2B reads (near overflow)
                Q(total_writes__gte=2000000000)     # >2B writes (near overflow)
            )
            self.stdout.write('🎯 Using STANDARD corruption detection')
        
        # Get base queryset
        if options['server']:
            queryset = DatabaseQuery.objects.filter(server__name=options['server'])
            self.stdout.write(f'🔍 Analyzing server: {options["server"]}')
        else:
            queryset = DatabaseQuery.objects.all()
            self.stdout.write('🔍 Analyzing ALL servers')
        
        # Find corrupted records
        corrupted_records = queryset.filter(corruption_filters).order_by('-execution_count')
        total_records = queryset.count()
        
        self.stdout.write(f'\n📊 DATABASE ANALYSIS:')
        self.stdout.write(f'   Total Query Records: {total_records:,}')
        self.stdout.write(f'   Corrupted Records: {corrupted_records.count():,}')
        if total_records > 0:
            corruption_pct = (corrupted_records.count() / total_records) * 100
            self.stdout.write(f'   Corruption Rate: {corruption_pct:.1f}%')
        
        if corrupted_records.count() == 0:
            self.stdout.write(self.style.SUCCESS('\n✅ No corrupted records found!'))
            return
        
        # Show worst offenders
        self.stdout.write(f'\n🔴 TOP 10 WORST CORRUPTED RECORDS:')
        self.stdout.write('-' * 80)
        
        for i, record in enumerate(corrupted_records[:10], 1):
            self.stdout.write(f'{i:2}. Server: {record.server.name}')
            self.stdout.write(f'    Executions: {record.execution_count:,}')
            self.stdout.write(f'    Total CPU: {record.total_cpu_ms:,.0f} ms ({record.total_cpu_ms/3600000:.1f} hours)')
            self.stdout.write(f'    Avg Duration: {record.avg_duration_ms:.1f} ms')
            self.stdout.write(f'    Max Duration: {record.max_duration_ms:.1f} ms')
            self.stdout.write(f'    Query: {record.query_text[:60]}...')
            self.stdout.write(f'    Last Updated: {record.last_execution}')
            self.stdout.write('')
        
        # Breakdown by server
        self.stdout.write('🏥 CORRUPTION BREAKDOWN BY SERVER:')
        self.stdout.write('-' * 50)
        
        server_breakdown = corrupted_records.values('server__name').annotate(
            count=Count('id')
        ).order_by('-count')
        
        for server_data in server_breakdown:
            server_name = server_data['server__name']
            corrupt_count = server_data['count']
            total_for_server = queryset.filter(server__name=server_name).count()
            
            if total_for_server > 0:
                server_corruption_pct = (corrupt_count / total_for_server) * 100
                status = '🔴 CRITICAL' if server_corruption_pct > 10 else '🟠 HIGH' if server_corruption_pct > 5 else '🟡 MEDIUM'
                self.stdout.write(f'   {server_name}: {corrupt_count:,} corrupted / {total_for_server:,} total ({server_corruption_pct:.1f}%) {status}')
        
        # Show what this corrupted data is doing to the dashboard
        self.stdout.write(f'\n💔 IMPACT ON DASHBOARD:')
        self.stdout.write(f'   These {corrupted_records.count():,} corrupted records are making your')
        self.stdout.write(f'   "Query Performance Categories" section show impossible values like:')
        
        worst_record = corrupted_records.first()
        if worst_record:
            self.stdout.write(f'   • {worst_record.execution_count:,} executions (should be < 10,000)')
            self.stdout.write(f'   • {worst_record.total_cpu_ms/3600000:.1f} hours CPU time (should be < 1 hour)')
            self.stdout.write(f'   • Making it impossible to see real performance problems!')
        
        # Cleanup options
        if options['dry_run']:
            self.stdout.write(self.style.WARNING(f'\n🧪 DRY RUN MODE - Nothing will be deleted'))
            self.stdout.write(f'   Would delete {corrupted_records.count():,} corrupted records')
        else:
            self.stdout.write(f'\n🗑️  CLEANUP OPTIONS:')
            self.stdout.write(f'   Run with --dry-run first to see what would be deleted')
            self.stdout.write(f'   Then run again without --dry-run to clean up')
            
            # Ask for confirmation
            if corrupted_records.count() > 0:
                response = input(f'\n⚠️  Delete {corrupted_records.count():,} corrupted records? (y/N): ')
                if response.lower() == 'y':
                    deleted_count = corrupted_records.count()
                    corrupted_records.delete()
                    self.stdout.write(self.style.SUCCESS(f'✅ Deleted {deleted_count:,} corrupted records!'))
                    self.stdout.write('\n🎉 Your Query Performance Categories should now show realistic data!')
                    self.stdout.write('💡 Run: python manage.py collect_metrics')
                    self.stdout.write('   This will collect fresh, clean data with the new filtering')
                else:
                    self.stdout.write('❌ Cleanup cancelled')
        
        # Prevention advice
        self.stdout.write(f'\n🛡️  PREVENTION:')
        self.stdout.write(f'   1. Clear SQL Server query stores to stop source corruption:')
        self.stdout.write(f'      ALTER DATABASE [YourDB] SET QUERY_STORE CLEAR;')
        self.stdout.write(f'   2. The new filtering will prevent future corruption from being stored')
        self.stdout.write(f'   3. Monitor with: python manage.py monitor_collection')
        
        self.stdout.write(f'\n📍 DATA LOCATION:')
        self.stdout.write(f'   Table: database_monitoring_databasequery')
        self.stdout.write(f'   Database: ActMon (your Django database)')
        self.stdout.write(f'   Path: This is stored in YOUR ActMon database, not SQL Server!') 