# Database Growth Monitoring Feature

## Overview

The Database Growth Monitoring feature provides comprehensive tracking of database size changes over the last 6 months using SQL Server backup history data. This feature helps database administrators monitor growth trends, plan capacity, and identify databases that may need attention.

## Features

### 📊 Visual Chart
- Line chart showing database size trends over time
- Multiple databases displayed with different colors
- Interactive tooltips with detailed information
- Responsive design that adapts to different screen sizes

### 📋 Detailed Table
- Comprehensive data table with the following columns:
  - **Database Name**: Name of the tracked database
  - **Year-Month**: Time period in YYYY-MM format
  - **Min Size (MB)**: Minimum size recorded in that month
  - **Max Size (MB)**: Maximum size recorded in that month  
  - **Avg Size (MB)**: Average size for that month
  - **Growth (MB)**: Size change from previous month
  - **Growth %**: Percentage growth from previous month

### 📈 Growth Summary
- Total databases tracked
- Total growth across all databases
- Average monthly growth rate
- Database with highest growth

## How It Works

The feature analyzes backup data stored in the `msdb` database using the following SQL query:

```sql
DECLARE @endDate datetime, @months smallint;
SET @endDate = GetDate();
SET @months = 6;

;WITH HIST AS
   (SELECT BS.database_name AS DatabaseName
          ,YEAR(BS.backup_start_date) * 100
           + MONTH(BS.backup_start_date) AS YearMonth
          ,CONVERT(numeric(10, 1), MIN(BF.file_size / 1048576.0)) AS MinSizeMB
          ,CONVERT(numeric(10, 1), MAX(BF.file_size / 1048576.0)) AS MaxSizeMB
          ,CONVERT(numeric(10, 1), AVG(BF.file_size / 1048576.0)) AS AvgSizeMB
    FROM msdb.dbo.backupset as BS
         INNER JOIN
         msdb.dbo.backupfile AS BF
             ON BS.backup_set_id = BF.backup_set_id
    WHERE NOT BS.database_name IN
              ('master', 'msdb', 'model', 'tempdb','ReportServer','reportservertempdb')
          AND BF.file_type = 'D'
          AND BS.backup_start_date BETWEEN DATEADD(mm, - @months, @endDate) AND @endDate
    GROUP BY BS.database_name
            ,YEAR(BS.backup_start_date)
            ,MONTH(BS.backup_start_date))
SELECT MAIN.DatabaseName
      ,MAIN.YearMonth
      ,MAIN.MinSizeMB
      ,MAIN.MaxSizeMB
      ,MAIN.AvgSizeMB
      ,MAIN.AvgSizeMB  
       - (SELECT TOP 1 SUB.AvgSizeMB
          FROM HIST AS SUB
          WHERE SUB.DatabaseName = MAIN.DatabaseName
                AND SUB.YearMonth < MAIN.YearMonth
          ORDER BY SUB.YearMonth DESC) AS GrowthMB
FROM HIST AS MAIN
ORDER BY MAIN.DatabaseName
        ,MAIN.YearMonth;
```

## Requirements

### Database Requirements
- SQL Server with backup history stored in `msdb` database
- Regular database backups (at least monthly for meaningful growth tracking)
- At least 2 months of backup history for growth calculations

### System Requirements
- Active database monitoring setup
- Appropriate permissions to access `msdb.dbo.backupset` and `msdb.dbo.backupfile` tables

## Usage Instructions

### 1. Access the Feature
1. Navigate to your SQL Server detail page in the monitoring dashboard
2. Locate the "Database Growth (Last 6 Months)" section
3. Click the refresh button (🔄) to load data

### 2. Interpreting the Data

#### Chart View
- Each line represents a different database
- X-axis shows months (YYYY-MM format)
- Y-axis shows database size in MB
- Hover over data points for detailed information

#### Table View
- Rows are organized by database name
- Growth values are color-coded:
  - 🟢 Green: Positive growth (< 500 MB)
  - 🟡 Orange: Moderate growth (500-1000 MB)  
  - 🔴 Red: High growth (> 1000 MB)
  - Gray: No growth or negative growth

#### Summary Statistics
- Shows aggregate information across all databases
- Identifies databases requiring attention
- Provides planning insights for capacity management

## Troubleshooting

### No Data Available
If you see "No backup data available", this could mean:
- No backups have been configured for the databases
- Backup history is not retained in `msdb` database
- Server doesn't have backup history for the last 6 months
- Insufficient permissions to access backup tables

### Limited Data
If only some databases appear:
- Only databases with backup history will be shown
- System databases are excluded by default
- Databases without recent backups won't appear

### Performance Considerations
- The query only analyzes the last 6 months of data
- System databases are excluded to focus on user databases
- Query is optimized to minimize impact on server performance

## API Endpoint

The feature uses the following API endpoint:
```
GET /database/sqlserver/{server_id}/database-growth/
```

### Response Format
```json
{
    "success": true,
    "data": [
        {
            "database_name": "MyDatabase",
            "year_month": 202401,
            "min_size_mb": 1024.0,
            "max_size_mb": 1156.0,
            "avg_size_mb": 1090.0,
            "growth_mb": 66.0
        }
    ],
    "server_name": "SQL-Server-01",
    "timestamp": "2024-01-15T10:30:00Z"
}
```

## File Changes Made

### Backend Changes
- **`database_monitoring/views/database_views.py`**: Added `database_growth_history_api()` function
- **`database_monitoring/urls.py`**: Added URL pattern for the new API endpoint

### Frontend Changes  
- **`templates/database_monitoring/sqlserver_detail.html`**: 
  - Added database growth table HTML structure
  - Updated JavaScript functions to load and display data
  - Enhanced UI with responsive table and improved styling

### Testing
- **`test_database_growth.py`**: Created comprehensive test script

## Security Notes

- The feature respects existing user permissions and access controls
- Only users with appropriate database access can view growth data
- SQL injection protection is implemented through parameterized queries
- No sensitive data is exposed beyond standard database size information

## Future Enhancements

Potential improvements for future versions:
- Export growth data to CSV/Excel
- Alerting for rapid database growth
- Predictive growth forecasting
- Integration with capacity planning tools
- Historical data retention beyond 6 months
- Custom date range selection 