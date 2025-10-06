#!/usr/bin/env python3
"""
Show all SQL Server sessions to understand what's really running
"""
import sys
import os

# Add the project directory to Python path
sys.path.append('c:/Users/SaadSayyed/Desktop/XgenDB-ActBranch')

# Set up Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')

import django
django.setup()

from database_monitoring.utils import SQLServerConnector
from database_monitoring.models import DatabaseServer

def show_all_sessions():
    """Show all SQL Server sessions"""
    print("🔍 Analyzing ALL SQL Server sessions...")
    
    try:
        # Get the server
        server = DatabaseServer.objects.filter(name='server2').first()
        if not server:
            print("❌ Server 'server2' not found")
            return
            
        # Create SQL Server connector
        connector = SQLServerConnector(server)
        connection = connector._get_connection()
        
        if not connection:
            print("❌ Failed to connect to SQL Server")
            return
            
        cursor = connection.cursor()
        
        print("\n1️⃣ === ALL ACTIVE SESSIONS (including system) ===")
        cursor.execute("""
            SELECT 
                s.session_id,
                s.login_name,
                ISNULL(s.program_name, 'N/A') as program_name,
                ISNULL(s.host_name, 'N/A') as host_name,
                s.status,
                s.cpu_time,
                s.memory_usage,
                s.reads,
                s.writes,
                s.logical_reads,
                CASE 
                    WHEN s.session_id <= 50 THEN 'System'
                    ELSE 'User'
                END as session_type
            FROM sys.dm_exec_sessions s
            WHERE s.session_id > 0
            ORDER BY s.cpu_time DESC, s.session_id
        """)
        
        all_sessions = cursor.fetchall()
        
        system_count = 0
        user_count = 0
        
        print(f"{'Session ID':<10} {'Type':<7} {'Login':<15} {'Program':<20} {'Status':<10} {'CPU(ms)':<8} {'Logical Reads':<12}")
        print("=" * 95)
        
        for session in all_sessions:
            session_id, login, program, host, status, cpu_time, memory, reads, writes, logical_reads, session_type = session
            
            if session_type == 'System':
                system_count += 1
            else:
                user_count += 1
                
            print(f"{session_id:<10} {session_type:<7} {login:<15} {program[:19]:<20} {status:<10} {cpu_time:<8} {logical_reads:<12}")
        
        print(f"\n📊 Session Summary:")
        print(f"   🔧 System sessions: {system_count}")
        print(f"   👤 User sessions: {user_count}")
        print(f"   📈 Total sessions: {len(all_sessions)}")
        
        print("\n2️⃣ === USER SESSIONS WITH CPU ACTIVITY ===")
        cursor.execute("""
            SELECT 
                s.session_id,
                s.login_name,
                s.program_name,
                s.host_name,
                s.status,
                s.cpu_time,
                s.logical_reads
            FROM sys.dm_exec_sessions s
            WHERE s.is_user_process = 1 
              AND s.cpu_time > 0
            ORDER BY s.cpu_time DESC
        """)
        
        cpu_sessions = cursor.fetchall()
        print(f"Found {len(cpu_sessions)} user sessions with CPU activity:")
        
        for session in cpu_sessions:
            session_id, login, program, host, status, cpu_time, logical_reads = session
            print(f"   Session {session_id}: {login} - {program} ({cpu_time}ms CPU, {logical_reads} logical reads)")
        
        print("\n3️⃣ === CURRENT SQL SERVER CONNECTIONS ===")
        cursor.execute("""
            SELECT 
                DB_NAME(database_id) as database_name,
                COUNT(*) as connection_count
            FROM sys.dm_exec_sessions
            WHERE is_user_process = 1
            GROUP BY database_id
            ORDER BY connection_count DESC
        """)
        
        db_connections = cursor.fetchall()
        print("Connections by database:")
        for db_name, count in db_connections:
            print(f"   {db_name or 'Unknown'}: {count} connections")
        
        print("\n4️⃣ === BACKGROUND SQL SERVER PROCESSES ===")
        cursor.execute("""
            SELECT 
                s.session_id,
                s.login_name,
                s.program_name,
                s.status,
                r.command,
                r.wait_type
            FROM sys.dm_exec_sessions s
            LEFT JOIN sys.dm_exec_requests r ON s.session_id = r.session_id
            WHERE s.is_user_process = 0 
              AND s.session_id > 50  -- Skip very low-level system sessions
            ORDER BY s.session_id
        """)
        
        bg_processes = cursor.fetchall()
        print(f"Active background processes: {len(bg_processes)}")
        for session_id, login, program, status, command, wait_type in bg_processes[:10]:  # Show first 10
            print(f"   Session {session_id}: {program or 'N/A'} - {command or 'Idle'}")
        
        cursor.close()
        connection.close()
        
        print(f"\n🎯 EXPLANATION:")
        print(f"   • Your 'Top 3' query filters for user processes with significant CPU usage")
        print(f"   • Most SQL Server sessions are idle or doing background maintenance")
        print(f"   • System processes (sessions 1-50) handle internal SQL Server operations")
        print(f"   • Only active sessions with measurable CPU time show up in the 'top processes'")
        print(f"   • This is normal behavior - most database sessions are waiting for work!")
        
    except Exception as e:
        print(f"❌ Error analyzing sessions: {e}")

if __name__ == "__main__":
    show_all_sessions()