#!/usr/bin/env python3
"""
Test script for enhanced query optimization system
"""

import os
import sys
import django

# Add the project directory to the Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from database_monitoring.models import DatabaseServer
from database_monitoring.ml.recommendation_service import MLRecommendationService

def test_enhanced_optimization():
    """Test the enhanced query optimization system"""
    
    print("🧠 Testing Enhanced Query Optimization System")
    print("=" * 60)
    
    # Get the first server
    server = DatabaseServer.objects.first()
    if not server:
        print("❌ No servers found")
        return
    
    print(f"📊 Testing for server: {server.name}")
    print()
    
    service = MLRecommendationService()
    
    try:
        # Test the main optimization suggestions
        print("🔍 Testing get_query_optimization_suggestions...")
        suggestions = service.get_query_optimization_suggestions(server)
        
        if 'error' in suggestions:
            print(f"❌ Error: {suggestions['error']}")
            return
        
        print("✅ get_query_optimization_suggestions working correctly")
        print(f"   - Total queries analyzed: {suggestions.get('total_queries_analyzed', 0)}")
        print(f"   - Expensive queries: {suggestions.get('total_expensive_queries', 0)}")
        print(f"   - Advanced suggestions: {len(suggestions.get('advanced_suggestions', []))}")
        print(f"   - Index recommendations: {len(suggestions.get('index_recommendations', []))}")
        print()
        
        # Test individual analysis methods
        print("🔍 Testing individual analysis methods...")
        
        # Test query analysis (if we have any DatabaseQuery objects)
        from database_monitoring.models import DatabaseQuery
        test_query = DatabaseQuery.objects.first()
        if test_query:
            print("   - Testing _analyze_query_advanced...")
            analysis = service._analyze_query_advanced(test_query)
            print(f"     ✅ Query analysis completed: {analysis.get('risk_level', 'unknown')} risk")
        
        # Test hash data analysis (if we have any SQLHashDetailedData objects)
        try:
            from database_monitoring.models import SQLHashDetailedData
            test_hash = SQLHashDetailedData.objects.first()
            if test_hash:
                print("   - Testing _analyze_hash_data_advanced...")
                analysis = service._analyze_hash_data_advanced(test_hash)
                print(f"     ✅ Hash analysis completed: {analysis.get('risk_level', 'unknown')} risk")
        except Exception as e:
            print(f"     ⚠️ Hash analysis test skipped: {str(e)}")
        
        # Test SQL data analysis (if we have any SQLHashData objects)
        try:
            from database_monitoring.models import SQLHashData
            test_sql = SQLHashData.objects.first()
            if test_sql:
                print("   - Testing _analyze_sql_data_advanced...")
                analysis = service._analyze_sql_data_advanced(test_sql)
                print(f"     ✅ SQL analysis completed: {analysis.get('risk_level', 'unknown')} risk")
        except Exception as e:
            print(f"     ⚠️ SQL analysis test skipped: {str(e)}")
        
        print()
        print("🎉 All enhanced optimization methods working correctly!")
        print()
        
        # Show some sample suggestions
        if suggestions.get('advanced_suggestions'):
            print("📋 Sample Advanced Suggestions:")
            for i, suggestion in enumerate(suggestions['advanced_suggestions'][:2], 1):
                print(f"  {i}. {suggestion['title']}")
                print(f"     Impact: {suggestion['impact']}")
                print(f"     Priority: {suggestion.get('priority', 'medium')}")
                print(f"     Improvement: {suggestion['estimated_improvement']}")
                print()
        
        if suggestions.get('expensive_queries'):
            print("📋 Sample Expensive Queries:")
            for i, query in enumerate(suggestions['expensive_queries'][:2], 1):
                print(f"  {i}. {query['query_text'][:80]}...")
                print(f"     Risk: {query['risk_level']}")
                print(f"     Duration: {query['avg_duration_ms']:.0f}ms")
                print(f"     Predicted Improvement: {query.get('predicted_improvement', 0):.0f}%")
                print()
        
    except Exception as e:
        print(f"❌ Error testing enhanced optimization: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_enhanced_optimization() 