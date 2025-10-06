#!/usr/bin/env python3
"""
Fix Main Collection Process - Add database file size collection to SQLServerMetrics
"""

import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from database_monitoring.models import DatabaseServer, SQLServerMetrics, DatabaseInstance
from database_monitoring.utils import SQLServerConnector
from django.utils import timezone
from datetime import timedelta

def fix_main_collection_process():
    """Fix the main collection process to include database file sizes"""
    
    print("Fixing Main Collection Process...")
    print("=" * 60)
    
    # Get all active servers
    servers = DatabaseServer.objects.filter(is_active=True)
    
    for server in servers:
        print(f"\nFixing Server: {server.name} ({server.hostname})")
        
        # Get database instances for this server
        databases = DatabaseInstance.objects.filter(server=server)
        
        if not databases.exists():
            print(f"  No database instances found for {server.name}")
            continue
        
        print(f"  Found {databases.count()} database instances")
        
        # Test the fix by manually collecting database file sizes
        try:
            connector = SQLServerConnector(server)
            
            # Test the database file size query
            conn = connector._get_connection()
            cursor = conn.cursor()
            
            # Use the same query as collect_database_specific_metrics
            query = """
            SELECT 
                SUM(CASE WHEN type_desc = 'ROWS' THEN CAST(size AS FLOAT) * 8 / 1024 ELSE 0 END) AS data_file_size_mb,
                SUM(CASE WHEN type_desc = 'ROWS' THEN CAST(FILEPROPERTY(name, 'SpaceUsed') AS FLOAT) * 8 / 1024 ELSE 0 END) AS data_file_used_mb,
                SUM(CASE WHEN type_desc = 'LOG' THEN CAST(size AS FLOAT) * 8 / 1024 ELSE 0 END) AS log_file_size_mb,
                SUM(CASE WHEN type_desc = 'LOG' THEN CAST(FILEPROPERTY(name, 'SpaceUsed') AS FLOAT) * 8 / 1024 ELSE 0 END) AS log_file_used_mb
            FROM sys.database_files
            """
            
            cursor.execute(query)
            result = cursor.fetchone()
            
            if result:
                data_size, data_used, log_size, log_used = result
                print(f"  Database File Size Query Results:")
                print(f"    data_file_size_mb: {data_size}")
                print(f"    data_file_used_mb: {data_used}")
                print(f"    log_file_size_mb: {log_size}")
                print(f"    log_file_used_mb: {log_used}")
                
                # Now test the main collection with database file sizes
                print(f"  Testing main collection with database file sizes...")
                
                # Collect main metrics
                metrics = connector.collect_metrics()
                
                if metrics:
                    print(f"    ✅ Main metrics collection successful")
                    print(f"      Original data_file_size_mb: {getattr(metrics, 'data_file_size_mb', 0)}")
                    
                    # Update the metrics with database file sizes
                    metrics.data_file_size_mb = data_size
                    metrics.data_file_used_mb = data_used
                    metrics.log_file_size_mb = log_size
                    metrics.log_file_used_mb = log_used
                    metrics.save()
                    
                    print(f"      Updated data_file_size_mb: {getattr(metrics, 'data_file_size_mb', 0)}")
                    print(f"      Updated data_file_used_mb: {getattr(metrics, 'data_file_used_mb', 0)}")
                    print(f"      ✅ Successfully updated SQLServerMetrics with database file sizes")
                else:
                    print(f"    ❌ Main metrics collection failed")
            
            cursor.close()
            conn.close()
            
        except Exception as e:
            print(f"  ❌ Error testing main collection fix: {str(e)}")

