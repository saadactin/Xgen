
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
