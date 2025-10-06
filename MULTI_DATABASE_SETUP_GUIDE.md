# Multi-Database Monitoring Setup Guide

## 🚀 XgenDB-ActBranch Multi-Database Support

Your XgenDB-ActBranch system now supports monitoring **multiple database types**:
- ✅ **Microsoft SQL Server** (existing)
- ✅ **MySQL** (new)  
- ✅ **PostgreSQL** (new)
- ✅ **MongoDB** (new)

## 📦 Installation Steps

### 1. Install New Dependencies

```bash
pip install -r requirements.txt
```

The requirements now include:
- `mysql-connector-python==8.2.0` - For MySQL monitoring
- `pymongo==4.6.1` - For MongoDB monitoring  
- `psycopg2-binary==2.9.9` - For PostgreSQL monitoring

### 2. Run Database Migrations

```bash
python manage.py migrate
```

This creates the new database tables:
- `db_monitoring_mysql_metrics` 
- `db_monitoring_postgresql_metrics`
- `db_monitoring_mongodb_metrics`

### 3. Setup Database Types

```bash
python manage.py setup_database_types
```

This creates the supported database type configurations.

## 🎯 Quick Start with Sample Servers

### Create Sample Server Configurations

```bash
python manage.py test_database_connections --setup-sample-servers
```

This creates sample server configurations for all supported database types.

### Test Connections

```bash
# Test all configured servers
python manage.py test_database_connections --verbose

# Test specific database type
python manage.py test_database_connections --database-type mysql --verbose
python manage.py test_database_connections --database-type postgresql --verbose
python manage.py test_database_connections --database-type mongodb --verbose

# Test specific server
python manage.py test_database_connections --server-id <server-uuid> --verbose
```

## 📊 Collecting Metrics

### Manual Collection

```bash
# Collect from all database types
python manage.py start_continuous_collections --once

# Collect from specific database types
python manage.py collect_mysql_metrics --verbose
python manage.py collect_postgresql_metrics --verbose  
python manage.py collect_mongodb_metrics --verbose
python manage.py collect_sqlserver_metrics --verbose
```

### Automated Collection

The system automatically collects metrics every 10 minutes from all configured and active servers, regardless of database type.

## 🗄️ Adding Database Servers

### Via Django Admin

1. Go to `/admin/database_monitoring/databaseserver/`
2. Click "Add Database Server"
3. Fill in details:
   - **Name**: Friendly name for your server
   - **Database Type**: Choose from SQL Server, MySQL, PostgreSQL, MongoDB
   - **Hostname**: Server IP or hostname  
   - **Port**: Database port (1433 for SQL Server, 3306 for MySQL, 5432 for PostgreSQL, 27017 for MongoDB)
   - **Username/Password**: Connection credentials
   - **Environment**: Production, Staging, Development, Testing

### Via Management Command

```bash
# Setup sample servers (includes all database types)
python manage.py test_database_connections --setup-sample-servers
```

## 📈 Monitoring Features by Database Type

### SQL Server
- **Core Metrics**: CPU, Memory, Connections, I/O
- **Advanced Stats**: Wait stats, Program stats, Drive I/O, Query analysis
- **Specialized Monitoring**: Buffer cache, Lock waits, Page life expectancy
- **Machine Learning**: Performance forecasting, Anomaly detection

### MySQL  
- **Core Metrics**: Connections, Query performance, Buffer pool stats
- **InnoDB Monitoring**: Buffer pool efficiency, Row locking, I/O patterns
- **Replication**: Master/slave status and lag monitoring
- **Query Analysis**: Slow queries, Query cache efficiency

### PostgreSQL
- **Core Metrics**: Connections, Buffer hit ratio, WAL statistics
- **Background Writer**: Checkpoint stats, Buffer management
- **Lock Monitoring**: Lock conflicts, Deadlock detection  
- **Replication**: Streaming replication lag and slot monitoring

### MongoDB
- **Core Metrics**: Connections, Memory usage, Operation counters
- **Storage**: Data size, Index usage, WiredTiger cache stats
- **Replication**: Replica set status, Replication lag
- **Sharding**: Shard status, Chunk distribution

