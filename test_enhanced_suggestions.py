#!/usr/bin/env python3
"""
Test enhanced query optimization suggestions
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

def test_enhanced_suggestions():
    """Test the enhanced query optimization suggestions"""
    
    print("🧠 Testing Enhanced Query Optimization Suggestions")
    print("=" * 60)
    
    # Get the first server
    server = DatabaseServer.objects.first()
    if not server:
        print("❌ No servers found")
        return
    
    print(f"📊 Testing for server: {server.name}")
    print()
    
    service = MLRecommendationService()
    
    # Test pattern analysis with sample queries
    test_queries = [
        "SELECT * FROM SYS WHERE id = 1 AND name LIKE '%test%'",
        "SELECT id, name FROM Users WHERE UPPER(email) = 'TEST@EXAMPLE.COM' ORDER BY created_date",
        "SELECT * FROM Orders WHERE status IN ('pending', 'processing') GROUP BY customer_id",
        "SELECT o.*, c.name FROM Orders o JOIN Customers c ON o.customer_id = c.id WHERE o.status = 'active'"
    ]
    
    print("🔍 Testing Pattern Analysis:")
    for i, query in enumerate(test_queries, 1):
        print(f"\n  {i}. Query: {query[:50]}...")
        patterns = service._analyze_query_patterns(query)
        
        if patterns:
            print(f"     Patterns found: {list(patterns.keys())}")
            for pattern, details in patterns.items():
                if pattern == 'table_scans':
                    tables = details.get('tables', [])
                    print(f"       Table scans: {tables}")
                elif pattern == 'missing_indexes':
                    columns = details.get('columns', [])
                    print(f"       Missing indexes: {columns}")
                elif pattern == 'functions_in_where':
                    funcs = details.get('functions', {})
                    print(f"       Functions: {funcs}")
                elif pattern == 'leading_wildcards':
                    patterns_list = details.get('patterns', [])
                    print(f"       Wildcard patterns: {patterns_list}")
                elif pattern == 'select_star':
                    tables = details.get('tables', [])
                    print(f"       SELECT * tables: {tables}")
        else:
            print("     No patterns detected")
    
    print("\n" + "=" * 60)
    print("🎯 Testing Index Suggestions:")
    
    # Test index suggestion generation
    from database_monitoring.models import DatabaseQuery
    
    # Create a mock query object for testing
    class MockQuery:
        def __init__(self, query_text):
            self.query_text = query_text
            self.avg_duration_ms = 1000
            self.execution_count = 10
            self.total_cpu_ms = 5000
            self.total_reads = 10000
    
    test_query = MockQuery("SELECT * FROM SYS WHERE id = 1 AND name LIKE '%test%' ORDER BY created_date")
    
    # Analyze the query
    analysis = service._analyze_query_advanced(test_query)
    
    print(f"  Risk Level: {analysis.get('risk_level', 'unknown')}")
    print(f"  Predicted Improvement: {analysis.get('predicted_improvement', 0)}%")
    
    suggestions = analysis.get('suggestions', [])
    print(f"  Suggestions: {len(suggestions)}")
    
    for i, suggestion in enumerate(suggestions, 1):
        print(f"    {i}. {suggestion.get('title', 'Unknown')}")
        print(f"       Impact: {suggestion.get('impact', 'unknown')}")
        print(f"       Improvement: {suggestion.get('estimated_improvement', 'unknown')}")
        print(f"       Action: {suggestion.get('action', 'No action specified')}")
        if suggestion.get('sql_example'):
            print(f"       SQL: {suggestion['sql_example'][:100]}...")
    
    index_suggestions = analysis.get('index_suggestions', [])
    print(f"  Index Suggestions: {len(index_suggestions)}")
    
    for i, index_sugg in enumerate(index_suggestions, 1):
        print(f"    {i}. Table: {index_sugg.get('table', 'unknown')}")
        print(f"       Columns: {index_sugg.get('columns', 'unknown')}")
        print(f"       Type: {index_sugg.get('type', 'unknown')}")
        print(f"       SQL: {index_sugg.get('sql', 'No SQL provided')}")
    
    print("\n" + "=" * 60)
    print("✅ Enhanced suggestions test completed!")

if __name__ == "__main__":
    test_enhanced_suggestions() 