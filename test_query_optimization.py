#!/usr/bin/env python3
"""
Test script to verify enhanced query optimization using stored hash data
"""

import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from database_monitoring.models import DatabaseServer
from database_monitoring.ml.recommendation_service import MLRecommendationService

def test_query_optimization():
    """Test the enhanced query optimization system"""
    
    print("🔍 Testing Enhanced Query Optimization System")
    print("=" * 60)
    
    # Get the first server
    server = DatabaseServer.objects.first()
    if not server:
        print("❌ No servers found")
        return
    
    print(f"📊 Testing query optimization for server: {server.name}")
    print()
    
    service = MLRecommendationService()
    
    try:
        # Get query optimization suggestions
        result = service.get_query_optimization_suggestions(server)
        
        if 'error' in result:
            print(f"❌ Error: {result['error']}")
            return
        
        print(f"✅ Query optimization analysis completed!")
        print(f"📈 Total queries analyzed: {result.get('total_queries_analyzed', 0)}")
        print(f"🚨 Expensive queries found: {result.get('expensive_query_count', 0)}")
        print(f"💡 Optimization opportunities: {result.get('optimization_opportunities', 0)}")
        print(f"📋 Data sources used: {result.get('data_sources_used', [])}")
        print()
        
        # Show expensive queries
        expensive_queries = result.get('expensive_queries', [])
        if expensive_queries:
            print("🚨 Top Expensive Queries:")
            for i, query in enumerate(expensive_queries[:5], 1):
                print(f"  {i}. {query.get('query_text', 'N/A')[:100]}...")
                print(f"     Duration: {query.get('avg_duration_ms', 0):.1f}ms")
                print(f"     Risk Level: {query.get('risk_level', 'unknown')}")
                print(f"     Data Source: {query.get('data_source', 'unknown')}")
                print(f"     Predicted Improvement: {query.get('predicted_improvement', 0)}%")
                print()
        
        # Show suggestions
        suggestions = result.get('suggestions', [])
        if suggestions:
            print("💡 General Optimization Suggestions:")
            for i, suggestion in enumerate(suggestions, 1):
                print(f"  {i}. {suggestion.get('title', 'N/A')}")
                print(f"     Message: {suggestion.get('message', 'N/A')}")
                print(f"     Impact: {suggestion.get('impact', 'N/A')}")
                print(f"     Action: {suggestion.get('action', 'N/A')}")
                print()
        
        # Show index recommendations
        index_recommendations = result.get('index_recommendations', [])
        if index_recommendations:
            print("📊 Index Recommendations:")
            for i, rec in enumerate(index_recommendations[:5], 1):
                print(f"  {i}. {rec.get('recommendation', 'N/A')}")
                print(f"     Priority: {rec.get('priority', 'N/A')}")
                print(f"     Type: {rec.get('type', 'N/A')}")
                print()
        
        # Show query statistics
        query_stats = result.get('query_statistics', {})
        if query_stats:
            print("📈 Query Performance Statistics:")
            print(f"  Total queries: {query_stats.get('total_queries', 0)}")
            print(f"  Average duration: {query_stats.get('avg_duration_ms', 0):.1f}ms")
            print(f"  Max duration: {query_stats.get('max_duration_ms', 0):.1f}ms")
            print(f"  Slow queries: {query_stats.get('slow_queries', 0)}")
            print(f"  Very slow queries: {query_stats.get('very_slow_queries', 0)}")
            print(f"  High CPU queries: {query_stats.get('high_cpu_queries', 0)}")
            print()
        
    except Exception as e:
        print(f"❌ Error testing query optimization: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_query_optimization() 