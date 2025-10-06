# ActMon Database Server Addition Scripts

This directory contains several Python scripts for adding database servers to the ActMon monitoring system. These scripts provide different approaches for server management, from interactive prompts to programmatic APIs.

## 📋 Prerequisites

Before using any of these scripts, ensure you have:

1. **Django Environment Setup**: The ActMon Django project must be properly configured
2. **Database Types**: Run `python manage.py setup_database_types` to create database type records
3. **Users**: Create at least one admin or database admin user
4. **Dependencies**: Install required packages (see requirements.txt)

## 🛠️ Available Scripts

### 1. Interactive Server Addition (`add_server_manually.py`)

**Best for**: One-time server additions with guided setup

This script provides an interactive command-line interface for adding servers manually.

#### Usage:
```bash
python add_server_manually.py
```

#### Features:
- ✅ Interactive prompts for all server details
- ✅ Real-time validation of hostname and port
- ✅ Database type selection from available types
- ✅ User assignment management
- ✅ Connection testing after creation
- ✅ Initial metrics collection
- ✅ Database discovery
- ✅ Comprehensive error handling

#### Example Session:
```
🚀 ActMon Database Server Addition Tool
==================================================

✓ Loaded 1 database types
✓ Loaded 2 users for assignment

=== Database Type Selection ===
Available database types:
  1. Microsoft SQL Server (Port: 1433)

Select database type (1-1): 1
✓ Selected: Microsoft SQL Server

=== Server Configuration for Microsoft SQL Server ===
Server Name (e.g., 'Production SQL Server'): My Test Server
Hostname/IP (default: localhost): localhost
Port (default: 1433): 1433
Username (e.g., sa): sa
Password: ********
Environment (default: development): development
Description (optional): Test server for development
Location (optional): Local Office

=== User Assignment ===
Available users:
  1. admin (admin)
  2. dbadmin (database_admin)

Select users to assign (comma-separated numbers, or 'all' for all users): 2
✓ Assigned 1 database admin(s) by default

=== Creating Server ===
✅ Server created successfully!
   ID: 12345678-1234-1234-1234-123456789abc
   Name: My Test Server
   Connection: localhost:1433
   Environment: development
   Assigned to 1 user(s)

=== Testing Connection ===
Testing basic connectivity to localhost:1433...
✅ Basic connectivity successful
✅ Database connection successful!
   Connected to SQL Server version 15.0.2000.5

=== Collecting Initial Metrics ===
✅ Initial metrics collected successfully!
   CPU Usage: 15.2%
   Memory: 2048.0/8192.0 MB
   Connections: 25
   Buffer Cache Hit Ratio: 95.8%

=== Discovering Databases ===
✅ Database discovery completed!
   Found: 5 databases
   New: 5, Updated: 0

=== Summary ===
✅ Server 'My Test Server' has been added successfully!
   Connection: localhost:1433
   Status: online
   Environment: development
   ✅ Server is online and ready for monitoring

=== Next Steps ===
1. Start the Django server: python manage.py runserver
2. Login as an assigned user
3. Go to: http://127.0.0.1:8000/database/
4. Click on 'My Test Server' to view monitoring
```

### 2. Batch Server Addition (`add_server_batch.py`)

**Best for**: Automation, CI/CD pipelines, bulk server imports

This script supports command-line arguments and configuration files for programmatic server addition.

#### Usage Examples:

**Add from JSON configuration file:**
```bash
python add_server_batch.py --file servers.json
```

**Add from YAML configuration file:**
```bash
python add_server_batch.py --file servers.yml
```

**Add single server via command line:**
```bash
python add_server_batch.py \
  --name "Production SQL Server" \
  --hostname prod-sql.company.com \
  --port 1433 \
  --username monitor_user \
  --password secure_password \
  --database-type sqlserver \
  --environment production \
  --location "Data Center 1" \
  --description "Main production SQL Server" \
  --assigned-users admin dbadmin
```

**Create sample configuration files:**
```bash
python add_server_batch.py --create-sample
```

**Skip connection testing:**
```bash
python add_server_batch.py --file servers.json --no-test
```

#### Configuration File Formats:

**JSON Format (`servers.json`):**
```json
{
  "servers": [
    {
      "name": "Production SQL Server",
      "hostname": "prod-sql.company.com",
      "port": 1433,
      "username": "monitor_user",
      "password": "secure_password",
      "database_type": "sqlserver",
      "environment": "production",
      "location": "Data Center 1",
      "description": "Main production SQL Server",
      "assigned_users": ["admin", "dbadmin"]
    },
    {
      "name": "Development SQL Server",
      "hostname": "localhost",
      "port": 1433,
      "username": "sa",
      "password": "dev_password",
      "database_type": "sqlserver",
      "environment": "development",
      "description": "Local development server"
    }
  ]
}
```

