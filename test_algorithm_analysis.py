#!/usr/bin/env python3
"""
Test script to analyze prediction algorithm performance
"""

import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from database_monitoring.models import DatabaseServer
from database_monitoring.ml.ml_service import MLService

def test_algorithm_analysis():
    """Test the algorithm analysis for different metrics"""
    
    print("🔍 Analyzing Prediction Algorithm Performance")
    print("=" * 60)
    
    # Get the first server
    server = DatabaseServer.objects.first()
    if not server:
        print("❌ No servers found")
        return
    
    print(f"📊 Testing algorithms for server: {server.name}")
    print()
    
    service = MLService()
    
    # Test different metrics
    metrics = ['cpu_usage_percent', 'memory_usage_percent', 'user_connections']
    
    for metric in metrics:
        print(f"🎯 Analyzing {metric}...")
        
        try:
            analysis = service.analyze_prediction_algorithms(server, metric, 24)
            
            if 'error' in analysis:
                print(f"  ❌ Error: {analysis['error']}")
                continue
            
            print(f"  📈 Data points: {analysis['data_points']}")
            print(f"  🏆 Best algorithm: {analysis['best_algorithm']}")
            print(f"  📊 Best MAE: {analysis['best_mae']:.2f}")
            print()
            
            print("  📋 Algorithm Performance:")
            for name, results in analysis['algorithms'].items():
                if 'error' not in results:
                    mae = results['mae']
                    mape = results['mape']
                    print(f"    • {name.replace('_', ' ').title()}: MAE={mae:.2f}, MAPE={mape:.2f}%")
                else:
                    print(f"    • {name.replace('_', ' ').title()}: ❌ {results['error']}")
            
            print()
            
        except Exception as e:
            print(f"  ❌ Error analyzing {metric}: {str(e)}")
            print()

if __name__ == "__main__":
    test_algorithm_analysis() 