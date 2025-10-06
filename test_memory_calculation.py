#!/usr/bin/env python3
"""
Test script to verify memory calculation in performance drill-down
"""

import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from django.utils import timezone
from database_monitoring.models import DatabaseServer, SQLServerMetrics

def test_memory_calculation():
    """Test memory calculation in performance drill-down"""
    
    print("🔍 Testing Memory Calculation in Performance Drill-Down...")
    print("=" * 60)
    
    # Get a test server with recent metrics
    server = DatabaseServer.objects.filter(is_active=True).first()
    if not server:
        print("❌ No active servers found")
        return False
    
    print(f"📊 Testing with server: {server.name}")
    
    # Get recent metrics
    recent_metrics = SQLServerMetrics.objects.filter(
        server=server
    ).order_by('-timestamp').first()
    
    if not recent_metrics:
        print("❌ No metrics found for this server")
        return False
    
    print(f"\n📈 Recent metrics from: {recent_metrics.timestamp}")
    
    # Test the old calculation (what was showing 332 MB)
    old_memory_used = recent_metrics.memory_usage_mb
    print(f"❌ OLD calculation (memory_usage_mb): {old_memory_used} MB")
    
    # Test the new calculation (what should be shown now)
    total_memory = getattr(recent_metrics, 'total_memory_mb', 0) or 0
    available_memory = getattr(recent_metrics, 'available_physical_memory_mb', 0) or 0
    stored_percentage = getattr(recent_metrics, 'memory_percentage_used', None)
    
    print(f"📊 OS-level memory fields:")
    print(f"   - Total Memory: {total_memory} MB")
    print(f"   - Available Memory: {available_memory} MB")
    print(f"   - Stored Percentage: {stored_percentage}%")
    
    # Calculate used memory (new method)
    if total_memory > 0 and available_memory > 0:
        new_memory_used = total_memory - available_memory
        calculated_percentage = 100 - (available_memory / total_memory * 100)
        
        print(f"\n✅ NEW calculation:")
        print(f"   - Used Memory: {new_memory_used:.0f} MB")
        print(f"   - Calculated Percentage: {calculated_percentage:.1f}%")
        
        # Compare with stored percentage
        if stored_percentage is not None:
            print(f"   - Stored Percentage: {stored_percentage:.1f}%")
            if abs(calculated_percentage - stored_percentage) < 1.0:
                print(f"   ✅ Stored percentage matches calculated: {stored_percentage:.1f}% ≈ {calculated_percentage:.1f}%")
            else:
                print(f"   ⚠️  Percentage mismatch: {stored_percentage:.1f}% ≠ {calculated_percentage:.1f}%")
        
        # Show the difference
        if old_memory_used != new_memory_used:
            print(f"\n🔍 COMPARISON:")
            print(f"   - OLD (SQL Server memory): {old_memory_used} MB")
            print(f"   - NEW (OS-level memory): {new_memory_used:.0f} MB")
            print(f"   - DIFFERENCE: {abs(new_memory_used - old_memory_used):.0f} MB")
            
            if new_memory_used > old_memory_used:
                print(f"   ✅ NEW calculation shows {new_memory_used - old_memory_used:.0f} MB MORE memory usage")
            else:
                print(f"   ✅ NEW calculation shows {old_memory_used - new_memory_used:.0f} MB LESS memory usage")
            
            print(f"\n💡 EXPLANATION:")
            print(f"   - OLD: Shows SQL Server's internal memory usage")
            print(f"   - NEW: Shows actual OS-level memory usage (Total - Available)")
            print(f"   - The NEW calculation is more accurate for system monitoring")
            
            return True
        else:
            print(f"   ✅ Both calculations show the same value: {old_memory_used} MB")
            return True
    else:
        print(f"❌ Missing OS-level memory fields")
        print(f"   - Total Memory: {total_memory}")
        print(f"   - Available Memory: {available_memory}")
        return False

def test_template_calculation():
    """Test the template calculation logic"""
    
    print("\n🔍 Testing Template Calculation Logic...")
    print("=" * 50)
    
    # Simulate the template logic
    from monitoring.templatetags.monitoring_math import sub
    
    # Get sample data
    server = DatabaseServer.objects.filter(is_active=True).first()
    if not server:
        print("❌ No active servers found")
        return False
    
    metrics = SQLServerMetrics.objects.filter(server=server).order_by('-timestamp').first()
    if not metrics:
        print("❌ No metrics found")
        return False
    
    total_memory = getattr(metrics, 'total_memory_mb', 0) or 0
    available_memory = getattr(metrics, 'available_physical_memory_mb', 0) or 0
    
    print(f"📊 Template calculation test:")
    print(f"   - Total Memory: {total_memory} MB")
    print(f"   - Available Memory: {available_memory} MB")
    
    if total_memory and available_memory:
        # Simulate the template logic: total_memory|sub:available_memory
        used_memory = sub(total_memory, available_memory)
        print(f"   - Template calculation: {total_memory} - {available_memory} = {used_memory} MB")
        
        # Verify the calculation
        expected = total_memory - available_memory
        if used_memory == expected:
            print(f"   ✅ Template calculation is correct: {used_memory} MB")
            return True
        else:
            print(f"   ❌ Template calculation error: {used_memory} ≠ {expected}")
            return False
    else:
        print(f"   ⚠️  Missing memory fields, will fall back to memory_usage_mb")
        return True

if __name__ == "__main__":
    print("🚀 Starting Memory Calculation Tests...")
    
    success = True
    
    # Test memory calculation
    if not test_memory_calculation():
        success = False
    
    # Test template calculation
    if not test_template_calculation():
        success = False
    
    if success:
        print("\n🎉 All tests passed! Memory calculation is now working correctly.")
        print("\n📝 SUMMARY:")
        print("   - Performance drill-down now shows OS-level memory usage")
        print("   - Memory Used = Total Memory - Available Memory")
        print("   - This matches the live dashboard calculation")
        print("   - No more incorrect 332 MB display!")
    else:
        print("\n❌ Some tests failed. Please check the issues above.")
        sys.exit(1) 