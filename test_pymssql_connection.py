#!/usr/bin/env python3
"""
Simple test script to verify pymssql connection to SQL Server
No Microsoft ODBC drivers required!
"""

import sys

def test_pymssql_availability():
    """Test if pymssql is available"""
    try:
        import pymssql
        print("✅ pymssql library is available")
        print(f"   Version: {pymssql.__version__}")
        return True
    except ImportError:
        print("❌ pymssql library not found!")
        print("   Please install it:")
        print("   pip install pymssql")
        return False

def test_sqlserver_connection(hostname, port, username, password):
    """Test SQL Server connection using pymssql"""
    print(f"\n🔍 Testing SQL Server connection to {hostname}:{port}")
    print("=" * 50)
    
    try:
        import pymssql
        
        print(f"  Connecting to {hostname}:{port} as {username}...")
        
        # Test connection
        conn = pymssql.connect(
            server=hostname,
            port=port,
            user=username,
            password=password,
            database='master',
            timeout=10
        )
        
        cursor = conn.cursor()
        
        # Test basic queries
        print(f"  ✅ Connection successful!")
        
        # Get server info
        cursor.execute("SELECT @@VERSION, @@SERVERNAME")
        result = cursor.fetchone()
        version = result[0]
        servername = result[1]
        
        print(f"  📋 Server: {servername}")
        print(f"  📋 Version: {version[:80]}...")
        
        # Get basic metrics
        cursor.execute("""
            SELECT 
                (SELECT COUNT(*) FROM sys.sysprocesses WHERE dbid > 0) as user_connections,
                (SELECT cpu_count FROM sys.dm_os_sys_info) as cpu_count,
                (SELECT CAST(physical_memory_in_use_kb / 1024 AS INT) FROM sys.dm_os_process_memory) as memory_mb
        """)
        
        metrics = cursor.fetchone()
        user_connections = metrics[0]
        cpu_count = metrics[1]
        memory_mb = metrics[2]
        
        print(f"  📊 User Connections: {user_connections}")
        print(f"  📊 CPU Count: {cpu_count}")
        print(f"  📊 Memory Usage: {memory_mb} MB")
        
        # Get database list
        cursor.execute("""
            SELECT name, database_id, state_desc
            FROM sys.databases 
            WHERE state = 0  -- ONLINE
            ORDER BY name
        """)
        
        databases = cursor.fetchall()
        print(f"  📊 Online Databases: {len(databases)}")
        
        for db in databases[:5]:  # Show first 5
            print(f"     - {db[0]} (ID: {db[1]})")
        
        if len(databases) > 5:
            print(f"     ... and {len(databases) - 5} more")
        
        cursor.close()
        conn.close()
        
        print(f"\n✅ All tests passed! pymssql is working perfectly.")
        return True
        
    except Exception as e:
        error_msg = str(e)
        print(f"  ❌ Connection failed: {error_msg}")
        
        # Provide helpful error messages
        if "timeout" in error_msg.lower():
            print(f"  💡 Issue: Connection timeout")
            print(f"  💡 Solution: Check if SQL Server is running and accessible")
        elif "authentication" in error_msg.lower():
            print(f"  💡 Issue: Authentication failed")
            print(f"  💡 Solution: Check username and password")
        elif "network" in error_msg.lower():
            print(f"  💡 Issue: Network connectivity problem")
            print(f"  💡 Solution: Check firewall and network settings")
        elif "server not found" in error_msg.lower():
            print(f"  💡 Issue: Server not found")
            print(f"  💡 Solution: Check hostname and port")
        
        return False

def main():
    """Main function"""
    print("🚀 pymssql SQL Server Connection Test")
    print("=" * 50)
    print("✅ No Microsoft ODBC drivers required!")
    print("✅ Uses pure Python library (pymssql)")
    print()
    
    # Test pymssql availability
    if not test_pymssql_availability():
        return
    
    # Get connection details
    print("\n=== Connection Details ===")
    
    hostname = input("Hostname/IP (default: 172.30.54.28): ").strip()
    if not hostname:
        hostname = "172.30.54.28"
    
    port_input = input("Port (default: 1433): ").strip()
    port = int(port_input) if port_input else 1433
    
    username = input("Username (e.g., sa): ").strip()
    if not username:
        print("❌ Username is required")
        return
    
    password = input("Password: ").strip()
    if not password:
        print("❌ Password is required")
        return
    
    # Test connection
    success = test_sqlserver_connection(hostname, port, username, password)
    
    if success:
        print(f"\n🎉 SUCCESS! Your SQL Server is accessible via pymssql!")
        print(f"\n💡 You can now use the Python-only server addition script:")
        print(f"   python add_server_python_only.py")
        print(f"\n💡 Or update your existing server to use pymssql instead of ODBC")
    else:
        print(f"\n❌ Connection failed. Please check your settings and try again.")
        print(f"\n💡 Common solutions:")
        print(f"   1. Verify SQL Server is running")
        print(f"   2. Check if SQL Server accepts remote connections")
        print(f"   3. Verify firewall allows port {port}")
        print(f"   4. Test connection from SQL Server Management Studio first")

if __name__ == "__main__":
    main() 