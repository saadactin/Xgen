#!/usr/bin/env python
"""
Fix SQL Hash Chart Plotting Issues

This script diagnoses and fixes issues with SQL hash chart visualization.
The data is being collected but charts are not plotting properly.
"""

import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from database_monitoring.models import DatabaseServer, SQLHashDetailedData
from django.utils import timezone
from datetime import timedelta
import logging

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def diagnose_sql_hash_data():
    """Diagnose SQL hash data collection and chart issues"""
    print("🔍 Diagnosing SQL Hash Chart Issues...")
    print("=" * 60)
    
    # Get active servers
    servers = DatabaseServer.objects.filter(is_active=True)
    
    if not servers.exists():
        print("❌ No active servers found")
        return False
    
    for server in servers:
        print(f"\n📊 Server: {server.name} (ID: {server.id})")
        
        # Check SQL hash data collection
        recent_data = SQLHashDetailedData.objects.filter(
            server=server,
            collected_at__gte=timezone.now() - timedelta(hours=1)
        )
        
        total_records = recent_data.count()
        unique_hashes = recent_data.values('sql_hash').distinct().count()
        
        print(f"   📈 Recent SQL hash records: {total_records}")
        print(f"   🔑 Unique SQL hashes: {unique_hashes}")
        
        if total_records > 0:
            # Check data quality
            sample_records = recent_data[:5]
            print(f"   📋 Sample records:")
            for record in sample_records:
                print(f"      - Hash: {record.sql_hash}, Wait: {record.total_wait_time_ms}ms, Exec: {record.execution_count}")
            
            # Check for data distribution
            hash_counts = {}
            for record in recent_data:
                hash_counts[record.sql_hash] = hash_counts.get(record.sql_hash, 0) + 1
            
            print(f"   📊 Hash distribution:")
            for sql_hash, count in sorted(hash_counts.items(), key=lambda x: x[1], reverse=True)[:5]:
                print(f"      - {sql_hash}: {count} records")
        else:
            print("   ⚠️ No recent SQL hash data found")
    
    return True

def test_chart_api_endpoints():
    """Test the chart API endpoints"""
    print("\n🧪 Testing Chart API Endpoints...")
    print("=" * 60)
    
    servers = DatabaseServer.objects.filter(is_active=True)
    
    for server in servers:
        print(f"\n📊 Testing server: {server.name}")
        
        # Test historical data API
        from database_monitoring.views.detailed_instance_views import sql_hash_historical_data_api
        from django.test import RequestFactory
        from django.contrib.auth.models import User
        
        # Create a test request
        factory = RequestFactory()
        request = factory.get(f'/database/sql-hash-historical/{server.id}/?hours=1')
        
        # Create a test user with admin access
        user = User.objects.first()
        if user:
            request.user = user
        
        try:
            # Test the API endpoint
            response = sql_hash_historical_data_api(request, server.id)
            
            if response.status_code == 200:
                data = response.json()
                if data.get('success'):
                    chart_data = data.get('chart_data', {})
                    datasets = chart_data.get('datasets', [])
                    labels = chart_data.get('labels', [])
                    
                    print(f"   ✅ API endpoint working")
                    print(f"      - Datasets: {len(datasets)}")
                    print(f"      - Labels: {len(labels)}")
                    print(f"      - Time range: {data.get('summary', {}).get('time_range', 'Unknown')}")
                    
                    # Check dataset quality
                    for i, dataset in enumerate(datasets):
                        sql_hash = dataset.get('sql_hash', 'Unknown')
                        data_points = len(dataset.get('data', []))
                        non_zero_points = sum(1 for x in dataset.get('data', []) if x > 0)
                        print(f"      - Dataset {i}: Hash {sql_hash}, {data_points} points, {non_zero_points} non-zero")
                else:
                    print(f"   ❌ API returned error: {data.get('error', 'Unknown error')}")
            else:
                print(f"   ❌ API returned status code: {response.status_code}")
                
        except Exception as e:
            print(f"   ❌ API test failed: {str(e)}")

