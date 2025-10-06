#!/usr/bin/env python3
"""
Generate continuous database activity to show more active processes
"""
import time
import sys
import os
import threading
from datetime import datetime

# Add the project directory to Python path
sys.path.append('c:/Users/SaadSayyed/Desktop/XgenDB-ActBranch')

# Set up Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')

import django
django.setup()

from database_monitoring.utils import SQLServerConnector
from database_monitoring.models import DatabaseServer

def continuous_activity():
    """Generate continuous database activity"""
    print(f"🚀 [{datetime.now().strftime('%H:%M:%S')}] Starting continuous database activity...")
    
    try:
        # Get the server
        server = DatabaseServer.objects.filter(name='server2').first()
        if not server:
            print("❌ Server 'server2' not found")
            return
            
        # Create SQL Server connector
        connector = SQLServerConnector(server)
        
        for i in range(30):  # Run for 30 iterations (about 5 minutes)
            try:
                connection = connector.get_connection()
                if not connection:
                    print("❌ Failed to connect to SQL Server")
                    continue
                    
                cursor = connection.cursor()
                
                print(f"📊 [{datetime.now().strftime('%H:%M:%S')}] Running activity batch {i+1}/30...")
                
                # Create some CPU load with calculations
                cursor.execute("""
                    SELECT 
                        COUNT(*) * RAND() as calc1,
                        SUM(SQUARE(object_id)) as calc2,
                        AVG(CAST(schema_id AS FLOAT) * 3.14159) as calc3,
                        MAX(LEN(name) * 7) as calc4
                    FROM sys.objects 
                    WHERE type = 'U'
                """)
                result = cursor.fetchone()
                
                # String operations
                cursor.execute("""
                    SELECT TOP 50
                        UPPER(REVERSE(name)) as rev_name,
                        REPLICATE(name, 2) as double_name,
                        STUFF(name, 1, 1, 'X') as stuffed_name,
                        SOUNDEX(name) as sound_name
                    FROM sys.objects
                    WHERE LEN(name) > 3
                    ORDER BY NEWID()
                """)
                string_results = cursor.fetchall()
                
                # Date calculations
                cursor.execute("""
                    SELECT 
                        GETDATE() as current_time,
                        DATEADD(second, ABS(CHECKSUM(NEWID())) % 3600, GETDATE()) as future_time,
                        DATEDIFF(second, '2025-01-01', GETDATE()) as seconds_year,
                        FORMAT(GETDATE(), 'yyyy-MM-dd HH:mm:ss.fff') as formatted
                """)
                date_result = cursor.fetchone()
                
                # Simulate some writes
                cursor.execute("""
                    IF NOT EXISTS (SELECT 1 FROM sys.tables WHERE name = 'temp_activity_log')
                    BEGIN
                        CREATE TABLE temp_activity_log (
                            id INT IDENTITY(1,1) PRIMARY KEY,
                            activity_time DATETIME DEFAULT GETDATE(),
                            activity_type NVARCHAR(50),
                            cpu_value FLOAT
                        )
                    END
                """)
                
                # Insert some data
                cursor.execute("""
                    INSERT INTO temp_activity_log (activity_type, cpu_value)
                    VALUES (?, ?)
                """, f"Batch_{i+1}", result[0] if result and result[0] else 0.0)
                
                connection.commit()
                cursor.close()
                connection.close()
                
                print(f"   ✅ Batch {i+1} completed - Processed {len(string_results)} string operations")
                
                # Wait between batches
                time.sleep(10)  # 10 seconds between batches
                
            except Exception as e:
                print(f"   ❌ Error in batch {i+1}: {e}")
                continue
        
        print("\n🎯 Continuous activity completed!")
        print("💡 Now click the Core Count chart to see the active processes!")
        
    except Exception as e:
        print(f"❌ Error in continuous activity: {e}")

if __name__ == "__main__":
    continuous_activity()