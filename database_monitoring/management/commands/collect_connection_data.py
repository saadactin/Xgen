#!/usr/bin/env python3
"""
Management command to collect connection data using the provided query
"""

import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from django.core.management.base import BaseCommand
from django.utils import timezone
import pytz
from database_monitoring.models import DatabaseServer, SConnectedDevices, SConnectedUsers, SUserSession, SSystemSession
from database_monitoring.utils import SQLServerConnector
import logging

logger = logging.getLogger(__name__)

class Command(BaseCommand):
    help = 'Collect connection data using the provided query and store in separate tables'

    def add_arguments(self, parser):
        parser.add_argument(
            '--server-id',
            type=str,
            help='Collect data for a specific server ID only',
        )

    def handle(self, *args, **options):
        servers = DatabaseServer.objects.filter(status='online')
        
        if options['server_id']:
            servers = servers.filter(id=options['server_id'])
        
        if not servers.exists():
            self.stdout.write(
                self.style.WARNING('No online SQL Server instances found.')
            )
            return

        self.stdout.write(f'Starting connection data collection for {servers.count()} server(s)...')
        
        for server in servers:
            self.stdout.write(f'--> Connecting to {server.hostname}:{server.port} ({server.name}) ...')
            try:
                self.collect_connection_data_for_server(server)
                self.stdout.write(
                    self.style.SUCCESS(f'✓ Collected connection data for {server.name}')
                )
            except Exception as e:
                self.stdout.write(
                    self.style.ERROR(f'✗ Failed to collect connection data for {server.name}: {str(e)}')
                )
                logger.error(f'Failed to collect connection data for server {server.name}: {str(e)}')
            self.stdout.write(f'<-- Finished {server.hostname}:{server.port} ({server.name})')

    def collect_connection_data_for_server(self, server):
        """Collect connection data for a specific server"""
        connector = SQLServerConnector(server)
        connection = connector._get_connection()
        cursor = connection.cursor()
        
        try:
            # Execute the provided query
            query = """
            SELECT 
                -- Connected Devices (distinct host machines)
                (SELECT COUNT(DISTINCT host_name) 
                 FROM sys.dm_exec_sessions 
                 WHERE is_user_process = 1 
                   AND host_name IS NOT NULL) AS [Connected Devices],

                -- Connected Users (distinct login names)
                (SELECT COUNT(DISTINCT login_name) 
                 FROM sys.dm_exec_sessions 
                 WHERE is_user_process = 1 
                   AND login_name IS NOT NULL) AS [Connected Users],

                -- Total Sessions (all sessions - user + system)
                (SELECT COUNT(*) 
                 FROM sys.dm_exec_sessions) AS [Total Sessions],

                -- User Sessions (for backward compatibility)
                (SELECT COUNT(*) 
                 FROM sys.dm_exec_sessions 
                 WHERE is_user_process = 1) AS [User Sessions],

                -- Time the report was generated
                GETDATE() AS [Report Generated At];
            """
            
            cursor.execute(query)
            result = cursor.fetchone()
            
            if result:
                connected_devices = result[0] if result[0] is not None else 0
                connected_users = result[1] if result[1] is not None else 0
                total_sessions = result[2] if result[2] is not None else 0
                user_sessions = result[3] if result[3] is not None else 0
                
                # Always use current time in IST for consistent timestamps
                ist_tz = pytz.timezone('Asia/Kolkata')
                report_time = timezone.now().astimezone(ist_tz)
                
                # Store data in separate tables
                SConnectedDevices.objects.create(
                    server=server,
                    connected_devices=connected_devices,
                    timestamp=report_time
                )
                
                SConnectedUsers.objects.create(
                    server=server,
                    connected_users=connected_users,
                    timestamp=report_time
                )
                
                # Store total sessions in SSystemSession (main sessions table)
                SSystemSession.objects.create(
                    server=server,
                    system_sessions=total_sessions,  # This now contains total sessions
                    timestamp=report_time
                )
                
                # Store user sessions separately for backward compatibility
                SUserSession.objects.create(
                    server=server,
                    user_sessions=user_sessions,
                    timestamp=report_time
                )
                
                self.stdout.write(f'  📊 Connected Devices: {connected_devices}')
                self.stdout.write(f'  👥 Connected Users: {connected_users}')
                self.stdout.write(f'  🔗 Total Sessions: {total_sessions}')
                self.stdout.write(f'  👤 User Sessions: {user_sessions}')
                
            else:
                self.stdout.write(
                    self.style.WARNING(f'No data returned for server {server.name}')
                )
                
        except Exception as e:
            logger.error(f'Error collecting connection data for server {server.name}: {str(e)}')
            raise
        finally:
            cursor.close()
            connection.close()

if __name__ == "__main__":
    command = Command()
    command.handle() 