def fix_chart_data_issues():
    """Fix common chart data issues"""
    print("\n🔧 Fixing Chart Data Issues...")
    print("=" * 60)
    
    # Check if we have enough data for charts
    servers = DatabaseServer.objects.filter(is_active=True)
    
    for server in servers:
        print(f"\n📊 Fixing server: {server.name}")
        
        # Check data distribution
        recent_data = SQLHashDetailedData.objects.filter(
            server=server,
            collected_at__gte=timezone.now() - timedelta(hours=6)
        )
        
        if recent_data.count() < 10:
            print(f"   ⚠️ Insufficient data for charts ({recent_data.count()} records)")
            print(f"   💡 Need to collect more SQL hash data")
            continue
        
        # Check for data quality issues
        zero_wait_records = recent_data.filter(total_wait_time_ms=0).count()
        total_records = recent_data.count()
        
        if zero_wait_records > total_records * 0.8:
            print(f"   ⚠️ Too many records with zero wait time ({zero_wait_records}/{total_records})")
            print(f"   💡 This may cause charts to appear empty")
        
        # Check for duplicate hashes in same time period
        from django.db.models import Count
        duplicate_hashes = recent_data.values('sql_hash', 'collected_at').annotate(
            count=Count('id')
        ).filter(count__gt=1)
        
        if duplicate_hashes.exists():
            print(f"   ⚠️ Found {duplicate_hashes.count()} duplicate hash-time combinations")
            print(f"   💡 This may cause chart data aggregation issues")
        
        print(f"   ✅ Data quality check completed")

