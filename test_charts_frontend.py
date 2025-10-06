#!/usr/bin/env python3
"""
Test if the frontend charts are properly configured
"""

def test_frontend_charts():
    print("Testing frontend charts configuration...")
    
    # Read the template file
    with open('templates/database_monitoring/sqlserver_detail.html', 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Check for chart elements
    chart_elements = [
        'connectedDevicesAreaChart',
        'connectedUsersAreaChart', 
        'userSessionsAreaChart',
        'systemSessionsAreaChart'
    ]
    
    print("Checking chart elements:")
    for element in chart_elements:
        if element in content:
            print(f"  ✅ {element} found")
        else:
            print(f"  ❌ {element} missing")
    
    # Check for JavaScript functions
    js_functions = [
        'loadConnectedDevicesData',
        'loadConnectedUsersData',
        'loadUserSessionsData', 
        'loadSystemSessionsData',
        'createConnectedDevicesAreaChart',
        'createConnectedUsersAreaChart',
        'createUserSessionsAreaChart',
        'createSystemSessionsAreaChart'
    ]
    
    print("\nChecking JavaScript functions:")
    for func in js_functions:
        if func in content:
            print(f"  ✅ {func} found")
        else:
            print(f"  ❌ {func} missing")
    
    # Check for API endpoints
    api_endpoints = [
        'connected_devices_api',
        'connected_users_api',
        'user_sessions_api',
        'system_sessions_api'
    ]
    
    print("\nChecking API endpoint references:")
    for endpoint in api_endpoints:
        if endpoint in content:
            print(f"  ✅ {endpoint} referenced")
        else:
            print(f"  ❌ {endpoint} not referenced")
    
    # Check if charts are being called on page load
    print("\nChecking chart initialization:")
    if 'loadConnectionMonitoringData' in content:
        print("  ✅ loadConnectionMonitoringData function found")
    else:
        print("  ❌ loadConnectionMonitoringData function missing")
    
    # Check for time range buttons
    print("\nChecking time range controls:")
    if 'connectionTimeRange' in content:
        print("  ✅ Connection time range controls found")
    else:
        print("  ❌ Connection time range controls missing")
    
    print("\n" + "=" * 50)
    print("FRONTEND CHART STATUS:")
    print("=" * 50)
    
    # Summary
    chart_count = sum(1 for element in chart_elements if element in content)
    func_count = sum(1 for func in js_functions if func in content)
    api_count = sum(1 for endpoint in api_endpoints if endpoint in content)
    
    print(f"Chart elements: {chart_count}/4")
    print(f"JavaScript functions: {func_count}/8") 
    print(f"API endpoints: {api_count}/4")
    
    if chart_count == 4 and func_count == 8 and api_count == 4:
        print("\n✅ All frontend components are properly configured!")
        print("\nNext steps:")
        print("1. Restart Django server")
        print("2. Clear browser cache")
        print("3. Navigate to Connection tab")
        print("4. Check browser console for any JavaScript errors")
    else:
        print("\n❌ Some frontend components are missing!")
        print("The charts may not display properly.")

if __name__ == "__main__":
    test_frontend_charts() 