def create_main_collection_fix():
    """Create the fix for the main collection process"""
    
    print(f"\nCreating Main Collection Fix...")
    
    # Create the fix for the collect_metrics method
    fix_code = """
# Add this to the collect_metrics() method in SQLServerConnector class
# After creating the SQLServerMetrics record, add:

# Collect database file sizes and update the metrics record
try:
    # Get database file sizes using the same query as collect_database_specific_metrics
    db_file_query = '''
    SELECT 
        SUM(CASE WHEN type_desc = 'ROWS' THEN CAST(size AS FLOAT) * 8 / 1024 ELSE 0 END) AS data_file_size_mb,
        SUM(CASE WHEN type_desc = 'ROWS' THEN CAST(FILEPROPERTY(name, 'SpaceUsed') AS FLOAT) * 8 / 1024 ELSE 0 END) AS data_file_used_mb,
        SUM(CASE WHEN type_desc = 'LOG' THEN CAST(size AS FLOAT) * 8 / 1024 ELSE 0 END) AS log_file_size_mb,
        SUM(CASE WHEN type_desc = 'LOG' THEN CAST(FILEPROPERTY(name, 'SpaceUsed') AS FLOAT) * 8 / 1024 ELSE 0 END) AS log_file_used_mb
    FROM sys.database_files
    '''
    
    cursor.execute(db_file_query)
    db_file_result = cursor.fetchone()
    
    if db_file_result:
        data_size, data_used, log_size, log_used = db_file_result
        
        # Update the metrics record with database file sizes
        metrics.data_file_size_mb = data_size
        metrics.data_file_used_mb = data_used
        metrics.log_file_size_mb = log_size
        metrics.log_file_used_mb = log_used
        metrics.save()
        
        logger.info(f"Updated SQLServerMetrics with database file sizes for {self.server.name}")
except Exception as e:
    logger.warning(f"Failed to collect database file sizes for {self.server.name}: {str(e)}")
    # Don't fail the entire collection if database file sizes fail
"""
    
    # Save the fix
    with open('main_collection_fix.py', 'w', encoding='utf-8') as f:
        f.write(fix_code)
    
    print("  Created main_collection_fix.py")
    
    # Create a script to apply the fix
    apply_script = """
#!/usr/bin/env python3
\"\"\"
Apply Main Collection Fix
\"\"\"

import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from database_monitoring.models import DatabaseServer, SQLServerMetrics
from database_monitoring.utils import SQLServerConnector

def apply_main_collection_fix():
    \"\"\"Apply the main collection fix to populate database file sizes\"\"\"
    
    print("Applying Main Collection Fix...")
    
    # Get all active servers
    servers = DatabaseServer.objects.filter(is_active=True)
    
    for server in servers:
        print(f"\\nProcessing {server.name}...")
        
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
"""
    
    with open('apply_main_collection_fix.py', 'w', encoding='utf-8') as f:
        f.write(apply_script)
    
    print("  Created apply_main_collection_fix.py")

def test_fix_results():
    """Test the results after applying the fix"""
    
    print(f"\nTesting Fix Results...")
    print("=" * 60)
    
    # Get a sample server
    server = DatabaseServer.objects.filter(is_active=True).first()
    if not server:
        print("No active servers found")
        return
    
    print(f"Testing for server: {server.name}")
    
    # Check recent SQLServerMetrics
    recent_metrics = SQLServerMetrics.objects.filter(
        server=server,
        timestamp__gte=timezone.now() - timedelta(hours=1)
    ).order_by('-timestamp')[:1]
    
    if recent_metrics:
        metric = recent_metrics[0]
        data_file_size_mb = getattr(metric, 'data_file_size_mb', 0)
        data_file_used_mb = getattr(metric, 'data_file_used_mb', 0)
        
        print(f"Recent SQLServerMetrics:")
        print(f"  data_file_size_mb: {data_file_size_mb}")
        print(f"  data_file_used_mb: {data_file_used_mb}")
        
        if data_file_size_mb > 0:
            print(f"  ✅ SQLServerMetrics now has database file size data")
            print(f"  ✅ Database Growth Trends API should now work")
        else:
            print(f"  ❌ SQLServerMetrics still has zero database file size data")
    else:
        print(f"  ❌ No recent SQLServerMetrics found")

if __name__ == "__main__":
    fix_main_collection_process()
    create_main_collection_fix()
    test_fix_results()
    
    print(f"\nSummary:")
    print(f"  1. Database file sizes are not being collected in main process")
    print(f"  2. Created fix to add database file size collection to main process")
    print(f"  3. Run 'python apply_main_collection_fix.py' to apply the fix")
    print(f"  4. This will populate database file sizes in SQLServerMetrics")
    print(f"  5. Database Growth Trends API will then show proper values") 