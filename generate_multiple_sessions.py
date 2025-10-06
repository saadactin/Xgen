#!/usr/bin/env python3
"""
Generate multiple concurrent database sessions to see more processes in monitoring
"""
import threading
import time
import pyodbc
from concurrent.futures import ThreadPoolExecutor

def create_database_activity(session_id, duration=30):
    """Create database activity in a separate session"""
    try:
        conn_str = "DRIVER={SQL Server};SERVER=localhost,1433;UID=sa;PWD=root;TrustServerCertificate=yes"
        connection = pyodbc.connect(conn_str)
        cursor = connection.cursor()
        
        print(f"🚀 Session {session_id} started - running for {duration} seconds")
        
        start_time = time.time()
        while time.time() - start_time < duration:
            # Different types of queries for different sessions
            if session_id % 3 == 0:
                # CPU intensive query
                cursor.execute("""
                    SELECT TOP 1000 
                        s1.session_id, s2.session_id, 
                        s1.cpu_time + s2.cpu_time as total_cpu
                    FROM sys.dm_exec_sessions s1
                    CROSS JOIN sys.dm_exec_sessions s2
                    WHERE s1.session_id > 50 AND s2.session_id > 50
                    ORDER BY total_cpu DESC
                """)
            elif session_id % 3 == 1:
                # I/O intensive query
                cursor.execute("""
                    SELECT COUNT(*) FROM (
                        SELECT s.session_id, s.login_name, s.program_name,
                               s.cpu_time, s.memory_usage, s.reads, s.writes
                        FROM sys.dm_exec_sessions s
                        WHERE s.session_id > 0
                    ) subq
                """)
            else:
                # Mixed workload
                cursor.execute("""
                    SELECT 
                        session_id, login_name, cpu_time,
                        CASE WHEN cpu_time > 50 THEN 'High CPU' ELSE 'Normal' END as cpu_category
                    FROM sys.dm_exec_sessions 
                    WHERE is_user_process = 1
                    ORDER BY cpu_time DESC
                """)
            
            cursor.fetchall()
            time.sleep(0.5)  # Small delay between queries
        
        cursor.close()
        connection.close()
        print(f"✅ Session {session_id} completed")
        
    except Exception as e:
        print(f"❌ Session {session_id} error: {e}")

def main():
    print("🎮 Generating Multiple Database Sessions...")
    print("This will create 5 concurrent sessions for 30 seconds each")
    print("Now check your monitoring - you should see multiple processes!")
    
    # Create 5 concurrent sessions
    with ThreadPoolExecutor(max_workers=5) as executor:
        futures = []
        for i in range(1, 6):
            future = executor.submit(create_database_activity, i, 30)
            futures.append(future)
            time.sleep(1)  # Stagger the start times slightly
        
        print("\n🔄 All sessions started! Check your monitoring now...")
        print("💡 Click the Core Count chart to see multiple active processes!")
        
        # Wait for all sessions to complete
        for future in futures:
            future.result()
    
    print("🎉 All sessions completed!")
    print("💡 Try clicking the Core Count chart again - you might see fewer processes now")

if __name__ == "__main__":
    main()