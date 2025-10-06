#!/usr/bin/env python3
"""
Test script to verify enhanced query optimization with clickable links and accurate suggestions
"""

import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from database_monitoring.models import DatabaseServer
from database_monitoring.ml.recommendation_service import MLRecommendationService

def test_enhanced_query_optimization():
    """Test the enhanced query optimization with clickable links and accurate suggestions"""
    
    print("🔍 Testing Enhanced Query Optimization")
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
        suggestions = service.get_query_optimization_suggestions(server)
        
        if 'error' in suggestions:
            print(f"❌ Error: {suggestions['error']}")
            return
        
        print("✅ Query optimization suggestions generated successfully")
        print()
        
        # Show summary
        print(f"📊 Summary:")
        print(f"  Total Queries Analyzed: {suggestions.get('total_queries_analyzed', 0)}")
        print(f"  Expensive Queries: {suggestions.get('total_expensive_queries', 0)}")
        print(f"  Data Sources: {', '.join(suggestions.get('data_sources', []))}")
        print()
        
        # Show performance stats
        performance_stats = suggestions.get('performance_stats', {})
        if performance_stats:
            print("📈 Performance Statistics:")
            print(f"  Average Duration: {performance_stats.get('avg_duration', 0):.0f}ms")
            print(f"  Slow Queries: {performance_stats.get('slow_queries', 0)}")
            print(f"  Very Slow Queries: {performance_stats.get('very_slow_queries', 0)}")
            print()
        
        # Show expensive queries with links
        expensive_queries = suggestions.get('expensive_queries', [])
        if expensive_queries:
            print("🚨 Expensive Queries:")
            for i, query in enumerate(expensive_queries[:3], 1):
                print(f"  {i}. {query['query_text'][:100]}...")
                print(f"     Link: {query['query_link']}")
                print(f"     Risk: {query['risk_level']}")
                print(f"     Duration: {query['avg_duration_ms']:.0f}ms")
                print(f"     Executions: {query['execution_count']}")
                print(f"     Data Source: {query['data_source']}")
                
                if query.get('optimization_suggestions'):
                    print(f"     Optimization Suggestions: {len(query['optimization_suggestions'])}")
                    for suggestion in query['optimization_suggestions'][:2]:
                        print(f"       - {suggestion['title']} ({suggestion['estimated_improvement']})")
                print()
        else:
            print("ℹ️ No expensive queries found")
            print()
        
        # Show index recommendations
        index_recommendations = suggestions.get('index_recommendations', [])
        if index_recommendations:
            print("📊 Index Recommendations:")
            for i, rec in enumerate(index_recommendations[:3], 1):
                print(f"  {i}. {rec['table_name']}")
                print(f"     Priority: {rec['priority']}")
                print(f"     Impact: {rec.get('avg_user_impact', 0):.1f}%")
                if rec.get('create_index_sql'):
                    print(f"     SQL: {rec['create_index_sql'][:100]}...")
                print()
        else:
            print("ℹ️ No index recommendations found")
            print()
        
        # Show advanced suggestions
        advanced_suggestions = suggestions.get('advanced_suggestions', [])
        if advanced_suggestions:
            print("🧠 AI-Powered Optimization Strategies:")
            for i, suggestion in enumerate(advanced_suggestions[:3], 1):
                print(f"  {i}. {suggestion['title']}")
                print(f"     Impact: {suggestion['impact']}")
                print(f"     Priority: {suggestion.get('priority', 'medium')}")
                print(f"     Improvement: {suggestion['estimated_improvement']}")
                print(f"     Action: {suggestion.get('action', 'N/A')}")
                print()
        else:
            print("ℹ️ No advanced suggestions found")
            print()
        
    except Exception as e:
        print(f"❌ Error testing enhanced query optimization: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_enhanced_query_optimization() 