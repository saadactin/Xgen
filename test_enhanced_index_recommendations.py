#!/usr/bin/env python3
"""
Test script to verify enhanced index recommendations with detailed SQL generation
"""

import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from database_monitoring.models import DatabaseServer
from database_monitoring.ml.recommendation_service import MLRecommendationService

def test_enhanced_index_recommendations():
    """Test the enhanced index recommendations with detailed SQL generation"""
    
    print("🔍 Testing Enhanced Index Recommendations")
    print("=" * 60)
    
    # Get the first server
    server = DatabaseServer.objects.first()
    if not server:
        print("❌ No servers found")
        return
    
    print(f"📊 Testing index recommendations for server: {server.name}")
    print()
    
    service = MLRecommendationService()
    
    try:
        # Get missing index recommendations directly
        missing_indexes = service._get_missing_index_recommendations(server)
        
        if not missing_indexes:
            print("ℹ️ No missing index recommendations found")
            return
        
        print(f"✅ Found {len(missing_indexes)} missing index recommendations")
        print()
        
        # Show detailed index recommendations
        for i, index in enumerate(missing_indexes[:5], 1):
            print(f"📊 Index Recommendation {i}:")
            print(f"  Table: {index['table_name']}")
            print(f"  Priority: {index['priority']}")
            print(f"  Impact: {index['avg_user_impact']:.1f}%")
            print(f"  Usage: {index['usage_description']}")
            print()
            
            if index['equality_columns']:
                print(f"  Equality Columns: {index['equality_columns']}")
            if index['inequality_columns']:
                print(f"  Inequality Columns: {index['inequality_columns']}")
            if index['included_columns']:
                print(f"  Included Columns: {index['included_columns']}")
            print()
            
            print(f"  Generated SQL:")
            print(f"  {index['create_index_sql']}")
            print()
            
            print(f"  Recommendation: {index['recommendation']}")
            print("  " + "="*50)
            print()
        
    except Exception as e:
        print(f"❌ Error testing enhanced index recommendations: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_enhanced_index_recommendations() 