## 🎛️ Dashboard Features

The dashboard automatically adapts to show relevant metrics based on database type:

- **Multi-Database Overview**: Shows all database types in one view
- **Normalized Metrics**: Connection usage, memory consumption across different DB types
- **Database-Specific Alerts**: Tailored alert thresholds for each database type
- **Intelligent Tuning Recommendations**: Database-specific optimization suggestions

## 🔧 Configuration Examples

### MySQL Server Configuration
```python
{
    'name': 'Production MySQL',
    'hostname': '192.168.1.100', 
    'port': 3306,
    'database_type': 'mysql',
    'username': 'monitoring_user',
    'password': 'secure_password',
    'environment': 'production'
}
```

### PostgreSQL Server Configuration  
```python
{
    'name': 'Analytics PostgreSQL',
    'hostname': 'postgres.company.com',
    'port': 5432, 
    'database_type': 'postgresql',
    'username': 'monitor',
    'password': 'monitor_pass',
    'environment': 'production'
}
```

### MongoDB Server Configuration
```python
{
    'name': 'Document Store MongoDB',
    'hostname': 'mongo-cluster.company.com',
    'port': 27017,
    'database_type': 'mongodb', 
    'username': '',  # Leave empty for no-auth MongoDB
    'password': '',
    'environment': 'production'
}
```

## 🚨 Troubleshooting

### Connection Issues

```bash
# Test specific database type
python manage.py test_database_connections --database-type mysql --verbose

# Check server status
python manage.py test_database_connections --server-id <server-id> --update-status
```

### Missing Metrics

1. **Check server status**: Ensure servers are marked as 'online'
2. **Verify credentials**: Test connection with provided username/password
3. **Check permissions**: Ensure monitoring user has required database permissions
4. **Review logs**: Check Django logs for collection errors

### Database Permissions

#### MySQL Monitoring User
```sql
CREATE USER 'actmon_monitor'@'%' IDENTIFIED BY 'secure_password';
GRANT PROCESS, REPLICATION CLIENT ON *.* TO 'actmon_monitor'@'%';
GRANT SELECT ON performance_schema.* TO 'actmon_monitor'@'%';
FLUSH PRIVILEGES;
```

#### PostgreSQL Monitoring User  
```sql
CREATE USER actmon_monitor WITH PASSWORD 'secure_password';
GRANT pg_monitor TO actmon_monitor;
GRANT CONNECT ON DATABASE postgres TO actmon_monitor;
```

#### MongoDB Monitoring User
```javascript
use admin
db.createUser({
  user: "actmon_monitor",
  pwd: "secure_password", 
  roles: [
    { role: "clusterMonitor", db: "admin" },
    { role: "readAnyDatabase", db: "admin" }
  ]
})
```

## 📋 Monitoring Commands Reference

```bash
# Setup and Testing
python manage.py setup_database_types
python manage.py test_database_connections --setup-sample-servers
python manage.py test_database_connections --verbose

# Metrics Collection  
python manage.py start_continuous_collections --once
python manage.py collect_mysql_metrics
python manage.py collect_postgresql_metrics  
python manage.py collect_mongodb_metrics
python manage.py collect_sqlserver_metrics

# Status and Monitoring
python manage.py show_database_info
python manage.py test_connection_direct --server-id <uuid>
```

## 🎉 Benefits of Multi-Database Support

1. **Unified Monitoring**: Monitor all your database infrastructure from one dashboard
2. **Consistent Metrics**: Normalized connection, performance, and resource metrics across database types  
3. **Intelligent Alerting**: Database-specific alert thresholds and recommendations
4. **Cost Efficiency**: Single monitoring solution instead of multiple database-specific tools
5. **Centralized Management**: One interface for all database performance management
6. **Historical Analysis**: Trending and forecasting across your entire database estate

## 📞 Support

For issues or questions:
1. Check the logs in `logs/actmon.log`
2. Use verbose flags on management commands for detailed output
3. Test connections individually to isolate issues
4. Verify database user permissions for monitoring queries

---

**🚀 Your XgenDB-ActBranch system now supports comprehensive multi-database monitoring!**