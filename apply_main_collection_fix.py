
#!/usr/bin/env python3
"""
Apply Main Collection Fix
"""

import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from database_monitoring.models import DatabaseServer, SQLServerMetrics
from database_monitoring.utils import SQLServerConnector

def apply_main_collection_fix():
    """Apply the main collection fix to populate database file sizes"""
    
    print("Applying Main Collection Fix...")
    
    # Get all active servers
    servers = DatabaseServer.objects.filter(is_active=True)
    
    for server in servers:
        print(f"\nProcessing {server.name}...")
        
        try:
            connector = SQLServerConnector(server)
            
            # Test the database file size query
            conn = connector._get_connection()
            cursor = conn.cursor()
            
            query = '''
            SELECT 
                SUM(CASE WHEN type_desc = 'ROWS' THEN CAST(size AS FLOAT) * 8 / 1024 ELSE 0 END) AS data_file_size_mb,
                SUM(CASE WHEN type_desc = 'ROWS' THEN CAST(FILEPROPERTY(name, 'SpaceUsed') AS FLOAT) * 8 / 1024 ELSE 0 END) AS data_file_used_mb,
                SUM(CASE WHEN type_desc = 'LOG' THEN CAST(size AS FLOAT) * 8 / 1024 ELSE 0 END) AS log_file_size_mb,
                SUM(CASE WHEN type_desc = 'LOG' THEN CAST(FILEPROPERTY(name, 'SpaceUsed') AS FLOAT) * 8 / 1024 ELSE 0 END) AS log_file_used_mb
            FROM sys.database_files
            '''
            
            cursor.execute(query)
            result = cursor.fetchone()
            
            if result:
                data_size, data_used, log_size, log_used = result
                print(f"  Database file sizes: {data_size} MB data, {log_size} MB log")
                
                # Update the most recent SQLServerMetrics record
                recent_metrics = SQLServerMetrics.objects.filter(
                    server=server
                ).order_by('-timestamp')[:1]
                
                if recent_metrics:
                    metric = recent_metrics[0]
                    metric.data_file_size_mb = data_size
                    metric.data_file_used_mb = data_used
                    metric.log_file_size_mb = log_size
                    metric.log_file_used_mb = log_used
                    metric.save()
                    
                    print(f"  ✅ Updated SQLServerMetrics with database file sizes")
                else:
                    print(f"  ❌ No recent SQLServerMetrics found to update")
            else:
                print(f"  ❌ No database file size data returned")
            
            cursor.close()
            conn.close()
            
        except Exception as e:
            print(f"  ❌ Error processing {server.name}: {str(e)}")

if __name__ == "__main__":
    apply_main_collection_fix()
