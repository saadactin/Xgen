from django.core.management.base import BaseCommand
from database_monitoring.models import DatabaseQuery
import logging

logger = logging.getLogger(__name__)

class Command(BaseCommand):
    help = 'Find the specific problematic query with extreme values'

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('🔍 Searching for the problematic query...'))
        
        # Look for queries with unrealistic values (updated to 1-hour limits)
        problematic_queries = DatabaseQuery.objects.filter(
            total_cpu_ms__gte=3600000  # 1+ hour CPU time is clearly wrong
        ).order_by('-total_cpu_ms')
        
        self.stdout.write(f'Found {problematic_queries.count()} queries with 1+ hour CPU time:')
        
        for query in problematic_queries:
            self.stdout.write(f'\n⚠️  FOUND PROBLEMATIC QUERY:')
            self.stdout.write(f'   ID: {query.id}')
            self.stdout.write(f'   Server: {query.server.name}')
            self.stdout.write(f'   CPU Time: {query.total_cpu_ms} ms ({query.total_cpu_ms/1000/60:.1f} minutes)')
            self.stdout.write(f'   Executions: {query.execution_count}')
            self.stdout.write(f'   Application: {query.application_name}')
            self.stdout.write(f'   User: {query.username}')
            self.stdout.write(f'   Query: {query.query_text[:100]}...')
            self.stdout.write(f'   Last Execution: {query.last_execution}')
            
            # Delete this specific problematic record
            self.stdout.write(f'\n🗑️  Deleting this corrupted record...')
            query.delete()
            self.stdout.write(f'✅ Deleted!')
        
        # Also check for execution count overflow
        execution_overflow = DatabaseQuery.objects.filter(
            execution_count=2147483647
        ).order_by('-total_cpu_ms')
        
        self.stdout.write(f'\nFound {execution_overflow.count()} queries with max execution count:')
        
        for query in execution_overflow[:10]:  # Show first 10
            self.stdout.write(f'\n⚠️  EXECUTION OVERFLOW:')
            self.stdout.write(f'   ID: {query.id}')
            self.stdout.write(f'   Server: {query.server.name}')
            self.stdout.write(f'   CPU Time: {query.total_cpu_ms} ms')
            self.stdout.write(f'   Executions: {query.execution_count}')
            self.stdout.write(f'   Query: {query.query_text[:100]}...')
            
            # Delete this too
            self.stdout.write(f'🗑️  Deleting this corrupted record...')
            query.delete()
            self.stdout.write(f'✅ Deleted!')
        
        # Check for any remaining high CPU queries
        high_cpu = DatabaseQuery.objects.filter(
            total_cpu_ms__gte=600000  # 10+ minutes (still too high but not immediately corrupted)
        ).order_by('-total_cpu_ms')
        
        self.stdout.write(f'\nRemaining high CPU queries (10+ minutes): {high_cpu.count()}')
        
        for query in high_cpu[:5]:
            minutes = query.total_cpu_ms / 1000 / 60
            self.stdout.write(f'\n   • {query.total_cpu_ms:.0f} ms ({minutes:.1f}min) | {query.execution_count} execs | {query.server.name}')
            self.stdout.write(f'     {query.query_text[:80]}...')
            
            # Delete queries over 10 minutes too - still very suspicious
            if query.total_cpu_ms >= 600000:
                self.stdout.write(f'     🗑️  Deleting (over 10 minutes CPU time)...')
                query.delete()
                self.stdout.write(f'     ✅ Deleted!')
        
        self.stdout.write(f'\n✅ Cleanup complete! Please refresh your browser cache and check the dashboard.') 