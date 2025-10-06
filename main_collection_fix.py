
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
