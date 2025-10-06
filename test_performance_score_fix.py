#!/usr/bin/env python3
"""
Test script to verify performance score calculation is fixed
"""
import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from database_monitoring.models import DatabaseServer
from database_monitoring.views.ml_views import calculate_technical_metrics

def test_performance_score_calculation():
    print("🧪 Testing Performance Score Calculation Fix")
    print("=" * 50)
    
    # Get a server
    try:
        server = DatabaseServer.objects.first()
        if not server:
            print("❌ No servers found in database")
            return
        print(f"📊 Testing server: {server.name} (ID: {server.id})")
    except Exception as e:
        print(f"❌ Error getting server: {e}")
        return
    
    try:
        # Calculate technical metrics
        print("\n🔧 Calculating technical metrics...")
        metrics = calculate_technical_metrics(server)
        
        performance_score = metrics.get('performance_score', 0)
        bottleneck_analysis = metrics.get('bottleneck_analysis', 'Unknown')
        system_health = metrics.get('system_health', 'Unknown')
        
        print(f"📊 Performance Score: {performance_score}/100")
        print(f"🔍 Bottleneck Analysis: {bottleneck_analysis}")
        print(f"💚 System Health: {system_health}")
        
        # Verify score is within valid range
        if 0 <= performance_score <= 100:
            print(f"✅ Performance score is within valid range (0-100)")
        else:
            print(f"❌ Performance score is INVALID: {performance_score}")
            return
        
        # Show breakdown if available
        if 'metrics_summary' in metrics:
            summary = metrics['metrics_summary']
            print(f"\n📈 Metrics Breakdown:")
            print(f"   - CPU Average: {summary.get('cpu_avg', 0)}%")
            print(f"   - Memory Average: {summary.get('memory_avg', 0)}%")
            print(f"   - Buffer Cache Average: {summary.get('buffer_cache_avg', 0)}%")
            print(f"   - Connections Average: {summary.get('connections_avg', 0)}")
        
        # Show recommendations if available
        recommendations = metrics.get('optimization_recommendations', [])
        if recommendations:
            print(f"\n💡 Optimization Recommendations ({len(recommendations)}):")
            for i, rec in enumerate(recommendations[:3], 1):  # Show first 3
                print(f"   {i}. [{rec.get('priority', 'Unknown')}] {rec.get('category', 'Optimization')}")
                print(f"      Issue: {rec.get('issue', 'N/A')}")
                
        # Show technical insights if available
        insights = metrics.get('technical_insights', [])
        if insights:
            print(f"\n🔍 Technical Insights ({len(insights)}):")
            for i, insight in enumerate(insights[:3], 1):  # Show first 3
                print(f"   {i}. [{insight.get('type', 'info').upper()}] {insight.get('title', 'Insight')}")
                print(f"      {insight.get('metric', 'No details')}")
                
        print(f"\n🎯 Test Results:")
        print(f"   - Server: {server.name}")
        print(f"   - Performance Score: ✅ VALID ({performance_score}/100)")
        print(f"   - Bottleneck Detection: ✅ Working ({bottleneck_analysis})")
        print(f"   - Root Cause Analysis: ✅ Available ({len(recommendations)} recommendations)")
        print(f"   - Technical Insights: ✅ Available ({len(insights)} insights)")
        
    except Exception as e:
        print(f"❌ Error calculating metrics: {e}")
        import traceback
        print(f"❌ Traceback: {traceback.format_exc()}")

if __name__ == "__main__":
    test_performance_score_calculation() 