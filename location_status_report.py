#!/usr/bin/env python
"""
Location Status Report - Display all monitoring locations and their current status
"""
import os
import sys
import django
from datetime import datetime, timedelta
from django.utils import timezone

# Add the project directory to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

try:
    from database_monitoring.models import MonitoringLocation, URLMonitoringTarget, URLBaseline, URLPerformanceData
    HAS_TABULATE = True
    try:
        from tabulate import tabulate
    except ImportError:
        HAS_TABULATE = False
except ImportError as e:
    print(f"Error importing models: {e}")
    sys.exit(1)

def simple_table(data, headers):
    """Simple table formatter if tabulate is not available"""
    if not data:
        return "No data available"
    
    # Calculate column widths
    col_widths = [len(h) for h in headers]
    for row in data:
        for i, cell in enumerate(row):
            if i < len(col_widths):
                col_widths[i] = max(col_widths[i], len(str(cell)))
    
    # Create separator
    separator = "+" + "+".join(["-" * (w + 2) for w in col_widths]) + "+"
    
    # Format header
    header_row = "|" + "|".join([f" {h:<{col_widths[i]}} " for i, h in enumerate(headers)]) + "|"
    
    # Format data rows
    result = [separator, header_row, separator]
    for row in data:
        row_str = "|" + "|".join([f" {str(cell):<{col_widths[i]}} " for i, cell in enumerate(row)]) + "|"
        result.append(row_str)
    result.append(separator)
    
    return "\n".join(result)

def format_table(data, headers, tablefmt="grid"):
    """Format table with tabulate if available, otherwise use simple formatter"""
    if HAS_TABULATE:
        return tabulate(data, headers=headers, tablefmt=tablefmt)
    else:
        return simple_table(data, headers)

