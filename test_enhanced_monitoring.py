#!/usr/bin/env python3
"""
Test the enhanced process monitoring with varied database activity
"""
import time
import pyodbc
import threading
from concurrent.futures import ThreadPoolExecutor

def create_varied_activity(session_name, activity_type, duration=45):
    """Create different types of database activity"""
    try:
        conn_str = "DRIVER={SQL Server};SERVER=localhost,1433;UID=sa;PWD=root;TrustServerCertificate=yes"
        connection = pyodbc.connect(conn_str)
        cursor = connection.cursor()
        
        print(f"🚀 {session_name} ({activity_type}) started")
        
        start_time = time.time()
        while time.time() - start_time < duration:
            
            if activity_type == "cpu_intensive":
                # CPU intensive operations
                cursor.execute("""
                    DECLARE @counter INT = 0;
                    DECLARE @result BIGINT = 0;
                    WHILE @counter < 10000
                    BEGIN
                        SET @result = @result + (@counter * @counter);
                        SET @counter = @counter + 1;
                    END;
                    SELECT @result as calculation_result;
                """)
                
            elif activity_type == "io_intensive":
                # I/O intensive operations
                cursor.execute("""
                    SELECT 
                        s1.session_id, s1.login_name, s1.program_name,
                        s2.session_id, s2.login_name, s2.cpu_time,
                        COUNT(*) OVER() as total_rows
                    FROM sys.dm_exec_sessions s1
                    CROSS JOIN sys.dm_exec_sessions s2
                    WHERE s1.session_id > 10 AND s2.session_id > 10
                    ORDER BY s1.cpu_time DESC, s2.logical_reads DESC
                """)
                
            elif activity_type == "wait_simulation":
                # Simulate waiting operations
                cursor.execute("WAITFOR DELAY '00:00:02';")
                cursor.execute("""
                    SELECT 
                        session_id, login_name, status, wait_type,
                        cpu_time, memory_usage, last_request_start_time
                    FROM sys.dm_exec_sessions 
                    WHERE is_user_process = 1
                    ORDER BY cpu_time DESC
                """)
                
            elif activity_type == "mixed_workload":
                # Mixed operations
                operations = [
                    "SELECT COUNT(*) FROM sys.dm_exec_sessions WHERE is_user_process = 1",
                    "SELECT TOP 100 * FROM sys.dm_exec_requests ORDER BY cpu_time DESC",
                    "SELECT session_id, login_name, program_name FROM sys.dm_exec_sessions WHERE status = 'running'",
                    "WAITFOR DELAY '00:00:01';"
                ]
                
                for op in operations:
                    cursor.execute(op)
                    cursor.fetchall()
                    
            else:  # background_queries
                # Background maintenance-like queries
                cursor.execute("""
                    SELECT 
                        database_id, 
                        COUNT(*) as session_count,
                        SUM(cpu_time) as total_cpu,
                        AVG(memory_usage) as avg_memory
                    FROM sys.dm_exec_sessions 
                    WHERE database_id IS NOT NULL
                    GROUP BY database_id
                    ORDER BY total_cpu DESC
                """)
            
            cursor.fetchall()
            time.sleep(1 if activity_type == "wait_simulation" else 0.5)
        
        cursor.close()
        connection.close()
        print(f"✅ {session_name} completed")
        
    except Exception as e:
        print(f"❌ {session_name} error: {e}")

def main():
    print("🎮 Starting Enhanced Database Activity Test...")
    print("This will create 6 different types of sessions for 45 seconds each")
    print("\n🎯 Activity Types:")
    print("   1. CPU Intensive - Heavy calculations")
    print("   2. I/O Intensive - Large table scans")
    print("   3. Wait Simulation - Deliberate delays") 
    print("   4. Mixed Workload - Various operations")
    print("   5. Background Queries - Maintenance-like")
    print("   6. Another Mixed Session")
    
    print("\n💡 Now try clicking the Core Count chart - you should see:")
    print("   • Session summary with different statuses")
    print("   • Multiple processes with varied activity")
    print("   • Different wait types and CPU usage")
    print("   • Current running queries")
    
    # Create 6 different types of concurrent sessions
    activities = [
        ("CPU Worker 1", "cpu_intensive"),
        ("I/O Scanner", "io_intensive"), 
        ("Wait Handler", "wait_simulation"),
        ("Mixed Worker 1", "mixed_workload"),
        ("Background Proc", "background_queries"),
        ("Mixed Worker 2", "mixed_workload")
    ]
    
    with ThreadPoolExecutor(max_workers=6) as executor:
        futures = []
        for session_name, activity_type in activities:
            future = executor.submit(create_varied_activity, session_name, activity_type, 45)
            futures.append(future)
            time.sleep(2)  # Stagger start times
        
        print("\n🔄 All sessions started! Click Core Count chart NOW!")
        print("🔍 You should see detailed session analysis with:")
        print("   - Session status summary cards")
        print("   - Detailed process table with queries")
        print("   - Different wait types and statuses")
        
        # Wait for all sessions to complete
        for future in futures:
            future.result()
    
    print("\n🎉 Enhanced monitoring test completed!")
    print("💡 The Core Count chart now shows much more detailed information!")

if __name__ == "__main__":
    main()