#!/usr/bin/env python3
"""
Generate some database activity to see CPU usage in the monitoring dashboard
"""
import time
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

def generate_cpu_activity():
    """Generate some CPU-intensive database operations"""
    print("🚀 Generating database activity to show in CPU monitoring...")
    
    try:
        # Get the server
        server = DatabaseServer.objects.filter(name='server2').first()
        if not server:
            print("❌ Server 'server2' not found")
            return
            
        # Create SQL Server connector
        connector = SQLServerConnector(server)
        connection = connector.get_connection()
        
        if not connection:
            print("❌ Failed to connect to SQL Server")
            return
            
        cursor = connection.cursor()
        
        print("📊 Running CPU-intensive queries...")
        
        # 1. Create a temporary table with some data
        print("1. Creating temporary table...")
        cursor.execute("""
            IF OBJECT_ID('tempdb..#cpu_test') IS NOT NULL
                DROP TABLE #cpu_test
                
            CREATE TABLE #cpu_test (
                id INT IDENTITY(1,1),
                data NVARCHAR(100),
                number_col INT,
                date_col DATETIME DEFAULT GETDATE()
            )
        """)
        
        # 2. Insert some data
        print("2. Inserting test data...")
        for i in range(1000):
            cursor.execute("""
                INSERT INTO #cpu_test (data, number_col) 
                VALUES (?, ?)
            """, f"Test data {i}", i * 2)
        
        # 3. Run some CPU-intensive queries
        print("3. Running complex calculations...")
        
        # Math-heavy query
        cursor.execute("""
            SELECT 
                COUNT(*) as total_rows,
                AVG(CAST(number_col AS FLOAT)) as avg_number,
                SUM(number_col * number_col) as sum_squares,
                SQRT(AVG(CAST(number_col AS FLOAT))) as sqrt_avg
            FROM #cpu_test
            WHERE number_col > 100
        """)
        result1 = cursor.fetchone()
        print(f"   📊 Math results: {result1}")
        
        # String manipulation query
        cursor.execute("""
            SELECT 
                UPPER(REVERSE(data)) as reversed_upper,
                LEN(data) as length,
                REPLICATE(data, 3) as repeated
            FROM #cpu_test 
            WHERE id % 50 = 0
        """)
        result2 = cursor.fetchall()
        print(f"   📝 String manipulation: {len(result2)} rows processed")
        
        # Date calculations
        cursor.execute("""
            SELECT 
                DATEDIFF(second, date_col, GETDATE()) as seconds_old,
                DATEADD(day, number_col, date_col) as future_date,
                FORMAT(date_col, 'yyyy-MM-dd HH:mm:ss') as formatted_date
            FROM #cpu_test
            WHERE id <= 100
        """)
        result3 = cursor.fetchall()
        print(f"   📅 Date calculations: {len(result3)} rows processed")
        
        # 4. Simulate some concurrent activity
        print("4. Running concurrent operations...")
        
        # Multiple selects to simulate load
        for i in range(5):
            cursor.execute("""
                SELECT 
                    t1.data, t2.data, 
                    t1.number_col + t2.number_col as sum_numbers
                FROM #cpu_test t1
                CROSS JOIN #cpu_test t2
                WHERE t1.id <= 10 AND t2.id <= 10
            """)
            results = cursor.fetchall()
            print(f"   🔄 Cross join operation {i+1}: {len(results)} results")
            time.sleep(0.5)
        
        # 5. Clean up
        print("5. Cleaning up...")
        cursor.execute("DROP TABLE #cpu_test")
        
        connection.commit()
        cursor.close()
        connection.close()
        
        print("✅ Database activity completed!")
        print("\n🎯 Now click the Core Count chart again to see active processes!")
        print("💡 You should see more processes with actual CPU usage values.")
        
    except Exception as e:
        print(f"❌ Error generating activity: {e}")

if __name__ == "__main__":
    generate_cpu_activity()