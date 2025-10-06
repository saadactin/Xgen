#!/usr/bin/env python
"""
Trigger Data Collection for ML Predictions

This script ensures we have recent live data for AI/ML predictions
by triggering database metrics collection.
"""

import os
import sys
import django
import requests
from datetime import datetime, timedelta

# Add the project directory to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from django.utils import timezone
from database_monitoring.models import DatabaseServer, SQLServerMetrics
from database_monitoring.views.sqlserver_views import collect_server_metrics

def check_data_freshness():
    """Check if we have recent data for ML predictions"""
    print("🔍 Checking data freshness for ML predictions...")
    
    servers = DatabaseServer.objects.all()
    
    for server in servers:
        # Check last data point
        last_metric = SQLServerMetrics.objects.filter(
            server=server
        ).order_by('-timestamp').first()
        
        if last_metric:
            time_diff = timezone.now() - last_metric.timestamp
            hours_old = time_diff.total_seconds() / 3600
            
            print(f"📊 {server.name}: Last data {hours_old:.1f} hours ago")
            
            if hours_old > 2:  # Data older than 2 hours
                print(f"⚠️  {server.name}: Data is stale, triggering collection...")
                try:
                    # Trigger data collection
                    collect_server_metrics(None, server.id)
                    print(f"✅ {server.name}: Data collection triggered")
                except Exception as e:
                    print(f"❌ {server.name}: Collection failed - {str(e)}")
            else:
                print(f"✅ {server.name}: Data is fresh")
        else:
            print(f"❌ {server.name}: No data found, triggering initial collection...")
            try:
                collect_server_metrics(None, server.id)
                print(f"✅ {server.name}: Initial collection triggered")
            except Exception as e:
                print(f"❌ {server.name}: Collection failed - {str(e)}")

def get_data_summary():
    """Get summary of available data for ML"""
    print("\n📈 Data Summary for ML Predictions:")
    print("=" * 50)
    
    servers = DatabaseServer.objects.all()
    
    for server in servers:
        print(f"\n🖥️  {server.name} ({server.hostname})")
        
        # Get data counts
        total_points = SQLServerMetrics.objects.filter(server=server).count()
        recent_points = SQLServerMetrics.objects.filter(
            server=server,
            timestamp__gte=timezone.now() - timedelta(days=7)
        ).count()
        
        print(f"   📊 Total data points: {total_points}")
        print(f"   📅 Last 7 days: {recent_points}")
        
        # Check data completeness
        if recent_points >= 168:  # 7 days * 24 hours
            print(f"   ✅ Sufficient data for advanced ML models")
        elif recent_points >= 48:  # 2 days
            print(f"   ⚠️  Limited data - basic models only")
        else:
            print(f"   ❌ Insufficient data for ML predictions")
        
        # Check available metrics
        if total_points > 0:
            sample_metric = SQLServerMetrics.objects.filter(server=server).first()
            available_metrics = []
            
            if hasattr(sample_metric, 'cpu_usage_percent') and sample_metric.cpu_usage_percent is not None:
                available_metrics.append('CPU Usage')
            if hasattr(sample_metric, 'memory_usage_percent') and sample_metric.memory_usage_percent is not None:
                available_metrics.append('Memory Usage')
            if hasattr(sample_metric, 'user_connections') and sample_metric.user_connections is not None:
                available_metrics.append('User Connections')
                
            print(f"   📋 Available metrics: {', '.join(available_metrics) if available_metrics else 'None'}")

def ensure_ml_readiness():
    """Ensure system is ready for ML predictions"""
    print("\n🧠 ML Readiness Check:")
    print("=" * 30)
    
    servers = DatabaseServer.objects.all()
    ready_servers = 0
    
    for server in servers:
        # Check minimum data requirements
        recent_data = SQLServerMetrics.objects.filter(
            server=server,
            timestamp__gte=timezone.now() - timedelta(days=2)
        ).count()
        
        if recent_data >= 20:  # Minimum 20 data points
            print(f"✅ {server.name}: Ready for ML predictions ({recent_data} points)")
            ready_servers += 1
        else:
            print(f"❌ {server.name}: Not ready ({recent_data} points, need 20+)")
    
    print(f"\n📊 Summary: {ready_servers}/{len(servers)} servers ready for ML")
    
    if ready_servers == 0:
        print("\n⚠️  No servers ready for ML predictions!")
        print("💡 Recommendations:")
        print("   1. Ensure database connections are working")
        print("   2. Check if metric collection is running")
        print("   3. Wait for more data to accumulate")
        print("   4. Run: python manage.py collect_metrics")
    
    return ready_servers > 0

def main():
    print("🚀 ActMon ML Data Collection & Readiness Check")
    print("=" * 60)
    
    try:
        # Check and trigger data collection if needed
        check_data_freshness()
        
        # Get data summary
        get_data_summary()
        
        # Check ML readiness
        ml_ready = ensure_ml_readiness()
        
        if ml_ready:
            print("\n🎉 System is ready for enhanced ML predictions!")
            print("\n📋 Next steps:")
            print("   1. Visit your ML dashboard: /database/ml/{server_id}/")
            print("   2. Train advanced models using 'Train AI Models' button")
            print("   3. Explore advanced AI predictions and insights")
        else:
            print("\n⏳ System needs more data before ML predictions are available")
            print("   Please wait for data collection or manually trigger it")
        
    except Exception as e:
        print(f"❌ Error during data check: {str(e)}")
        return False
    
    return True

if __name__ == "__main__":
    success = main()
    if not success:
        sys.exit(1) 