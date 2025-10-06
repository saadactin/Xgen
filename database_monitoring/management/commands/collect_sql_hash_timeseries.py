import logging
from datetime import datetime, timedelta
from django.core.management.base import BaseCommand
from django.utils import timezone
from database_monitoring.models import DatabaseServer, SQLHashTimeSeries, SQLHashSessionDetails
from database_monitoring.utils import SQLServerConnector

logger = logging.getLogger('database_monitoring')


class Command(BaseCommand):
    help = 'Collects SQL hash time series data for all active SQL Server instances'

    def add_arguments(self, parser):
        parser.add_argument(
            '--server-id',
            type=str,
            help='Specific server ID to collect data for'
        )

    def handle(self, *args, **options):
        server_id = options.get('server_id')
        
        if server_id:
            servers = DatabaseServer.objects.filter(id=server_id, is_active=True)
        else:
            servers = DatabaseServer.objects.filter(is_active=True)
        
        self.stdout.write(self.style.SUCCESS(f'Starting SQL hash time series collection for {servers.count()} servers...'))
        
        for server in servers:
            try:
                self.collect_sql_hash_data(server)
                self.stdout.write(self.style.SUCCESS(f'✓ Collected SQL hash data for {server.hostname}'))
            except Exception as e:
                self.stdout.write(self.style.ERROR(f'✗ Failed to collect data for {server.hostname}: {str(e)}'))
                logger.error(f'Error collecting SQL hash data for {server.hostname}: {str(e)}', exc_info=True)

    def collect_sql_hash_data(self, server):
        """Collect and store SQL hash time series data for a server"""
        connector = SQLServerConnector(server)
        conn = connector._get_connection()
        cursor = conn.cursor()
        
        try:
            # Query to get aggregated SQL hash data
            sql_query = """
            SELECT 
                -- SQL Hash (SolarWinds-style)
                UPPER(CONVERT(VARCHAR(10), 
                    CONVERT(BINARY(5), HASHBYTES('SHA1', CONVERT(VARBINARY(64), r.sql_handle))), 2)) AS sql_hash,
                
                -- Aggregated metrics
                COUNT(*) as active_sessions,
                SUM(r.wait_time) as total_wait_time_ms,
                AVG(CAST(r.wait_time AS FLOAT)) as avg_wait_time_ms,
                SUM(r.cpu_time) as total_cpu_time,
                SUM(r.logical_reads) as total_logical_reads,
                MAX(r.total_elapsed_time) as max_elapsed_time,
                
                -- Sample data
                MAX(r.database_id) as database_id,
                MAX(DB_NAME(r.database_id)) AS database_name,
                MAX(r.wait_type) as primary_wait_type,
                MAX(s.program_name) as program_name
                
            FROM sys.dm_exec_requests r
            JOIN sys.dm_exec_sessions s ON r.session_id = s.session_id
            
            WHERE s.is_user_process = 1
              AND r.database_id IS NOT NULL
              AND r.sql_handle IS NOT NULL
              
            GROUP BY UPPER(CONVERT(VARCHAR(10), 
                    CONVERT(BINARY(5), HASHBYTES('SHA1', CONVERT(VARBINARY(64), r.sql_handle))), 2))
            """
            
            cursor.execute(sql_query)
            rows = cursor.fetchall()
            
            # Current timestamp
            collected_at = timezone.now()
            
            # Store time series data
            for row in rows:
                SQLHashTimeSeries.objects.create(
                    server=server,
                    sql_hash=str(row[0]) if row[0] else '',
                    active_sessions=int(row[1]) if row[1] else 0,
                    total_wait_time_ms=int(row[2]) if row[2] else 0,
                    avg_wait_time_ms=float(row[3]) if row[3] else 0,
                    total_cpu_time=int(row[4]) if row[4] else 0,
                    total_logical_reads=int(row[5]) if row[5] else 0,
                    max_elapsed_time=int(row[6]) if row[6] else 0,
                    database_id=int(row[7]) if row[7] else None,
                    database_name=str(row[8]) if row[8] else '',
                    primary_wait_type=str(row[9]) if row[9] else '',
                    program_name=str(row[10]) if row[10] else '',
                    collected_at=collected_at
                )
            
            # Also collect detailed session data
            self.collect_detailed_sessions(server, cursor, collected_at)
            
            # Clean up old data (keep last 30 days)
            cutoff_date = timezone.now() - timedelta(days=30)
            deleted_count = SQLHashTimeSeries.objects.filter(
                server=server,
                collected_at__lt=cutoff_date
            ).delete()[0]
            
            if deleted_count > 0:
                logger.info(f'Cleaned up {deleted_count} old SQL hash time series records for {server.hostname}')
                
        finally:
            cursor.close()
            conn.close()
    
    def collect_detailed_sessions(self, server, cursor, collected_at):
        """Collect detailed session information for active SQL hashes"""
        detailed_query = """
        SELECT 
            -- SQL Hash
            UPPER(CONVERT(VARCHAR(10), 
                CONVERT(BINARY(5), HASHBYTES('SHA1', CONVERT(VARBINARY(64), r.sql_handle))), 2)) AS sql_hash,
        
            -- Session details
            s.session_id,
            r.database_id,
            DB_NAME(r.database_id) AS database_name,
            r.wait_type,
            r.wait_resource,
            r.wait_time AS wait_time_ms,
            r.blocking_session_id,
            s.login_name,
            s.host_name,
            s.program_name,
            s.status AS session_status,
            r.status AS request_status,
            r.command,
            r.cpu_time,
            r.total_elapsed_time,
            r.reads,
            r.writes,
            r.logical_reads,
            r.open_transaction_count,
            s.last_request_start_time,
            s.last_request_end_time,
            s.memory_usage,
            st.text AS full_sql_text,
            qp.query_plan
        
        FROM sys.dm_exec_requests r
        JOIN sys.dm_exec_sessions s ON r.session_id = s.session_id
        OUTER APPLY sys.dm_exec_sql_text(r.sql_handle) AS st
        OUTER APPLY sys.dm_exec_query_plan(r.plan_handle) AS qp
        
        WHERE s.is_user_process = 1
          AND r.database_id IS NOT NULL
          AND r.sql_handle IS NOT NULL
        """
        
        cursor.execute(detailed_query)
        rows = cursor.fetchall()
        
        for row in rows:
            SQLHashSessionDetails.objects.create(
                server=server,
                sql_hash=str(row[0]) if row[0] else '',
                session_id=int(row[1]) if row[1] else 0,
                database_id=int(row[2]) if row[2] else None,
                database_name=str(row[3]) if row[3] else '',
                wait_type=str(row[4]) if row[4] else '',
                wait_resource=str(row[5]) if row[5] else '',
                wait_time_ms=int(row[6]) if row[6] else 0,
                blocking_session_id=int(row[7]) if row[7] else None,
                login_name=str(row[8]) if row[8] else '',
                host_name=str(row[9]) if row[9] else '',
                program_name=str(row[10]) if row[10] else '',
                session_status=str(row[11]) if row[11] else '',
                request_status=str(row[12]) if row[12] else '',
                command=str(row[13]) if row[13] else '',
                cpu_time=int(row[14]) if row[14] else 0,
                total_elapsed_time=int(row[15]) if row[15] else 0,
                reads=int(row[16]) if row[16] else 0,
                writes=int(row[17]) if row[17] else 0,
                logical_reads=int(row[18]) if row[18] else 0,
                open_transaction_count=int(row[19]) if row[19] else 0,
                last_request_start_time=row[20],
                last_request_end_time=row[21],
                memory_usage=int(row[22]) if row[22] else 0,
                full_sql_text=str(row[23]) if row[23] else '',
                query_plan=str(row[24]) if row[24] else ''
            ) 