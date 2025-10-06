#!/usr/bin/env python3
"""
Test script to verify query analysis API works
"""
import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from database_monitoring.models import DatabaseServer, DatabaseQuery
from database_monitoring.ml.ml_service import MLService
from django.utils import timezone
from datetime import timedelta
import pandas as pd

def test_query_analysis():
    """Test the query analysis functionality"""
    print("🔬 Testing Query Analysis...")
    
    try:
        # Get servers
        servers = DatabaseServer.objects.all()
        print(f"📊 Found {len(servers)} servers")
        
        for server in servers:
            print(f"\n📊 Testing server: {server.name}")
            
            # Get recent queries
            cutoff_time = timezone.now() - timedelta(hours=24)
            historical_queries = DatabaseQuery.objects.filter(
                server=server,
                last_execution__gte=cutoff_time
            ).values(
                'query_text', 'query_hash', 'avg_duration_ms', 'execution_count',
                'total_cpu_ms', 'last_execution'
            )
            
            print(f"  📝 Found {len(historical_queries)} queries in last 24 hours")
            
            if len(historical_queries) > 0:
                # Convert to DataFrame for analysis
                query_df = pd.DataFrame(list(historical_queries))
                print(f"  📊 DataFrame created with {len(query_df)} rows")
                
                # Use ML service to analyze
                ml_service = MLService()
                analysis = ml_service.query_analyzer.analyze_query_patterns(
                    server.id, query_df, 24
                )
                
                if analysis:
                    print("  ✅ Analysis completed successfully!")
                    print(f"    - Total queries: {analysis.get('total_queries', 0)}")
                    print(f"    - Unique queries: {analysis.get('unique_queries', 0)}")
                    print(f"    - Avg execution time: {analysis.get('avg_execution_time', 0):.2f} ms")
                    print(f"    - Slow queries: {len(analysis.get('slow_queries', []))}")
                    print(f"    - Frequent queries: {len(analysis.get('frequent_queries', []))}")
                    print(f"    - Resource intensive: {len(analysis.get('resource_intensive_queries', []))}")
                    
                    # Show some problematic queries
                    if analysis.get('slow_queries'):
                        print("\n  🐌 Top Slow Queries:")
                        for i, query in enumerate(analysis['slow_queries'][:3]):
                            print(f"    {i+1}. {query.get('avg_duration_ms', 0):.0f}ms - {query.get('query_text', 'No text')[:100]}...")
                    
                    if analysis.get('frequent_queries'):
                        print("\n  🔄 Top Frequent Queries:")
                        for i, query in enumerate(analysis['frequent_queries'][:3]):
                            print(f"    {i+1}. {query.get('execution_count', 0)} executions - {query.get('query_text', 'No text')[:100]}...")
                            
                    if analysis.get('resource_intensive_queries'):
                        print("\n  💻 Top Resource Intensive Queries:")
                        for i, query in enumerate(analysis['resource_intensive_queries'][:3]):
                            print(f"    {i+1}. {query.get('total_cpu_ms', 0):.0f}ms CPU - {query.get('query_text', 'No text')[:100]}...")
                
                else:
                    print("  ❌ Analysis failed")
            else:
                print("  ⚠️ No queries found for analysis")
                
    except Exception as e:
        print(f"❌ Error: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_query_analysis() 