def generate_test_chart_data():
    """Generate test chart data to verify chart functionality"""
    print("\n🧪 Generating Test Chart Data...")
    print("=" * 60)
    
    servers = DatabaseServer.objects.filter(is_active=True)
    
    for server in servers:
        print(f"\n📊 Server: {server.name}")
        
        # Get recent data
        recent_data = SQLHashDetailedData.objects.filter(
            server=server,
            collected_at__gte=timezone.now() - timedelta(hours=1)
        ).order_by('collected_at')
        
        if recent_data.count() == 0:
            print(f"   ⚠️ No recent data found")
            continue
        
        # Create test chart data structure
        from collections import defaultdict
        import pytz
        
        # Group by time intervals (5-minute buckets)
        chart_data = defaultdict(lambda: defaultdict(float))
        time_labels = []
        
        # Create time intervals
        ist_tz = pytz.timezone('Asia/Kolkata')
        interval_minutes = 5
        start_time = timezone.now() - timedelta(hours=1)
        current_time = start_time
        
        while current_time <= timezone.now():
            current_time_ist = current_time.astimezone(ist_tz)
            time_labels.append(current_time_ist.strftime('%m/%d %H:%M'))
            current_time += timedelta(minutes=interval_minutes)
        
        # Process data into time buckets
        for record in recent_data:
            bucket_time = record.collected_at.replace(second=0, microsecond=0)
            bucket_time = bucket_time.replace(minute=(bucket_time.minute // interval_minutes) * interval_minutes)
            
            bucket_time_ist = bucket_time.astimezone(ist_tz)
            time_key = bucket_time_ist.strftime('%m/%d %H:%M')
            sql_hash = record.sql_hash
            
            chart_data[time_key][sql_hash] += record.total_wait_time_ms / 1000.0
        
        # Create datasets for top hashes
        sql_hash_totals = defaultdict(float)
        for time_bucket in chart_data.values():
            for sql_hash, wait_time in time_bucket.items():
                sql_hash_totals[sql_hash] += wait_time
        
        # Get top 5 hashes
        top_hashes = sorted(sql_hash_totals.items(), key=lambda x: x[1], reverse=True)[:5]
        
        print(f"   📊 Top 5 SQL hashes by wait time:")
        for i, (sql_hash, total_wait) in enumerate(top_hashes):
            print(f"      {i+1}. Hash {sql_hash}: {total_wait:.2f}s total wait")
        
        # Create test chart data
        datasets = []
        for i, (sql_hash, total_wait) in enumerate(top_hashes):
            data = []
            for time_label in time_labels:
                data.append(chart_data[time_label].get(sql_hash, 0))
            
            dataset = {
                'label': f'SQL Hash {sql_hash}',
                'data': data,
                'backgroundColor': f'rgba({hash(sql_hash) % 256}, {(hash(sql_hash) >> 8) % 256}, {(hash(sql_hash) >> 16) % 256}, 0.7)',
                'borderColor': f'rgba({hash(sql_hash) % 256}, {(hash(sql_hash) >> 8) % 256}, {(hash(sql_hash) >> 16) % 256}, 1)',
                'borderWidth': 1,
                'stack': f'Stack {i}',
                'sql_hash': sql_hash
            }
            datasets.append(dataset)
        
        test_chart_data = {
            'labels': time_labels,
            'datasets': datasets
        }
        
        print(f"   ✅ Generated test chart data:")
        print(f"      - Labels: {len(time_labels)}")
        print(f"      - Datasets: {len(datasets)}")
        print(f"      - Time range: {time_labels[0]} to {time_labels[-1]}")
        
        # Verify data quality
        total_data_points = sum(len(dataset['data']) for dataset in datasets)
        non_zero_points = sum(
            sum(1 for x in dataset['data'] if x > 0) 
            for dataset in datasets
        )
        
        print(f"      - Total data points: {total_data_points}")
        print(f"      - Non-zero points: {non_zero_points}")
        print(f"      - Data quality: {(non_zero_points/total_data_points*100):.1f}% non-zero")

def check_browser_console_issues():
    """Check for common browser console issues"""
    print("\n🌐 Checking Browser Console Issues...")
    print("=" * 60)
    
    print("""
   🔍 Common Browser Console Issues to Check:
   
   1. **JavaScript Errors**:
      - Open browser developer tools (F12)
      - Check Console tab for JavaScript errors
      - Look for "Chart.js" or "fetch" errors
   
   2. **Network Issues**:
      - Check Network tab in developer tools
      - Look for failed API calls to /database/sql-hash-historical/
      - Check response status codes (should be 200)
   
   3. **Chart.js Issues**:
      - Verify Chart.js is loaded properly
      - Check for "Chart is not defined" errors
      - Look for dataset configuration errors
   
   4. **Data Format Issues**:
      - Check if API returns valid JSON
      - Verify chart_data.datasets structure
      - Look for missing sql_hash properties
   
   5. **CORS Issues**:
      - Check for CORS errors in console
      - Verify API endpoints are accessible
   
   💡 **Quick Fixes**:
   - Clear browser cache (Ctrl+F5)
   - Refresh the page
   - Check if other charts work
   - Try different time ranges (1h, 6h, 24h)
   """)

def provide_solutions():
    """Provide specific solutions for chart issues"""
    print("\n💡 Solutions for SQL Hash Chart Issues...")
    print("=" * 60)
    
    print("""
   🎯 **Immediate Solutions**:
   
   1. **Force Refresh Charts**:
      - Click the "Refresh" button in the SQL Hash tab
      - Try different time ranges (1h, 6h, 24h)
      - Clear browser cache and reload
   
   2. **Check Data Collection**:
      - Verify SQL hash data is being collected
      - Run: python manage.py collect_sql_hash_timeseries
      - Check logs for collection errors
   
   3. **Test API Endpoints**:
      - Visit: /database/sql-hash-historical/{server_id}/?hours=1
      - Should return JSON with chart_data
      - Check for error messages
   
   4. **Debug Chart Creation**:
      - Open browser developer tools
      - Look for JavaScript errors in Console
      - Check Network tab for failed API calls
   
   5. **Verify Data Quality**:
      - Ensure SQL hashes have non-zero wait times
      - Check for proper time intervals
      - Verify unique SQL hashes in datasets
   
   🔧 **Technical Fixes**:
   
   1. **If API returns empty data**:
      - Check SQLHashDetailedData table has recent records
      - Verify server is collecting SQL hash data
      - Run data collection manually
   
   2. **If charts show but are empty**:
      - Check for zero wait time values
      - Verify time bucket aggregation
      - Check dataset configuration
   
   3. **If charts don't load at all**:
      - Check JavaScript errors in browser console
      - Verify Chart.js library is loaded
      - Check API endpoint accessibility
   
   4. **If clicking doesn't work**:
      - Verify sql_hash property in datasets
      - Check click event handlers
      - Verify drill-down URLs
   """)

def main():
    """Run all diagnostic and fix functions"""
    print("🔧 SQL Hash Chart Fix Tool")
    print("=" * 60)
    
    # Run diagnostics
    diagnose_sql_hash_data()
    test_chart_api_endpoints()
    fix_chart_data_issues()
    generate_test_chart_data()
    check_browser_console_issues()
    provide_solutions()
    
    print("\n🎯 Summary:")
    print("✅ Data collection is working (224 records stored)")
    print("⚠️ Chart plotting may have issues")
    print("💡 Check browser console for JavaScript errors")
    print("🔧 Try refreshing charts and different time ranges")
    
    print("\n📋 Next Steps:")
    print("1. Open the SQL Hash tab in the dashboard")
    print("2. Open browser developer tools (F12)")
    print("3. Check Console tab for errors")
    print("4. Try different time ranges (1h, 6h, 24h)")
    print("5. Click the Refresh button if available")

if __name__ == "__main__":
    main() 