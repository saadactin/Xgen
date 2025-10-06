#!/usr/bin/env python3
"""
Simple test to create some database activity for enhanced monitoring
"""
import time
import pyodbc
import threading

def simple_database_activity(session_name, queries_to_run=10):
    """Create simple database activity"""
    try:
        conn_str = "DRIVER={SQL Server};SERVER=localhost,1433;UID=sa;PWD=root;TrustServerCertificate=yes"
        connection = pyodbc.connect(conn_str)
        cursor = connection.cursor()
        
        print(f"🚀 {session_name} started - running {queries_to_run} queries")
        
        for i in range(queries_to_run):
            # Simple queries that will show up in monitoring
            queries = [
                "SELECT COUNT(*) FROM sys.dm_exec_sessions WHERE is_user_process = 1",
                "SELECT session_id, login_name, program_name, cpu_time FROM sys.dm_exec_sessions WHERE is_user_process = 1",
                "SELECT TOP 10 session_id, status FROM sys.dm_exec_sessions ORDER BY cpu_time DESC",
                f"SELECT '{session_name}' as session_name, GETDATE() as current_time, {i} as iteration"
            ]
            
            for query in queries:
                cursor.execute(query)
                cursor.fetchall()
                time.sleep(0.5)  # Small delay between queries
        
        cursor.close()
        connection.close()
        print(f"✅ {session_name} completed")
        
    except Exception as e:
        print(f"❌ {session_name} error: {e}")

def main():
    print("🎮 Simple Database Activity Test for Enhanced Monitoring")
    print("Creating 3 concurrent sessions for demonstration...")
    
    # Create 3 simple concurrent sessions
    sessions = ["Session-A", "Session-B", "Session-C"]
    threads = []
    
    for session_name in sessions:
        thread = threading.Thread(target=simple_database_activity, args=(session_name, 15))
        threads.append(thread)
        thread.start()
        time.sleep(2)  # Stagger start times
    
    print("\n💡 NOW: Go to your monitoring dashboard and click the Core Count chart!")
    print("🔍 You should see enhanced information including:")
    print("   • Session status summary (Total, Running, Sleeping, etc.)")
    print("   • Detailed process table with current queries")
    print("   • Memory usage, wait types, and timestamps")
    print("   • Color-coded status badges")
    
    # Wait for all threads to complete
    for thread in threads:
        thread.join()
    
    print("\n🎉 Simple test completed!")
    print("💡 Click the Core Count chart to see the enhanced monitoring data!")

if __name__ == "__main__":
    main()