**YAML Format (`servers.yml`):**
```yaml
servers:
  - name: Production SQL Server
    hostname: prod-sql.company.com
    port: 1433
    username: monitor_user
    password: secure_password
    database_type: sqlserver
    environment: production
    location: Data Center 1
    description: Main production SQL Server
    assigned_users:
      - admin
      - dbadmin
  
  - name: Development SQL Server
    hostname: localhost
    port: 1433
    username: sa
    password: dev_password
    database_type: sqlserver
    environment: development
    description: Local development server
```

### 3. REST API Server (`add_server_api.py`)

**Best for**: Integration with other systems, web applications, automation tools

This script provides a REST API for server management operations.

#### Start the API Server:
```bash
python add_server_api.py --host 0.0.0.0 --port 8080
```

#### Available Endpoints:

**Add a new server:**
```bash
curl -X POST http://localhost:8080/add-server \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Production SQL Server",
    "hostname": "prod-sql.company.com",
    "port": 1433,
    "username": "monitor_user",
    "password": "secure_password",
    "database_type": "sqlserver",
    "environment": "production",
    "test_connection": true
  }'
```

**List all servers:**
```bash
curl http://localhost:8080/servers
```

**Get server details:**
```bash
curl http://localhost:8080/servers/12345678-1234-1234-1234-123456789abc
```

**Test server connection:**
```bash
curl -X POST http://localhost:8080/servers/12345678-1234-1234-1234-123456789abc/test-connection
```

**Health check:**
```bash
curl http://localhost:8080/health
```

#### API Response Format:

**Success Response:**
```json
{
  "success": true,
  "timestamp": "2024-01-15T10:30:00Z",
  "server_id": "12345678-1234-1234-1234-123456789abc",
  "server_name": "Production SQL Server",
  "hostname": "prod-sql.company.com",
  "port": 1433,
  "environment": "production",
  "status": "online",
  "assigned_users_count": 2,
  "connection_tested": true,
  "connection_success": true,
  "connection_message": "Connection successful"
}
```

**Error Response:**
```json
{
  "error": true,
  "message": "Server with hostname prod-sql.company.com and port 1433 already exists",
  "status_code": 400
}
```

## 🔧 Configuration Options

### Database Types Supported:
- `sqlserver` - Microsoft SQL Server
- `mysql` - MySQL Database
- `postgresql` - PostgreSQL Database
- `oracle` - Oracle Database

### Environment Options:
- `production` - Production environment
- `staging` - Staging environment
- `development` - Development environment
- `testing` - Testing environment

### User Roles:
- `admin` - Full system administrator
- `database_admin` - Database-specific administrator

## 🚨 Security Considerations

1. **Password Storage**: Passwords are stored in plain text in the database. In production, consider encryption.
2. **API Security**: The REST API has no authentication. Add proper authentication for production use.
3. **Network Security**: Ensure proper firewall rules and network security for database connections.
4. **User Permissions**: Use dedicated monitoring users with minimal required permissions.

## 🐛 Troubleshooting

### Common Issues:

**"No database types found"**
```bash
python manage.py setup_database_types
```

**"No users found"**
```bash
python manage.py createsuperuser
```

**"Connection failed"**
- Check if the database server is running
- Verify hostname and port
- Check firewall settings
- Ensure the user has proper permissions

**"Server already exists"**
- Use a different hostname/port combination
- Delete the existing server first
- Use the `--no-test` flag to skip connection testing

### Debug Mode:
Add logging to see detailed error information:
```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

## 📊 Monitoring Integration

After adding servers, you can:

1. **Start Monitoring**: The servers will automatically be included in monitoring schedules
2. **View Dashboard**: Access the web interface at `http://127.0.0.1:8000/database/`
3. **Check Metrics**: View real-time and historical performance data
4. **Set Alerts**: Configure alert thresholds for the servers

## 🔄 Automation Examples

### CI/CD Pipeline Integration:
```yaml
# GitHub Actions example
- name: Add Database Server
  run: |
    python add_server_batch.py \
      --name "${{ env.SERVER_NAME }}" \
      --hostname "${{ env.DB_HOST }}" \
      --port "${{ env.DB_PORT }}" \
      --username "${{ env.DB_USER }}" \
      --password "${{ env.DB_PASSWORD }}" \
      --database-type sqlserver \
      --environment production
```

### Docker Integration:
```dockerfile
# Add servers during container startup
COPY servers.json /app/
RUN python add_server_batch.py --file /app/servers.json
```

### Ansible Integration:
```yaml
- name: Add database server via API
  uri:
    url: "http://localhost:8080/add-server"
    method: POST
    body_format: json
    body:
      name: "{{ server_name }}"
      hostname: "{{ db_host }}"
      port: "{{ db_port }}"
      username: "{{ db_user }}"
      password: "{{ db_password }}"
      database_type: "{{ db_type }}"
      environment: "{{ environment }}"
```

## 📝 License

These scripts are part of the ActMon project and follow the same licensing terms.

## 🤝 Contributing

To contribute improvements to these scripts:

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## 📞 Support

For issues and questions:
- Check the troubleshooting section above
- Review the Django logs for detailed error messages
- Create an issue in the project repository 