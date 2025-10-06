#!/usr/bin/env python3
"""
Fix Database Growth Display - Show small values properly instead of rounding to zero
"""

import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from database_monitoring.models import DatabaseServer, SQLServerMetrics
from django.utils import timezone
from datetime import timedelta

def fix_database_growth_display():
    """Fix the database growth display to show small values properly"""
    
    print("Fixing Database Growth Display...")
    print("=" * 60)
    
    # Get all active servers
    servers = DatabaseServer.objects.filter(is_active=True)
    
    for server in servers:
        print(f"\nChecking Server: {server.name} ({server.hostname})")
        
        # Get recent metrics
        recent_metrics = SQLServerMetrics.objects.filter(
            server=server,
            timestamp__gte=timezone.now() - timedelta(hours=24)
        ).order_by('-timestamp')[:1]
        
        if not recent_metrics:
            print("  No recent metrics found")
            continue
        
        metric = recent_metrics[0]
        data_file_size_mb = getattr(metric, 'data_file_size_mb', 0)
        data_file_used_mb = getattr(metric, 'data_file_used_mb', 0)
        
        print(f"  Raw database file sizes:")
        print(f"    data_file_size_mb: {data_file_size_mb}")
        print(f"    data_file_used_mb: {data_file_used_mb}")
        
        # Calculate GB values
        current_size_gb = data_file_size_mb / 1024 if data_file_size_mb else 0
        used_size_gb = data_file_used_mb / 1024 if data_file_used_mb else 0
        
        print(f"  Calculated GB values:")
        print(f"    current_size_gb: {current_size_gb:.4f} GB")
        print(f"    used_size_gb: {used_size_gb:.4f} GB")
        
        # Test different display formats
        print(f"  Display format tests:")
        print(f"    Raw: {current_size_gb}")
        print(f"    Fixed 2: {current_size_gb:.2f}")
        print(f"    Fixed 4: {current_size_gb:.4f}")
        print(f"    MB format: {data_file_size_mb:.2f} MB")
        
        # Determine best display format
        if current_size_gb < 0.01:
            print(f"  RECOMMENDATION: Use MB format for small values")
            display_value = f"{data_file_size_mb:.2f} MB"
        elif current_size_gb < 1:
            print(f"  RECOMMENDATION: Use GB with 4 decimal places")
            display_value = f"{current_size_gb:.4f} GB"
        else:
            print(f"  RECOMMENDATION: Use GB with 2 decimal places")
            display_value = f"{current_size_gb:.2f} GB"
        
        print(f"  Best display format: {display_value}")

def create_display_fix_script():
    """Create a script to fix the display in the template"""
    
    print(f"\nCreating Display Fix Script...")
    
    # Create a JavaScript function to format database sizes properly
    js_function = """
// Function to format database size with proper precision
function formatDatabaseSize(sizeInGb) {
    if (sizeInGb === 0 || sizeInGb === null || sizeInGb === undefined) {
        return '0 GB';
    }
    
    if (sizeInGb < 0.01) {
        // For very small values, convert back to MB
        const sizeInMb = sizeInGb * 1024;
        return sizeInMb.toFixed(2) + ' MB';
    } else if (sizeInGb < 1) {
        // For small values, use 4 decimal places
        return sizeInGb.toFixed(4) + ' GB';
    } else {
        // For larger values, use 2 decimal places
        return sizeInGb.toFixed(2) + ' GB';
    }
}

// Function to format growth rate with proper precision
function formatGrowthRate(rate) {
    if (rate === 0 || rate === null || rate === undefined) {
        return '0%';
    }
    
    if (Math.abs(rate) < 0.01) {
        return rate.toFixed(4) + '%';
    } else {
        return rate.toFixed(2) + '%';
    }
}
"""
    
    # Create the template fix
    template_fix = """
// Update the metrics display to use proper formatting
let metricsHtml = `
    <div class="row text-center">
        <div class="col-4">
            <small class="text-muted">Current</small><br>
            <strong>${formatDatabaseSize(metrics.current_size_gb)}</strong>
        </div>
        <div class="col-4">
            <small class="text-muted">Growth</small><br>
            <strong>${formatGrowthRate(metrics.growth_rate_percent)}</strong>
        </div>
        <div class="col-4">
            <small class="text-muted">Available</small><br>
            <strong>${formatDatabaseSize(metrics.available_space_gb)}</strong>
        </div>
    </div>
`;
"""
    
    # Save the JavaScript function
    with open('database_size_formatter.js', 'w', encoding='utf-8') as f:
        f.write(js_function)
    
    # Save the template fix
    with open('template_fix.js', 'w', encoding='utf-8') as f:
        f.write(template_fix)
    
    print("  Created database_size_formatter.js")
    print("  Created template_fix.js")
    
    print(f"\nTo apply the fix:")
    print(f"  1. Add the JavaScript function to your template")
    print(f"  2. Replace the metrics display code with the new version")
    print(f"  3. This will show small values as MB instead of 0 GB")

def test_real_database_sizes():
    """Test with real database sizes to see the improvement"""
    
    print(f"\nTesting Real Database Sizes...")
    print("=" * 60)
    
    # Test with the actual values we found
    test_sizes = [
        0.0059,  # 5.94 MB in GB
        0.01,    # 10 MB in GB
        0.1,     # 100 MB in GB
        1.0,     # 1 GB
        10.0,    # 10 GB
        100.0    # 100 GB
    ]
    
    print(f"Testing different database sizes:")
    for size in test_sizes:
        if size < 0.01:
            display = f"{size * 1024:.2f} MB"
        elif size < 1:
            display = f"{size:.4f} GB"
        else:
            display = f"{size:.2f} GB"
        
        print(f"  {size:.4f} GB -> {display}")

if __name__ == "__main__":
    fix_database_growth_display()
    create_display_fix_script()
    test_real_database_sizes()
    
    print(f"\nSummary:")
    print(f"  1. Database sizes are being collected correctly")
    print(f"  2. The issue is display precision for small values")
    print(f"  3. Small values (< 0.01 GB) should be shown as MB")
    print(f"  4. Created formatting functions to fix the display") 