#!/usr/bin/env python3
"""
Test auto-tuning suggestions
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

def test_auto_tuning():
    """Test the auto-tuning suggestions"""
    
    print("🔧 Testing Auto-Tuning Suggestions")
    print("=" * 60)
    
    # Get the first server
    server = DatabaseServer.objects.first()
    if not server:
        print("❌ No servers found")
        return
    
    print(f"📊 Testing for server: {server.name}")
    print()
    
    service = MLRecommendationService()
    
    # Test auto-tuning suggestions
    print("🎯 Testing Auto-Tuning Suggestions:")
    suggestions = service.get_auto_tuning_suggestions(server)
    
    if 'error' in suggestions:
        print(f"❌ Error: {suggestions['error']}")
        return
    
    summary = suggestions.get('summary', {})
    print(f"  Total Recommendations: {summary.get('total_recommendations', 0)}")
    print(f"  Critical Issues: {summary.get('critical_issues', 0)}")
    print(f"  High Priority: {summary.get('high_priority', 0)}")
    print(f"  Medium Priority: {summary.get('medium_priority', 0)}")
    
    suggestions_list = suggestions.get('suggestions', [])
    print(f"\n📋 Suggestions ({len(suggestions_list)}):")
    
    for i, suggestion in enumerate(suggestions_list, 1):
        print(f"  {i}. {suggestion.get('title', 'Unknown')}")
        print(f"     Type: {suggestion.get('type', 'unknown')}")
        print(f"     Impact: {suggestion.get('impact', 'unknown')}")
        print(f"     Priority: {suggestion.get('priority', 'unknown')}")
        print(f"     Improvement: {suggestion.get('estimated_improvement', 'unknown')}")
        print(f"     Action: {suggestion.get('action', 'No action specified')}")
        if suggestion.get('sql_example'):
            print(f"     SQL: {suggestion['sql_example'][:100]}...")
        print()
    
    print("=" * 60)
    print("✅ Auto-tuning suggestions test completed!")

if __name__ == "__main__":
    test_auto_tuning() 