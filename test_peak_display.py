import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from database_monitoring.models import DatabaseServer
from database_monitoring.views.ml_views import get_peak_period_analysis

def test_peak_display():
    print("🔍 Testing Improved Peak Analysis Display...")
    
    # Get server
    server = DatabaseServer.objects.first()
    print(f"Server: {server.name}")
    
    # Test peak analysis
    result = get_peak_period_analysis(server)
    
    if result.get('peak_analysis'):
        print(f"\n📋 Improved Peak Analysis Display:")
        for i, peak in enumerate(result['peak_analysis'][:2]):
            print(f"\n   Peak #{i+1}")
            print(f"   Time: {peak['peak_time'].strftime('%Y-%m-%d, %I:%M:%S %p')}")
            print(f"   CPU: {peak['cpu_usage']}% Memory: {peak['memory_usage']:.1f}%")
            print(f"   Types: {', '.join(peak['peak_types'])} peak detected")
            print(f"   Most Likely Causal Query:")
            print(f"   {peak['max_time_query']['query_text']}")
            
            if peak['max_time_query']['avg_duration_ms'] is not None:
                print(f"   Duration: {peak['max_time_query']['avg_duration_ms']}ms")
                print(f"   CPU Usage: {peak['max_time_query']['total_cpu_ms']}ms")
                print(f"   Executions: {peak['max_time_query']['execution_count']}")
                print(f"   User: {peak['max_time_query']['username']}")
            else:
                print(f"   Activity Type: {peak['max_time_query']['username']}")
                print(f"   Source: {peak['max_time_query']['application_name']}")
                print(f"   Analysis Note: {peak['probability_analysis']['analysis_note']}")
            
            print(f"   Confidence: {peak['probability_analysis']['confidence_level']}")
    
    print("\n✅ Test completed!")

if __name__ == "__main__":
    test_peak_display() 