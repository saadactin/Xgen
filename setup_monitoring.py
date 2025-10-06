#!/usr/bin/env python
"""
ActMon Database Monitoring Setup Script
=====================================

This script will automatically set up monitoring for all your database servers.
It will collect both server metrics and query performance data needed for 
the "Top Problem Categories" feature.

Usage:
    python setup_monitoring.py

What it does:
1. Tests connection to all your database servers
2. Collects initial server metrics (CPU, Memory, Connections, etc.)
3. Collects query performance data for problem analysis
4. Shows you what's working and what needs attention

"""

import os
import sys
import django

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from django.core.management import call_command
from database_monitoring.models import DatabaseServer
import logging

# Disable some logging for cleaner output
logging.getLogger('database_monitoring.utils').setLevel(logging.WARNING)

def main():
    print("🚀 ActMon Database Monitoring Setup")
    print("=" * 50)
    print()
    
    # Check if any servers exist
    servers = DatabaseServer.objects.all()
    if not servers.exists():
        print("❌ No database servers found!")
        print()
        print("📋 To get started:")
        print("1. Add your SQL Server using the web interface:")
        print("   http://127.0.0.1:8000/database/servers/add/")
        print("2. Or run: python add_sample_sqlserver.py")
        print("3. Then run this script again")
        return
    
    print(f"📋 Found {servers.count()} database server(s):")
    for server in servers:
        print(f"   • {server.name} ({server.hostname}:{server.port})")
    print()
    
    # Ask user what they want to do
    print("🎯 What would you like to do?")
    print("1. Test connections only (recommended first)")
    print("2. Set up full monitoring (metrics + query performance)")
    print("3. Exit")
    
    try:
        choice = input("\nEnter your choice (1-3): ").strip()
    except KeyboardInterrupt:
        print("\n\n👋 Setup cancelled by user")
        return
    
    if choice == "1":
        print("\n🔍 Testing connections to all servers...")
        print("-" * 40)
        call_command('start_monitoring', '--test-only')
        
    elif choice == "2":
        print("\n📊 Setting up full monitoring for all servers...")
        print("   This will collect server metrics AND query performance data")
        print("-" * 60)
        call_command('start_monitoring')
        
        print("\n🔄 AUTOMATION SETUP:")
        print("To keep your monitoring data fresh, you should run this regularly:")
        print()
        print("Option A - Manual (for testing):")
        print("   python manage.py collect_metrics")
        print()
        print("Option B - Automated (recommended):")
        print("   • Windows: Use Task Scheduler")
        print("   • Linux/Mac: Use cron job")
        print("   Example cron (every 15 minutes):")
        print("   */15 * * * * cd /path/to/ActMon && python manage.py collect_metrics")
        
    elif choice == "3":
        print("\n👋 Setup cancelled")
        return
        
    else:
        print("\n❌ Invalid choice. Please run the script again.")
        return
    
    print(f"\n✅ Setup complete!")
    print(f"🌐 Open your dashboard: http://127.0.0.1:8000/database/")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n👋 Setup interrupted by user")
    except Exception as e:
        print(f"\n❌ Setup failed: {str(e)}")
        print("Please check your database connections and try again.") 