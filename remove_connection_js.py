#!/usr/bin/env python3
"""
Remove connection chart JavaScript functions from the template
"""

def remove_connection_js():
    print("Removing connection chart JavaScript functions...")
    
    # Read the template file
    with open('templates/database_monitoring/sqlserver_detail.html', 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Remove references to connection charts in JavaScript
    js_replacements = [
        # Remove chart IDs from arrays
        ("['connectedDevicesChart', 'connectedUsersChart', 'sessionsChart']", "[]"),
        ("connectedDevicesChart", ""),
        ("connectedUsersChart", ""),
        ("sessionsChart", ""),
        
        # Remove chart configurations
        ("'connectedDevicesChart': { label: 'Connected Devices', color: '#20c997' },", ""),
        ("'connectedUsersChart': { label: 'Connected Users', color: '#17a2b8' },", ""),
        ("'sessionsChart': { label: 'Sessions', color: '#6f42c1' },", ""),
    ]
    
    for old_text, new_text in js_replacements:
        content = content.replace(old_text, new_text)
    
    # Write back to file
    with open('templates/database_monitoring/sqlserver_detail.html', 'w', encoding='utf-8') as f:
        f.write(content)
    
    print("Connection chart JavaScript functions removed!")

if __name__ == "__main__":
    remove_connection_js() 