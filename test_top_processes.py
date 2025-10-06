import os
import django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from database_monitoring.models import DatabaseServer
from database_monitoring.utils import SQLServerConnector

def get_top_processes_query():
    """SQL query to get top processes by CPU usage"""
    return """
    SELECT TOP 3
        s.session_id,
        s.login_name,
        s.program_name,
        s.host_name,
        s.status,
        r.cpu_time,
        r.reads,
        r.writes,
        r.logical_reads,
        r.total_elapsed_time,
        SUBSTRING(st.text, (r.statement_start_offset/2)+1,
            ((CASE r.statement_end_offset
                WHEN -1 THEN DATALENGTH(st.text)
                ELSE r.statement_end_offset
              END - r.statement_start_offset)/2) + 1) AS current_statement
    FROM sys.dm_exec_sessions s
    INNER JOIN sys.dm_exec_requests r ON s.session_id = r.session_id
    CROSS APPLY sys.dm_exec_sql_text(r.sql_handle) st
    WHERE s.is_user_process = 1
        AND s.session_id > 50
        AND r.status IN ('running', 'runnable', 'suspended')
    ORDER BY r.cpu_time DESC, r.total_elapsed_time DESC
    """

def test_top_processes():
    """Test the top processes query"""
    server = DatabaseServer.objects.get(name='server2')
    connector = SQLServerConnector(server)
    
    try:
        conn = connector._get_connection()
        cursor = conn.cursor()
        
        query = get_top_processes_query()
        print("Executing query...")
        cursor.execute(query)
        
        results = cursor.fetchall()
        print(f"Found {len(results)} processes")
        
        for i, row in enumerate(results, 1):
            print(f"\n--- Process {i} ---")
            print(f"Session ID: {row[0]}")
            print(f"Login Name: {row[1]}")
            print(f"Program: {row[2]}")
            print(f"Host: {row[3]}")
            print(f"Status: {row[4]}")
            print(f"CPU Time: {row[5]} ms")
            print(f"Reads: {row[6]}")
            print(f"Writes: {row[7]}")
            print(f"Logical Reads: {row[8]}")
            print(f"Elapsed Time: {row[9]} ms")
            print(f"Current Statement: {row[10][:100] if row[10] else 'None'}...")
            
        cursor.close()
        conn.close()
        
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    test_top_processes()