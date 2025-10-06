from django.core.management.base import BaseCommand
from django.db.models import Q
from database_monitoring.models import DatabaseQuery, SQLServerMetrics
try:
    from database_monitoring.models import QuerySnapshot
except ImportError:
    QuerySnapshot = None
import logging

logger = logging.getLogger(__name__)

class Command(BaseCommand):
    help = 'Diagnose data overflow issues in query performance metrics'

    def add_arguments(self, parser):
        parser.add_argument(
            '--fix',
            action='store_true',
            help='Fix overflow data by deleting corrupted records',
        )
        parser.add_argument(
            '--server',
            type=str,
            help='Check specific server only',
        )
        parser.add_argument(
            '--aggressive',
            action='store_true',
            help='Check all related tables and clean aggressively',
        )

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('🔍 Diagnosing data overflow issues (comprehensive)...'))
        
        total_issues = 0
        tables_checked = []
        
        # Check DatabaseQuery table
        overflow_issues = self.check_database_queries(options)
        total_issues += overflow_issues
        tables_checked.append(f"DatabaseQuery: {overflow_issues} issues")
        
        # Check QuerySnapshot table if it exists
        if QuerySnapshot:
            snapshot_issues = self.check_query_snapshots(options)
            total_issues += snapshot_issues
            tables_checked.append(f"QuerySnapshot: {snapshot_issues} issues")
        
        # Show summary
        self.stdout.write(f'\n📊 Summary:')
        for table_result in tables_checked:
            self.stdout.write(f'  • {table_result}')
        
        if total_issues == 0:
            self.stdout.write(self.style.SUCCESS('✅ No overflow issues found in any table!'))
        else:
            self.stdout.write(self.style.WARNING(f'⚠️  Total overflow issues found: {total_issues}'))
            
            if options['fix']:
                self.stdout.write(self.style.WARNING('\n🔧 Fixing all overflow data...'))
                self.fix_all_overflow_data(options)
            else:
                self.stdout.write(self.style.WARNING('\n💡 To fix these issues, run:'))
                self.stdout.write('   python manage.py diagnose_overflow --fix --aggressive')

    def check_database_queries(self, options):
        """Check DatabaseQuery table for overflow issues"""
        self.stdout.write('\n🔍 Checking DatabaseQuery table...')
        
        # Enhanced overflow detection
        overflow_filters = Q(
            execution_count=2147483647
        ) | Q(
            total_cpu_ms__gte=2147483647
        ) | Q(
            total_cpu_ms__gte=90000000  # 90+ million ms (25+ hours) is clearly wrong
        ) | Q(
            total_reads=2147483647
        ) | Q(
            total_writes=2147483647
        ) | Q(
            max_duration_ms__gte=2147483647
        ) | Q(
            max_duration_ms__gte=3600000  # 1+ hour max duration is suspicious
        )
        
        queries = DatabaseQuery.objects.filter(overflow_filters)
        
        if options['server']:
            queries = queries.filter(server__name__icontains=options['server'])
        
        total_overflow = queries.count()
        
        if total_overflow > 0:
            self.stdout.write(self.style.WARNING(f'⚠️  Found {total_overflow} DatabaseQuery records with overflow:'))
            self.show_query_examples(queries, "DatabaseQuery")
        
        return total_overflow

    def check_query_snapshots(self, options):
        """Check QuerySnapshot table for overflow issues"""
        self.stdout.write('\n🔍 Checking QuerySnapshot table...')
        
        overflow_filters = Q(
            execution_count=2147483647
        ) | Q(
            total_cpu_ms__gte=2147483647
        ) | Q(
            total_cpu_ms__gte=90000000  # 90+ million ms
        ) | Q(
            total_physical_reads=2147483647
        ) | Q(
            total_logical_reads=2147483647
        ) | Q(
            total_logical_writes=2147483647
        ) | Q(
            max_duration_ms__gte=2147483647
        ) | Q(
            avg_duration_ms__gte=3600000  # 1+ hour average is wrong
        )
        
        snapshots = QuerySnapshot.objects.filter(overflow_filters)
        
        if options['server']:
            snapshots = snapshots.filter(server__name__icontains=options['server'])
        
        total_overflow = snapshots.count()
        
        if total_overflow > 0:
            self.stdout.write(self.style.WARNING(f'⚠️  Found {total_overflow} QuerySnapshot records with overflow:'))
            self.show_snapshot_examples(snapshots, "QuerySnapshot")
        
        return total_overflow

    def show_query_examples(self, queries, table_name):
        """Show examples of overflow queries"""
        server_breakdown = {}
        for query in queries[:10]:  # Limit to first 10 for display
            server_name = query.server.name
            if server_name not in server_breakdown:
                server_breakdown[server_name] = {'count': 0, 'examples': []}
            server_breakdown[server_name]['count'] += 1
            
            if len(server_breakdown[server_name]['examples']) < 2:
                issues = []
                if query.execution_count == 2147483647:
                    issues.append('exec_count=MAX')
                if query.total_cpu_ms >= 90000000:
                    issues.append(f'cpu_time={query.total_cpu_ms:.0f}ms')
                if hasattr(query, 'total_reads') and query.total_reads == 2147483647:
                    issues.append('reads=MAX')
                if hasattr(query, 'total_writes') and query.total_writes == 2147483647:
                    issues.append('writes=MAX')
                
                server_breakdown[server_name]['examples'].append({
                    'query': query.query_text[:80] + '...' if len(query.query_text) > 80 else query.query_text,
                    'issues': ', '.join(issues),
                    'app': getattr(query, 'application_name', 'Unknown') or 'Unknown',
                    'user': getattr(query, 'username', 'Unknown') or 'Unknown'
                })
        
        for server_name, data in server_breakdown.items():
            self.stdout.write(f'\n  🖥️  {server_name}: {data["count"]} overflow records')
            for example in data['examples']:
                self.stdout.write(f'     ⚠️  {example["issues"]} | App: {example["app"]} | User: {example["user"]}')
                self.stdout.write(f'        Query: {example["query"]}')

    def show_snapshot_examples(self, snapshots, table_name):
        """Show examples of overflow snapshots"""
        for snapshot in snapshots[:5]:
            issues = []
            if snapshot.execution_count == 2147483647:
                issues.append('exec_count=MAX')
            if snapshot.total_cpu_ms >= 90000000:
                issues.append(f'cpu_time={snapshot.total_cpu_ms:.0f}ms')
            
            self.stdout.write(f'     ⚠️  {", ".join(issues)} | {snapshot.query_text[:80]}...')

    def fix_all_overflow_data(self, options):
        """Fix overflow data in all tables"""
        total_deleted = 0
        
        # Fix DatabaseQuery
        query_filters = Q(
            execution_count=2147483647
        ) | Q(
            total_cpu_ms__gte=90000000
        ) | Q(
            total_reads=2147483647
        ) | Q(
            total_writes=2147483647
        ) | Q(
            max_duration_ms__gte=2147483647
        )
        
        if options['server']:
            bad_queries = DatabaseQuery.objects.filter(query_filters).filter(server__name__icontains=options['server'])
        else:
            bad_queries = DatabaseQuery.objects.filter(query_filters)
        
        deleted_queries = bad_queries.delete()[0]
        total_deleted += deleted_queries
        self.stdout.write(f'   ✅ Deleted {deleted_queries} corrupted DatabaseQuery records')
        
        # Fix QuerySnapshot if exists
        if QuerySnapshot:
            snapshot_filters = Q(
                execution_count=2147483647
            ) | Q(
                total_cpu_ms__gte=90000000
            ) | Q(
                total_physical_reads=2147483647
            ) | Q(
                total_logical_reads=2147483647
            ) | Q(
                total_logical_writes=2147483647
            )
            
            if options['server']:
                bad_snapshots = QuerySnapshot.objects.filter(snapshot_filters).filter(server__name__icontains=options['server'])
            else:
                bad_snapshots = QuerySnapshot.objects.filter(snapshot_filters)
            
            deleted_snapshots = bad_snapshots.delete()[0]
            total_deleted += deleted_snapshots
            self.stdout.write(f'   ✅ Deleted {deleted_snapshots} corrupted QuerySnapshot records')
        
        self.stdout.write(self.style.SUCCESS(f'\n✅ Total corrupted records deleted: {total_deleted}'))
        self.stdout.write('💡 Tip: Run metric collection again to get fresh, accurate data:')
        self.stdout.write('   python manage.py collect_metrics') 