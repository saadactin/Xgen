#!/usr/bin/env python3
"""
Test script to verify enhanced auto-tuning suggestions with specific recommendations
"""

import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from database_monitoring.models import DatabaseServer, SQLServerMetrics
from database_monitoring.ml.recommendation_service import MLRecommendationService
from django.db.models import Avg, Max
from django.utils import timezone
from datetime import timedelta

def test_enhanced_auto_tuning():
    """Test the enhanced auto-tuning suggestions with specific recommendations"""
    
    print("🔧 Testing Enhanced Auto Tuning Suggestions")
    print("=" * 60)
    
    # Get the first server
    server = DatabaseServer.objects.first()
    if not server:
        print("❌ No servers found")
        return
    
    print(f"📊 Testing auto-tuning suggestions for server: {server.name}")
    print()
    
    # Debug: Check metrics data types
    recent_metrics = SQLServerMetrics.objects.filter(
        server=server,
        timestamp__gte=timezone.now() - timedelta(hours=24)
    ).order_by('-timestamp')[:10]
    
    if recent_metrics:
        print("📊 Sample metrics data types:")
        for metric in recent_metrics[:3]:
            print(f"  CPU: {type(metric.cpu_usage_percent)} = {metric.cpu_usage_percent}")
            print(f"  Memory: {type(metric.memory_percentage_used)} = {metric.memory_percentage_used}")
            print(f"  Connections: {type(metric.user_connections)} = {metric.user_connections}")
            print()
    
    service = MLRecommendationService()
    
    try:
        # Get auto-tuning suggestions
        suggestions = service.get_auto_tuning_suggestions(server)
        
        if 'error' in suggestions:
            print(f"❌ Error: {suggestions['error']}")
            return
        
        print("✅ Auto-tuning suggestions generated successfully")
        print()
        
        # Show summary
        total_suggestions = (
            len(suggestions.get('memory_suggestions', [])) +
            len(suggestions.get('cpu_suggestions', [])) +
            len(suggestions.get('connection_suggestions', [])) +
            len(suggestions.get('configuration_recommendations', []))
        )
        
        print(f"📊 Summary:")
        print(f"  Total Recommendations: {total_suggestions}")
        print(f"  Memory Suggestions: {len(suggestions.get('memory_suggestions', []))}")
        print(f"  CPU Suggestions: {len(suggestions.get('cpu_suggestions', []))}")
        print(f"  Connection Suggestions: {len(suggestions.get('connection_suggestions', []))}")
        print(f"  Configuration Recommendations: {len(suggestions.get('configuration_recommendations', []))}")
        print()
        
        # Show configuration recommendations
        config_recommendations = suggestions.get('configuration_recommendations', [])
        if config_recommendations:
            print("🔧 Configuration Recommendations:")
            for i, rec in enumerate(config_recommendations, 1):
                print(f"  {i}. {rec['title']}")
                print(f"     Priority: {rec['priority']}")
                print(f"     Message: {rec['message']}")
                print(f"     Recommendation: {rec['recommendation']}")
                if 'impact' in rec:
                    print(f"     Impact: {rec['impact']}")
                if 'action' in rec:
                    print(f"     Action: {rec['action']}")
                print()
        else:
            print("ℹ️ No configuration recommendations found")
            print()
        
        # Show memory suggestions
        memory_suggestions = suggestions.get('memory_suggestions', [])
        if memory_suggestions:
            print("🧠 Memory Suggestions:")
            for i, suggestion in enumerate(memory_suggestions, 1):
                print(f"  {i}. {suggestion['title']}")
                print(f"     Type: {suggestion['type']}")
                print(f"     Message: {suggestion['message']}")
                print(f"     Recommendation: {suggestion['recommendation']}")
                print()
        else:
            print("ℹ️ No memory suggestions found")
            print()
        
        # Show CPU suggestions
        cpu_suggestions = suggestions.get('cpu_suggestions', [])
        if cpu_suggestions:
            print("⚡ CPU Suggestions:")
            for i, suggestion in enumerate(cpu_suggestions, 1):
                print(f"  {i}. {suggestion['title']}")
                print(f"     Type: {suggestion['type']}")
                print(f"     Message: {suggestion['message']}")
                print(f"     Recommendation: {suggestion['recommendation']}")
                print()
        else:
            print("ℹ️ No CPU suggestions found")
            print()
        
    except Exception as e:
        print(f"❌ Error testing enhanced auto-tuning suggestions: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_enhanced_auto_tuning() 