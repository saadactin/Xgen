import os
import django
import pyodbc
from datetime import datetime

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from database_monitoring.models import DatabaseServer
from database_monitoring.utils import SQLServerConnector

def test_disk_query():
    # Get the test server
    server_id = '681e81fe-6353-49cc-ae36-b7e5e4aabb5f'  # ACTIN_TEST server
    try:
        server = DatabaseServer.objects.get(id=server_id)
        print(f"\nTesting disk query for server: {server.name}")
        
        # Create connector
        connector = SQLServerConnector(server)
        
        print(f"\nConnecting to: {server.hostname}")
        
        # Get connection
        conn = connector._get_connection()
        cursor = conn.cursor()
        
        # Execute disk metrics query
        disk_metrics_query = """
        -- Get disk metrics per drive
        SELECT 
            LEFT(mf.physical_name, 2) AS drive,
            CASE 
                WHEN SUM(vfs.num_of_reads) = 0 THEN 0 
                ELSE CAST(SUM(vfs.io_stall_read_ms) * 1.0 / NULLIF(SUM(vfs.num_of_reads), 0) AS DECIMAL(18,2))
            END AS read_latency_ms,
            CASE 
                WHEN SUM(vfs.num_of_writes) = 0 THEN 0 
                ELSE CAST(SUM(vfs.io_stall_write_ms) * 1.0 / NULLIF(SUM(vfs.num_of_writes), 0) AS DECIMAL(18,2))
            END AS write_latency_ms,
            SUM(vfs.num_of_reads) AS total_reads,
            SUM(vfs.num_of_writes) AS total_writes,
            SUM(vfs.io_stall) AS io_stall_ms
        FROM sys.dm_io_virtual_file_stats(NULL, NULL) AS vfs
        JOIN sys.master_files AS mf 
            ON vfs.database_id = mf.database_id AND vfs.file_id = mf.file_id
        GROUP BY LEFT(mf.physical_name, 2)
        """
        
        print("\nExecuting disk metrics query...")
        cursor.execute(disk_metrics_query)
        results = cursor.fetchall()
        
        print("\nResults:")
        for row in results:
            print(f"\nDrive: {row[0]}")
            print(f"Read Latency (ms): {row[1]}")
            print(f"Write Latency (ms): {row[2]}")
            print(f"Total Reads: {row[3]}")
            print(f"Total Writes: {row[4]}")
            print(f"IO Stall (ms): {row[5]}")
        
        # Also test queue length query
        queue_query = """
        SELECT 
            instance_name AS drive,
            CAST(cntr_value AS DECIMAL(18,2)) AS queue_length
        FROM sys.dm_os_performance_counters
        WHERE counter_name = 'Avg. Disk Queue Length'
        AND object_name LIKE '%LogicalDisk%'
        """
        
        print("\nExecuting queue length query...")
        cursor.execute(queue_query)
        queue_results = cursor.fetchall()
        
        print("\nQueue Length Results:")
        for row in queue_results:
            print(f"Drive: {row[0]}, Queue Length: {row[1]}")
        
        cursor.close()
        conn.close()
        
    except Exception as e:
        print(f"Error: {str(e)}")

if __name__ == '__main__':
    test_disk_query() 