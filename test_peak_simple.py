import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from database_monitoring.models import DatabaseServer
from database_monitoring.views.ml_views import get_peak_period_analysis

def test_peak_simple():
    print("🔍 Simple Peak Analysis Test...")
    
    # Get server
    server = DatabaseServer.objects.first()
    print(f"Server: {server.name}")
    
    # Test peak analysis
    result = get_peak_period_analysis(server)
    
    print(f"\n✅ Peak Analysis Results:")
    print(f"   Error: {result.get('error', 'None')}")
    print(f"   Total peak periods found: {result.get('total_peak_periods_found', 0)}")
    print(f"   Peak analysis count: {len(result.get('peak_analysis', []))}")
    print(f"   Thresholds: {result.get('thresholds', {})}")
    
    if result.get('peak_analysis'):
        print(f"\n📋 Peak Analysis Details:")
        for i, peak in enumerate(result['peak_analysis']):
            print(f"   Peak {i+1}:")
            print(f"     Time: {peak['peak_time']}")
            print(f"     CPU: {peak['cpu_usage']}%, Memory: {peak['memory_usage']}%")
            print(f"     Types: {peak['peak_types']}")
            print(f"     Queries found: {peak['total_queries_during_peak']}")
            print(f"     Query: {peak['max_time_query']['query_text'][:80]}...")
            if peak['probability_analysis']['overall_cause_probability'] > 0:
                print(f"     Probability: {peak['probability_analysis']['overall_cause_probability']}%")
            print()
    
    print("✅ Test completed!")

if __name__ == "__main__":
    test_peak_simple() 