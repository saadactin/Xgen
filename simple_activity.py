#!/usr/bin/env python3
"""
Simple script to run some SQL queries and generate activity
"""
import time
import sys
import os
from datetime import datetime

# Add the project directory to Python path
sys.path.append('c:/Users/SaadSayyed/Desktop/XgenDB-ActBranch')

# Set up Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')

import django
django.setup()

from database_monitoring.utils import SQLServerConnector
from database_monitoring.models import DatabaseServer

def simple_activity():
    """Generate simple database activity"""
    print(f"🚀 [{datetime.now().strftime('%H:%M:%S')}] Starting simple database activity...")
    
    try:
        # Get the server
        server = DatabaseServer.objects.filter(name='server2').first()
        if not server:
            print("❌ Server 'server2' not found")
            return
            
        # Create SQL Server connector
        connector = SQLServerConnector(server)
        
        for i in range(5):  # Run 5 times
            try:
                connection = connector._get_connection()  # Use the correct method name
                if not connection:
                    print("❌ Failed to connect to SQL Server")
                    continue
                    
                cursor = connection.cursor()
                
                print(f"📊 [{datetime.now().strftime('%H:%M:%S')}] Running query batch {i+1}/5...")
                
                # Simple CPU-intensive query  
                cursor.execute("""
                    SELECT 
                        COUNT(*) * RAND() as calculation,
                        GETDATE() as time_stamp,
                        @@SERVERNAME as server_name
                """)
                result = cursor.fetchone()
                print(f"   ✅ Query result: {result[0]:.2f}")
                
                # Simple math operations
                cursor.execute("""
                    SELECT 
                        SUM(SQUARE(object_id)) as sum_squares,
                        COUNT(*) as object_count
                    FROM sys.objects 
                """)
                math_result = cursor.fetchone()
                print(f"   📊 Math operations: {math_result[1]} objects processed")
                
                cursor.close()
                connection.close()
                
                # Wait 2 seconds between iterations
                time.sleep(2)
                
            except Exception as e:
                print(f"   ❌ Error in batch {i+1}: {e}")
                continue
        
        print(f"\n🎯 [{datetime.now().strftime('%H:%M:%S')}] Activity completed!")
        print("💡 Click the Core Count chart now to see if there are more active processes!")
        
    except Exception as e:
        print(f"❌ Error in activity: {e}")

if __name__ == "__main__":
    simple_activity()