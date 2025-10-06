#!/usr/bin/env python3
"""
Simple session analysis without starting the full monitoring system
"""
import pyodbc

def analyze_sql_sessions():
    """Analyze SQL Server sessions without Django overhead"""
    print("🔍 Analyzing SQL Server sessions...")
    
    try:
        # Direct connection to SQL Server
        connection_string = "DRIVER={SQL Server};SERVER=localhost,1433;UID=sa;PWD=root;TrustServerCertificate=yes"
        connection = pyodbc.connect(connection_string)
        cursor = connection.cursor()
        
        print("\n1️⃣ === ALL ACTIVE SESSIONS ===")
        cursor.execute("""
            SELECT 
                s.session_id,
                s.login_name,
                ISNULL(s.program_name, 'N/A') as program_name,
                s.status,
                s.cpu_time,
                s.logical_reads,
                CASE 
                    WHEN s.session_id <= 50 THEN 'System'
                    ELSE 'User'
                END as session_type
            FROM sys.dm_exec_sessions s
            WHERE s.session_id > 0
            ORDER BY s.cpu_time DESC
        """)
        
        all_sessions = cursor.fetchall()
        
        system_sessions = [s for s in all_sessions if s[6] == 'System']
        user_sessions = [s for s in all_sessions if s[6] == 'User']
        
        print(f"📊 Total sessions: {len(all_sessions)}")
        print(f"   🔧 System sessions: {len(system_sessions)}")
        print(f"   👤 User sessions: {len(user_sessions)}")
        
        print("\n2️⃣ === USER SESSIONS WITH CPU ACTIVITY ===")
        cursor.execute("""
            SELECT 
                s.session_id,
                s.login_name,
                ISNULL(s.program_name, 'N/A') as program_name,
                s.status,
                s.cpu_time,
                s.logical_reads
            FROM sys.dm_exec_sessions s
            WHERE s.is_user_process = 1 
              AND s.cpu_time > 0
            ORDER BY s.cpu_time DESC
        """)
        
        cpu_sessions = cursor.fetchall()
        print(f"👥 User sessions with CPU activity: {len(cpu_sessions)}")
        
        for i, session in enumerate(cpu_sessions[:10]):  # Show top 10
            session_id, login, program, status, cpu_time, logical_reads = session
            print(f"   {i+1}. Session {session_id}: {login} - {program} ({cpu_time}ms CPU, {logical_reads} reads)")
        
        print("\n3️⃣ === YOUR 'TOP 3' QUERY RESULTS ===")
        cursor.execute("""
            SELECT TOP 3
                s.session_id,
                s.login_name,
                ISNULL(s.program_name, 'Unknown') as program_name,
                ISNULL(s.host_name, 'Unknown') as host_name,
                ISNULL(r.status, s.status) as status,
                s.cpu_time,
                s.logical_reads
            FROM sys.dm_exec_sessions s
            LEFT JOIN sys.dm_exec_requests r ON s.session_id = r.session_id
            WHERE s.is_user_process = 1 
              AND s.session_id != @@SPID
              AND s.cpu_time > 0
            ORDER BY s.cpu_time DESC, s.logical_reads DESC
        """)
        
        top_processes = cursor.fetchall()
        print(f"🎯 Results from your 'Top 3' query: {len(top_processes)} processes")
        
        for i, process in enumerate(top_processes):
            session_id, login, program, host, status, cpu_time, logical_reads = process
            print(f"   {i+1}. Session {session_id}: {login} - {program} ({cpu_time}ms CPU, {logical_reads} reads)")
        
        print("\n4️⃣ === WHY ONLY ONE PROCESS? ===")
        print("🔍 Filters in your 'Top 3' query:")
        print("   • s.is_user_process = 1      (Only user sessions, not system)")
        print("   • s.session_id != @@SPID     (Exclude current query session)")
        print("   • s.cpu_time > 0             (Only sessions that used CPU)")
        print("   • TOP 3                      (Maximum 3 results)")
        print("   • ORDER BY cpu_time DESC     (Highest CPU usage first)")
        
        print("\n5️⃣ === ALL CURRENT SESSIONS (SIMPLIFIED) ===")
        cursor.execute("""
            SELECT 
                COUNT(*) as total_sessions,
                COUNT(CASE WHEN is_user_process = 1 THEN 1 END) as user_sessions,
                COUNT(CASE WHEN is_user_process = 0 THEN 1 END) as system_sessions,
                COUNT(CASE WHEN is_user_process = 1 AND cpu_time > 0 THEN 1 END) as active_user_sessions
            FROM sys.dm_exec_sessions
            WHERE session_id > 0
        """)
        
        summary = cursor.fetchone()
        total, user, system, active_user = summary
        
        print(f"📈 Session Breakdown:")
        print(f"   📊 Total sessions: {total}")
        print(f"   👤 User sessions: {user}")
        print(f"   🔧 System sessions: {system}")
        print(f"   ⚡ Active user sessions (with CPU): {active_user}")
        
        cursor.close()
        connection.close()
        
        print(f"\n🎯 **EXPLANATION:**")
        print(f"   Most SQL Server sessions are **IDLE** - waiting for commands")
        print(f"   Your monitoring shows only sessions that have actually **CONSUMED CPU**")
        print(f"   This is **NORMAL** - databases spend most time waiting for work!")
        print(f"   When you run queries, you'll see more active processes")
        
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    analyze_sql_sessions()