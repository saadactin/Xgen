from apscheduler.schedulers.background import BackgroundScheduler
from django_apscheduler.jobstores import DjangoJobStore
from django.core.management import call_command
from django.utils import timezone
import logging

scheduler = None

def collect_metrics_job():
    """Collect SQL Server metrics"""
    try:
        call_command('collect_sqlserver_metrics')
        logging.getLogger(__name__).info('✅ Metrics collection job completed successfully')
    except Exception as e:
        logging.getLogger(__name__).error(f'❌ Error running collect_sqlserver_metrics: {e}')

def collect_sql_hash_timeseries_job():
    """Collect SQL hash time series data"""
    try:
        call_command('collect_sql_hash_timeseries')
        logging.getLogger(__name__).info('✅ SQL hash time series collection job completed successfully')
    except Exception as e:
        logging.getLogger(__name__).error(f'❌ Error running collect_sql_hash_timeseries: {e}')

def monitor_server_status_job():
    """Monitor server status and update online/offline status"""
    try:
        from .utils import SQLServerConnector
        from .models import DatabaseServer
        from django.utils import timezone
        
        # Check all servers status
        servers = DatabaseServer.objects.filter(is_active=True)
        logger = logging.getLogger(__name__)
        
        logger.info(f'🔍 Checking status for {servers.count()} servers...')
        
        online_count = 0
        for server in servers:
            try:
                # Test connection directly
                connector = SQLServerConnector(server)
                success, message = connector.test_connection()
                
                if success:
                    if server.status != 'online':
                        server.status = 'online'
                        server.last_monitored = timezone.now()
                        server.save(update_fields=['status', 'last_monitored'])
                        logger.info(f'✓ {server.name} is now ONLINE')
                    online_count += 1
                else:
                    if server.status != 'offline':
                        server.status = 'offline'
                        server.last_monitored = timezone.now()
                        server.save(update_fields=['status', 'last_monitored'])
                        logger.warning(f'✗ {server.name} is now OFFLINE')
                        
            except Exception as e:
                if server.status != 'error':
                    server.status = 'error'
                    server.last_monitored = timezone.now()
                    server.save(update_fields=['status', 'last_monitored'])
                    logger.error(f'✗ {server.name} ERROR: {str(e)}')
        
        logger.info(f'✅ Server status check completed: {online_count}/{servers.count()} online')
        
    except Exception as e:
        logging.getLogger(__name__).error(f'❌ Error in server status monitoring job: {e}')

def start():
    global scheduler
    if scheduler is not None and scheduler.running:
        return  # Already running
    
    logger = logging.getLogger(__name__)
    logger.info('🚀 Starting ActMon background scheduler...')
    
    scheduler = BackgroundScheduler()
    scheduler.add_jobstore(DjangoJobStore(), "default")
    
    # Add metrics collection job (every 10 minutes)
    scheduler.add_job(
        collect_metrics_job,
        'interval',
        minutes=10,
        id='collect_metrics_job',
        replace_existing=True,
        name='Collect SQL Server Metrics'
    )
    
    # Add SQL hash time series collection job (every 5 minutes)
    scheduler.add_job(
        collect_sql_hash_timeseries_job,
        'interval',
        minutes=5,
        id='collect_sql_hash_timeseries_job',
        replace_existing=True,
        name='Collect SQL Hash Time Series'
    )
    
    # TEMPORARILY DISABLED: Add server status monitoring job (every 5 minutes)
    # This was causing conflicts with the collect_metrics job status updates
    # scheduler.add_job(
    #     monitor_server_status_job,
    #     'interval',
    #     minutes=5,
    #     id='monitor_server_status_job',
    #     replace_existing=True,
    #     name='Monitor Server Status'
    # )
    
    scheduler.start()
    logger.info('✅ ActMon background scheduler started successfully')
    logger.info('📊 Jobs scheduled:')
    logger.info('   - Metrics collection: every 10 minutes')
    logger.info('   - SQL hash time series: every 5 minutes')
    # logger.info('   - Server status monitoring: every 5 minutes')  # Disabled 