def get_location_status_report():
    """Generate comprehensive location status report"""
    
    print("🔍 ActMon - Location Status Report")
    print("=" * 80)
    print(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()
    
    # Get all locations
    locations = MonitoringLocation.objects.all().order_by('name')
    
    if not locations:
        print("❌ No monitoring locations found in the system!")
        return
    
    # Location overview table
    location_data = []
    for location in locations:
        # Check if agent is online (heartbeat within last 5 minutes)
        cutoff_time = timezone.now() - timedelta(minutes=5)
        is_online = location.last_heartbeat and location.last_heartbeat >= cutoff_time
        
        # Get assigned targets
        baselines = URLBaseline.objects.filter(location=location)
        target_count = baselines.count()
        
        # Get latest monitoring data
        try:
            latest_data = URLPerformanceData.objects.filter(location=location).order_by('-timestamp').first()
            last_check = latest_data.timestamp.strftime('%H:%M:%S') if latest_data else 'Never'
        except:
            last_check = 'Never'
        
        # Calculate minutes since last heartbeat
        if location.last_heartbeat:
            minutes_ago = int((timezone.now() - location.last_heartbeat).total_seconds() / 60)
            heartbeat_status = f"{minutes_ago}m ago" if minutes_ago < 60 else f"{minutes_ago//60}h {minutes_ago%60}m ago"
        else:
            heartbeat_status = "Never"
        
        location_data.append([
            location.name,
            str(location.id)[:8] + "...",  # Short ID
            f"{location.city}, {location.country}",
            "🟢 Online" if is_online else "🔴 Offline",
            heartbeat_status,
            target_count,
            last_check
        ])
    
    print("📍 MONITORING LOCATIONS")
    print(format_table(location_data, [
        "Location Name", "ID", "City/Country", "Status", "Last Heartbeat", "Targets", "Last Check"
    ]))
    print()
    
    # Detailed status for each location
    for location in locations:
        print(f"📊 DETAILED STATUS: {location.name}")
        print("-" * 60)
        
        # Location details
        details = [
            ["Location ID", str(location.id)],
            ["Full Name", location.name],
            ["City", location.city or "Unknown"],
            ["Country", location.country or "Unknown"],
            ["Coordinates", f"{location.latitude}, {location.longitude}" if location.latitude else "Not set"],
            ["Agent Version", location.agent_version or "Unknown"],
            ["OS Type", location.get_os_type_display() if hasattr(location, 'get_os_type_display') else location.os_type],
            ["Last Heartbeat", location.last_heartbeat.strftime('%Y-%m-%d %H:%M:%S') if location.last_heartbeat else "Never"]
        ]
        
        print(format_table(details, ["Property", "Value"], "simple"))
        print()
        
        # Assigned targets
        baselines = URLBaseline.objects.filter(location=location).select_related('target')
        if baselines:
            target_data = []
            for baseline in baselines:
                target = baseline.target
                
                # Get latest monitoring result for this target
                try:
                    latest_result = URLPerformanceData.objects.filter(
                        location=location,
                        target=target
                    ).order_by('-timestamp').first()
                    
                    if latest_result:
                        status_icon = {
                            'normal': '✅',
                            'warning': '⚠️',
                            'critical': '❌',
                            'error': '❌'
                        }.get(latest_result.status, '❓')
                        
                        last_response = f"{latest_result.response_time_ms}ms"
                        last_status = f"{status_icon} {latest_result.status.title()}"
                        last_check = latest_result.timestamp.strftime('%H:%M:%S')
                    else:
                        last_response = "No data"
                        last_status = "❓ Unknown"
                        last_check = "Never"
                except Exception as e:
                    last_response = "Error"
                    last_status = "❓ Unknown"
                    last_check = "Error"
                
                target_data.append([
                    target.name,
                    target.url,
                    target.method,
                    f"{baseline.warning_threshold_ms}ms",
                    f"{baseline.critical_threshold_ms}ms",
                    last_status,
                    last_response,
                    last_check
                ])
            
            print("🎯 ASSIGNED TARGETS:")
            print(format_table(target_data, [
                "Target Name", "URL", "Method", "Warning", "Critical", "Status", "Response", "Last Check"
            ]))
        else:
            print("🎯 ASSIGNED TARGETS: None")
        
        print("\n" + "="*80 + "\n")
    
    # Recent monitoring activity
    print("📈 RECENT MONITORING ACTIVITY (Last 10 checks)")
    try:
        recent_data = URLPerformanceData.objects.select_related('location', 'target').order_by('-timestamp')[:10]
        
        if recent_data:
            activity_data = []
            for data in recent_data:
                status_icon = {
                    'normal': '✅',
                    'warning': '⚠️', 
                    'critical': '❌',
                    'error': '❌'
                }.get(data.status, '❓')
                
                activity_data.append([
                    data.timestamp.strftime('%H:%M:%S'),
                    data.location.name[:20] + "..." if len(data.location.name) > 20 else data.location.name,
                    data.target.url[:40] + "..." if len(data.target.url) > 40 else data.target.url,
                    f"{status_icon} {data.status.title()}",
                    f"{data.response_time_ms}ms" if data.response_time_ms else "N/A",
                    data.status_code or "N/A",
                    data.error_message[:30] + "..." if data.error_message and len(data.error_message) > 30 else data.error_message or ""
                ])
            
            print(format_table(activity_data, [
                "Time", "Location", "URL", "Status", "Response", "Code", "Error"
            ]))
        else:
            print("❌ No recent monitoring activity found!")
    except Exception as e:
        print(f"❌ Error retrieving recent activity: {e}")
    
    print()
    
    # Summary statistics
    total_locations = locations.count()
    online_locations = sum(1 for loc in locations if loc.last_heartbeat and loc.last_heartbeat >= timezone.now() - timedelta(minutes=5))
    try:
        total_targets = URLMonitoringTarget.objects.count()
        total_baselines = URLBaseline.objects.count()
        recent_checks = URLPerformanceData.objects.filter(timestamp__gte=timezone.now() - timedelta(hours=1)).count()
    except:
        total_targets = "Error"
        total_baselines = "Error"
        recent_checks = "Error"
    
    print("📊 SUMMARY STATISTICS")
    summary_data = [
        ["Total Locations", total_locations],
        ["Online Locations", f"{online_locations} / {total_locations}"],
        ["Total Targets", total_targets],
        ["Active Assignments", total_baselines],
        ["Checks (Last Hour)", recent_checks]
    ]
    
    print(format_table(summary_data, ["Metric", "Value"], "simple"))
    print()
    
    # Health recommendations
    print("💡 HEALTH RECOMMENDATIONS")
    recommendations = []
    
    if online_locations == 0:
        recommendations.append("🔴 CRITICAL: No agents are currently online!")
    elif online_locations < total_locations:
        recommendations.append(f"⚠️  WARNING: {total_locations - online_locations} agents are offline")
    
    if total_baselines == 0:
        recommendations.append("⚠️  No monitoring targets are assigned to locations")
    
    if recent_checks == 0:
        recommendations.append("⚠️  No monitoring checks performed in the last hour")
    
    if not recommendations:
        recommendations.append("✅ All systems appear to be functioning normally!")
    
    for rec in recommendations:
        print(f"  {rec}")
    
    print("\n" + "="*80)
    print("🎯 Dashboard: http://10.240.88.12:8000/database/erp/")
    print("📝 Agent Logs: Check agent directories for detailed logs")
    print("🔄 Auto-refresh: This report updates in real-time")

if __name__ == "__main__":
    try:
        get_location_status_report()
    except Exception as e:
        print(f"❌ Error generating report: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1) 