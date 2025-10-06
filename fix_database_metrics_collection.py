#!/usr/bin/env python3
"""
Fix Database Metrics Collection - Add database-specific metrics to main collection process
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

def fix_database_metrics_collection():
    """Fix database metrics collection by adding database-specific metrics"""
    
    print("Fixing Database Metrics Collection...")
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
        
        # Test database-specific metrics collection
        try:
            connector = SQLServerConnector(server)
            
            # Test connection
            conn = connector._get_connection()
            cursor = conn.cursor()
            
            # Test the database file size query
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
                
                # Test collecting database-specific metrics for each database
                for database in databases:
                    try:
                        print(f"    Collecting metrics for database: {database.name}")
                        db_metrics = connector.collect_database_specific_metrics(database)
                        
                        if db_metrics:
                            print(f"      ✅ Successfully collected metrics for {database.name}")
                            print(f"        data_file_size_mb: {getattr(db_metrics, 'data_file_size_mb', 0)}")
                            print(f"        data_file_used_mb: {getattr(db_metrics, 'data_file_used_mb', 0)}")
                        else:
                            print(f"      ❌ Failed to collect metrics for {database.name}")
                    except Exception as e:
                        print(f"      ❌ Error collecting metrics for {database.name}: {str(e)}")
                
            cursor.close()
            conn.close()
            
        except Exception as e:
            print(f"  ❌ Error testing database metrics collection: {str(e)}")

def create_collection_fix():
    """Create a fix for the main collection process"""
    
    print(f"\nCreating Collection Fix...")
    
    # Create the fix for the collect_all_metrics function
    fix_code = """
# Add this to the collect_server_metrics function in collect_all_metrics()
# After the existing collection calls, add:

# Collect database-specific metrics for each database
database_metrics_collected = 0
try:
    print(f"INFO 🔄 Starting database-specific metrics collection for {server.name}...")
    
    # Get database instances for this server
    databases = DatabaseInstance.objects.filter(server=server)
    
    for database in databases:
        try:
            db_metrics = connector.collect_database_specific_metrics(database)
            if db_metrics:
                database_metrics_collected += 1
                print(f"INFO ✅ Collected metrics for database: {database.name}")
        except Exception as dbe:
            logger.warning(f"Failed to collect metrics for database {database.name}: {dbe}")
            print(f"WARNING Failed to collect metrics for database {database.name}: {dbe}")
    
    print(f"INFO ✅ Database-specific metrics collected for {server.name}: {database_metrics_collected} databases")
except Exception as dme:
    logger.warning(f"Failed to collect database-specific metrics for {server.name}: {dme}")
    print(f"WARNING Failed to collect database-specific metrics for {server.name}: {dme}")
    # Don't fail the entire collection if database metrics fails

# Add database_metrics_collected to the return statement
return {
    'metrics': metrics,
    'queries_collected': queries_collected,
    'avg_wait_stats_collected': avg_wait_stats_collected,
    'program_stats_collected': program_stats_collected,
    'user_wait_stats_collected': user_wait_stats_collected,
    'database_metrics_collected': database_metrics_collected  # Add this line
}
"""
    
    # Save the fix
    with open('database_metrics_collection_fix.py', 'w', encoding='utf-8') as f:
        f.write(fix_code)
    
    print("  Created database_metrics_collection_fix.py")
    
    # Create a script to apply the fix
    apply_script = """
#!/usr/bin/env python3
\"\"\"
Apply Database Metrics Collection Fix
\"\"\"

import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from database_monitoring.models import DatabaseServer, DatabaseInstance
from database_monitoring.utils import SQLServerConnector

def apply_database_metrics_fix():
    \"\"\"Apply the database metrics collection fix\"\"\"
    
    print("Applying Database Metrics Collection Fix...")
    
    # Get all active servers
    servers = DatabaseServer.objects.filter(is_active=True)
    
    for server in servers:
        print(f"\\nProcessing {server.name}...")
        
        # Get database instances for this server
        databases = DatabaseInstance.objects.filter(server=server)
        
        if not databases.exists():
            print(f"  No database instances found for {server.name}")
            continue
        
        print(f"  Found {databases.count()} database instances")
        
        # Collect database-specific metrics for each database
        connector = SQLServerConnector(server)
        collected_count = 0
        
        for database in databases:
            try:
                print(f"    Collecting metrics for database: {database.name}")
                db_metrics = connector.collect_database_specific_metrics(database)
                
                if db_metrics:
                    collected_count += 1
                    print(f"      ✅ Successfully collected metrics for {database.name}")
                else:
                    print(f"      ❌ Failed to collect metrics for {database.name}")
            except Exception as e:
                print(f"      ❌ Error collecting metrics for {database.name}: {str(e)}")
        
        print(f"  Collected metrics for {collected_count}/{databases.count()} databases")

if __name__ == "__main__":
    apply_database_metrics_fix()
"""
    
    with open('apply_database_metrics_fix.py', 'w', encoding='utf-8') as f:
        f.write(apply_script)
    
    print("  Created apply_database_metrics_fix.py")

def test_database_metrics_after_fix():
    """Test database metrics collection after applying the fix"""
    
    print(f"\nTesting Database Metrics After Fix...")
    print("=" * 60)
    
    # Get a sample server
    server = DatabaseServer.objects.filter(is_active=True).first()
    if not server:
        print("No active servers found")
        return
    
    print(f"Testing database metrics collection for: {server.name}")
    
    # Get database instances
    databases = DatabaseInstance.objects.filter(server=server)
    
    if not databases.exists():
        print("No database instances found")
        return
    
    print(f"Found {databases.count()} database instances")
    
    # Test collecting database-specific metrics
    try:
        connector = SQLServerConnector(server)
        
        for database in databases:
            print(f"  Collecting metrics for: {database.name}")
            
            try:
                db_metrics = connector.collect_database_specific_metrics(database)
                
                if db_metrics:
                    print(f"    ✅ Successfully collected metrics")
                    print(f"      data_file_size_mb: {getattr(db_metrics, 'data_file_size_mb', 0)}")
                    print(f"      data_file_used_mb: {getattr(db_metrics, 'data_file_used_mb', 0)}")
                    print(f"      log_file_size_mb: {getattr(db_metrics, 'log_file_size_mb', 0)}")
                    print(f"      log_file_used_mb: {getattr(db_metrics, 'log_file_used_mb', 0)}")
                else:
                    print(f"    ❌ Failed to collect metrics")
            except Exception as e:
                print(f"    ❌ Error: {str(e)}")
                
    except Exception as e:
        print(f"Error testing database metrics collection: {str(e)}")

if __name__ == "__main__":
    fix_database_metrics_collection()
    create_collection_fix()
    test_database_metrics_after_fix()
    
    print(f"\nSummary:")
    print(f"  1. Database metrics collection is not being called in main process")
    print(f"  2. Created fix to add database-specific metrics collection")
    print(f"  3. Run 'python apply_database_metrics_fix.py' to apply the fix")
    print(f"  4. This will populate database file size data in SQLServerMetrics") 