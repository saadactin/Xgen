#!/usr/bin/env python3
"""
Simple Python Scheduler for ActMon Database Monitoring
Runs continuously without OS dependencies or signal handling issues
"""

import os
import sys
import time
import threading
import django
from datetime import datetime

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from django.core.management import call_command
from database_monitoring.models import DatabaseServer

class SimpleScheduler:
    def __init__(self, interval_minutes=10):
        self.interval_minutes = interval_minutes
        self.interval_seconds = interval_minutes * 60
        self.running = False
        self.thread = None
        
    def start(self):
        """Start the scheduler in a separate thread"""
        if self.running:
            print("Scheduler is already running!")
            return
            
        self.running = True
        self.thread = threading.Thread(target=self._run_scheduler, daemon=True)
        self.thread.start()
        print(f"✅ Simple scheduler started - collecting metrics every {self.interval_minutes} minutes")
        print("💡 This will run in the background. To stop, restart the Django server.")
        
    def stop(self):
        """Stop the scheduler"""
        self.running = False
        if self.thread:
            self.thread.join(timeout=5)
        print("🛑 Scheduler stopped")
        
    def _run_scheduler(self):
        """Main scheduler loop"""
        print(f"🔄 Starting scheduler loop - interval: {self.interval_minutes} minutes")
        
        while self.running:
            try:
                # Get current time
                now = datetime.now()
                print(f"\n📊 [{now.strftime('%Y-%m-%d %H:%M:%S')}] Collecting metrics...")
                
                # Collect metrics for all servers
                self._collect_metrics()
                
                # Wait for next interval
                print(f"⏰ Next collection in {self.interval_minutes} minutes...")
                time.sleep(self.interval_seconds)
                
            except KeyboardInterrupt:
                print("\n🛑 Received interrupt signal, stopping scheduler...")
                break
            except Exception as e:
                print(f"❌ Error in scheduler: {e}")
                print("🔄 Retrying in 60 seconds...")
                time.sleep(60)
                
    def _collect_metrics(self):
        """Collect metrics for all active servers"""
        try:
            # Get all active servers
            servers = DatabaseServer.objects.filter(is_active=True)
            
            if not servers.exists():
                print("ℹ️  No active servers found")
                return
                
            print(f"📊 Collecting metrics for {servers.count()} server(s)...")
            
            success_count = 0
            for server in servers:
                try:
                    print(f"  🔍 Processing {server.name}...")
                    
                    # Call the management command for this server
                    call_command('collect_sqlserver_metrics', server_id=str(server.id))
                    
                    print(f"  ✅ Collected metrics for {server.name}")
                    success_count += 1
                    
                except Exception as e:
                    print(f"  ❌ Failed to collect metrics for {server.name}: {e}")
                    
            print(f"📈 Collection complete: {success_count}/{servers.count()} servers successful")
            
        except Exception as e:
            print(f"❌ Error collecting metrics: {e}")

def main():
    """Main function to run the scheduler"""
    print("🚀 ActMon Simple Scheduler")
    print("=" * 50)
    
    # Create and start scheduler
    scheduler = SimpleScheduler(interval_minutes=10)
    
    try:
        scheduler.start()
        
        # Keep the main thread alive
        print("🔄 Scheduler is running in background...")
        print("💡 Press Ctrl+C to stop")
        
        while True:
            time.sleep(1)
            
    except KeyboardInterrupt:
        print("\n🛑 Stopping scheduler...")
        scheduler.stop()
        print("✅ Scheduler stopped successfully")

if __name__ == "__main__":
    main() 