#!/usr/bin/env python3
"""
Simple activity generator to test the enhanced UI modal
"""
import time
import pyodbc
import threading

def create_test_activity():
    """Create simple test activity for the enhanced modal"""
    try:
        conn_str = "DRIVER={SQL Server};SERVER=localhost,1433;UID=sa;PWD=root;TrustServerCertificate=yes"
        connection = pyodbc.connect(conn_str)
        cursor = connection.cursor()
        
        print("🚀 Creating test activity for enhanced modal...")
        
        # Simple queries to create activity
        for i in range(10):
            cursor.execute("SELECT COUNT(*) FROM sys.dm_exec_sessions WHERE is_user_process = 1")
            cursor.fetchall()
            time.sleep(1)
        
        cursor.close()
        connection.close()
        print("✅ Test activity completed")
        
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    print("🎮 Starting Enhanced UI Test...")
    print("💡 Click the Core Count chart to see the beautiful new modal!")
    
    # Create background activity
    thread = threading.Thread(target=create_test_activity)
    thread.start()
    
    print("🔄 Test activity is running...")
    print("🎯 Go to your monitoring dashboard and click the Core Count chart NOW!")
    
    thread.join()
    print("🎉 Test completed!")