#!/usr/bin/env python3
"""
Test script for Peak Period Analysis functionality
"""

import os
import sys
import django
from datetime import datetime, timedelta
import random

# Add the project root to the Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from database_monitoring.models import DatabaseServer, SQLServerMetrics, DatabaseQuery
from database_monitoring.views.ml_views import get_peak_period_analysis
from django.utils import timezone

def test_peak_analysis():
    """Test the peak period analysis functionality"""
    print("🔍 Testing Peak Period Analysis...")
    
    # Get the first available server
    servers = DatabaseServer.objects.filter(is_active=True)
    if not servers:
        print("❌ No active servers found")
        return
    
    server = servers.first()
    print(f"📊 Testing with server: {server.name} ({server.hostname})")
    
    # Check if we have recent metrics
    recent_metrics = SQLServerMetrics.objects.filter(
        server=server,
        timestamp__gte=timezone.now() - timedelta(hours=24)
    ).count()
    
    print(f"📈 Found {recent_metrics} metrics in the last 24 hours")
    
    if recent_metrics < 10:
        print("⚠️  Not enough metrics for meaningful peak analysis")
        print("   Creating some sample metrics for testing...")
        
        # Create some sample metrics with peaks
        base_time = timezone.now() - timedelta(hours=2)
        
        for i in range(20):
            timestamp = base_time + timedelta(minutes=i * 5)
            
            # Create some peak periods
            if i in [5, 6, 7]:  # Peak period 1
                cpu_usage = random.uniform(85, 95)
                memory_usage = random.uniform(80, 90)
            elif i in [12, 13, 14]:  # Peak period 2
                cpu_usage = random.uniform(75, 85)
                memory_usage = random.uniform(70, 80)
            else:
                cpu_usage = random.uniform(20, 60)
                memory_usage = random.uniform(30, 70)
            
            SQLServerMetrics.objects.create(
                server=server,
                timestamp=timestamp,
                cpu_usage_percent=cpu_usage,
                memory_percentage_used=memory_usage,
                user_connections=random.randint(10, 50),
                buffer_cache_hit_ratio=random.uniform(85, 99),
                page_reads_per_sec=random.randint(100, 1000),
                page_writes_per_sec=random.randint(50, 500)
            )
        
        print("✅ Created sample metrics with peak periods")
    
    # Check if we have queries
    recent_queries = DatabaseQuery.objects.filter(
        server=server,
        last_execution__gte=timezone.now() - timedelta(hours=24)
    ).count()
    
    print(f"🔍 Found {recent_queries} queries in the last 24 hours")
    
    if recent_queries < 5:
        print("⚠️  Not enough queries for meaningful analysis")
        print("   Creating some sample queries for testing...")
        
        # Create some sample queries
        sample_queries = [
            "SELECT * FROM large_table WHERE complex_condition = 'value' ORDER BY timestamp DESC",
            "UPDATE users SET last_login = GETDATE() WHERE user_id IN (SELECT user_id FROM active_sessions)",
            "SELECT COUNT(*) FROM orders WHERE created_date >= DATEADD(day, -30, GETDATE())",
            "INSERT INTO audit_log (action, user_id, timestamp) VALUES ('login', @user_id, GETDATE())",
            "SELECT * FROM products p JOIN categories c ON p.category_id = c.id WHERE p.price > 100"
        ]
        
        base_time = timezone.now() - timedelta(hours=1)
        
        for i, query_text in enumerate(sample_queries):
            # Create queries around peak times
            if i < 3:  # First 3 queries during peak period
                execution_time = base_time + timedelta(minutes=30 + i * 2)
                duration = random.randint(5000, 15000)  # 5-15 seconds
                cpu_usage = random.randint(8000, 20000)  # High CPU
            else:
                execution_time = base_time + timedelta(minutes=45 + i * 2)
                duration = random.randint(100, 1000)  # Normal duration
                cpu_usage = random.randint(100, 1000)  # Normal CPU
            
            DatabaseQuery.objects.create(
                server=server,
                query_text=query_text,
                query_hash=f"test_hash_{i}",
                avg_duration_ms=duration,
                total_cpu_ms=cpu_usage,
                execution_count=random.randint(1, 10),
                total_reads=random.randint(1000, 100000),
                total_writes=random.randint(100, 10000),
                username=f"test_user_{i}",
                application_name="TestApp",
                last_execution=execution_time
            )
        
        print("✅ Created sample queries with varying performance characteristics")
    
    # Now test the peak analysis
    print("\n🔍 Running peak period analysis...")
    
    try:
        peak_analysis = get_peak_period_analysis(server)
        
        if 'error' in peak_analysis:
            print(f"❌ Error in peak analysis: {peak_analysis['error']}")
            return
        
        print(f"✅ Peak analysis completed successfully!")
        print(f"📊 Analysis period: {peak_analysis['analysis_period']}")
        print(f"📈 Total peak periods found: {peak_analysis['total_peak_periods_found']}")
        print(f"🎯 Peak thresholds: CPU > {peak_analysis['thresholds']['cpu_threshold']}%, Memory > {peak_analysis['thresholds']['memory_threshold']}%")
        
        if peak_analysis['peak_analysis']:
            print(f"\n🔍 Found {len(peak_analysis['peak_analysis'])} analyzed peak periods:")
            
            for i, peak in enumerate(peak_analysis['peak_analysis']):
                print(f"\n--- Peak Period #{i+1} ---")
                print(f"⏰ Time: {peak['peak_time']}")
                print(f"🔥 Peak Types: {', '.join(peak['peak_types'])}")
                print(f"💻 CPU Usage: {peak['cpu_usage']}%")
                print(f"🧠 Memory Usage: {peak['memory_usage']}%")
                
                query = peak['max_time_query']
                print(f"🔍 Causal Query: {query['query_text'][:100]}...")
                print(f"⏱️  Duration: {query['avg_duration_ms']}ms")
                print(f"💻 CPU Usage: {query['total_cpu_ms']}ms")
                print(f"👤 User: {query['username']}")
                
                prob = peak['probability_analysis']
                print(f"📊 Causality Probability:")
                print(f"   Overall: {prob['overall_cause_probability']}%")
                print(f"   CPU Cause: {prob['cpu_cause_probability']}%")
                print(f"   Memory Cause: {prob['memory_cause_probability']}%")
                print(f"   Confidence: {prob['confidence_level']}")
        else:
            print("ℹ️  No peak periods were analyzed (this is normal if no significant peaks were detected)")
        
        print("\n✅ Peak analysis test completed successfully!")
        
    except Exception as e:
        print(f"❌ Error during peak analysis: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_peak_analysis() 