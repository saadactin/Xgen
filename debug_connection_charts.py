#!/usr/bin/env python3
"""
Add debugging to the frontend charts to help identify issues
"""

def add_debugging():
    print("Adding debugging to frontend charts...")
    
    # Read the template file
    with open('templates/database_monitoring/sqlserver_detail.html', 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Add debugging to the chart loading functions
    debug_code = '''
// Debug function to test API endpoints
function debugConnectionAPIs() {
    console.log("🔍 Debugging Connection APIs...");
    
    const serverId = '{{ server.id }}';
    const endpoints = [
        `/database/sqlserver/${serverId}/connected-devices/`,
        `/database/sqlserver/${serverId}/connected-users/`,
        `/database/sqlserver/${serverId}/user-sessions/`,
        `/database/sqlserver/${serverId}/system-sessions/`
    ];
    
    endpoints.forEach((endpoint, index) => {
        console.log(`Testing endpoint ${index + 1}: ${endpoint}`);
        
        fetch(endpoint, {
            method: 'GET',
            headers: {
                'Cache-Control': 'no-cache, no-store, must-revalidate',
                'Pragma': 'no-cache',
                'Expires': '0'
            }
        })
        .then(response => {
            console.log(`✅ Endpoint ${index + 1} status: ${response.status}`);
            return response.json();
        })
        .then(data => {
            console.log(`📊 Endpoint ${index + 1} data:`, data);
            if (data.success && data.timestamps && data.timestamps.length > 0) {
                console.log(`✅ Endpoint ${index + 1} has ${data.timestamps.length} data points`);
            } else {
                console.log(`⚠️ Endpoint ${index + 1} has no data`);
            }
        })
        .catch(error => {
            console.error(`❌ Endpoint ${index + 1} error:`, error);
        });
    });
}

// Add debugging to existing functions
function loadConnectedDevicesData(hours = null) {
    console.log("🔍 Loading connected devices data...");
    
    if (hours === null) {
        const selectedRange = document.querySelector('input[name="connectionTimeRange"]:checked');
        hours = selectedRange ? selectedRange.value : '1';
    }
    
    console.log(`📊 Requesting data for ${hours} hours...`);
    
    const timestamp = new Date().getTime();
    const url = `{% url 'database_monitoring:connected_devices_api' server.id %}?hours=${hours}&_t=${timestamp}`;
    
    console.log(`🌐 Fetching from: ${url}`);
    
    fetch(url, {
        method: 'GET',
        headers: {
            'Cache-Control': 'no-cache, no-store, must-revalidate',
            'Pragma': 'no-cache',
            'Expires': '0'
        }
    })
    .then(response => {
        console.log(`📡 Connected devices response status: ${response.status}`);
        return response.json();
    })
    .then(data => {
        console.log(`📊 Connected devices data:`, data);
        if (data.success && data.timestamps && data.timestamps.length > 0) {
            console.log(`✅ Creating connected devices chart with ${data.timestamps.length} points`);
            createConnectedDevicesAreaChart(data);
        } else {
            console.log(`⚠️ No connected devices data available`);
            showNoDataMessage('connectedDevicesAreaChart');
        }
    })
    .catch(error => {
        console.error('❌ Error loading connected devices data:', error);
        showNoDataMessage('connectedDevicesAreaChart');
    });
}

function loadConnectedUsersData(hours = null) {
    console.log("🔍 Loading connected users data...");
    
    if (hours === null) {
        const selectedRange = document.querySelector('input[name="connectionTimeRange"]:checked');
        hours = selectedRange ? selectedRange.value : '1';
    }
    
    console.log(`📊 Requesting data for ${hours} hours...`);
    
    const timestamp = new Date().getTime();
    const url = `{% url 'database_monitoring:connected_users_api' server.id %}?hours=${hours}&_t=${timestamp}`;
    
    console.log(`🌐 Fetching from: ${url}`);
    
    fetch(url, {
        method: 'GET',
        headers: {
            'Cache-Control': 'no-cache, no-store, must-revalidate',
            'Pragma': 'no-cache',
            'Expires': '0'
        }
    })
    .then(response => {
        console.log(`📡 Connected users response status: ${response.status}`);
        return response.json();
    })
    .then(data => {
        console.log(`📊 Connected users data:`, data);
        if (data.success && data.timestamps && data.timestamps.length > 0) {
            console.log(`✅ Creating connected users chart with ${data.timestamps.length} points`);
            createConnectedUsersAreaChart(data);
        } else {
            console.log(`⚠️ No connected users data available`);
            showNoDataMessage('connectedUsersAreaChart');
        }
    })
    .catch(error => {
        console.error('❌ Error loading connected users data:', error);
        showNoDataMessage('connectedUsersAreaChart');
    });
}

function loadUserSessionsData(hours = null) {
    console.log("🔍 Loading user sessions data...");
    
    if (hours === null) {
        const selectedRange = document.querySelector('input[name="connectionTimeRange"]:checked');
        hours = selectedRange ? selectedRange.value : '1';
    }
    
    console.log(`📊 Requesting data for ${hours} hours...`);
    
    const timestamp = new Date().getTime();
    const url = `{% url 'database_monitoring:user_sessions_api' server.id %}?hours=${hours}&_t=${timestamp}`;
    
    console.log(`🌐 Fetching from: ${url}`);
    
    fetch(url, {
        method: 'GET',
        headers: {
            'Cache-Control': 'no-cache, no-store, must-revalidate',
            'Pragma': 'no-cache',
            'Expires': '0'
        }
    })
    .then(response => {
        console.log(`📡 User sessions response status: ${response.status}`);
        return response.json();
    })
    .then(data => {
        console.log(`📊 User sessions data:`, data);
        if (data.success && data.timestamps && data.timestamps.length > 0) {
            console.log(`✅ Creating user sessions chart with ${data.timestamps.length} points`);
            createUserSessionsAreaChart(data);
        } else {
            console.log(`⚠️ No user sessions data available`);
            showNoDataMessage('userSessionsAreaChart');
        }
    })
    .catch(error => {
        console.error('❌ Error loading user sessions data:', error);
        showNoDataMessage('userSessionsAreaChart');
    });
}

function loadSystemSessionsData(hours = null) {
    console.log("🔍 Loading system sessions data...");
    
    if (hours === null) {
        const selectedRange = document.querySelector('input[name="connectionTimeRange"]:checked');
        hours = selectedRange ? selectedRange.value : '1';
    }
    
    console.log(`📊 Requesting data for ${hours} hours...`);
    
    const timestamp = new Date().getTime();
    const url = `{% url 'database_monitoring:system_sessions_api' server.id %}?hours=${hours}&_t=${timestamp}`;
    
    console.log(`🌐 Fetching from: ${url}`);
    
    fetch(url, {
        method: 'GET',
        headers: {
            'Cache-Control': 'no-cache, no-store, must-revalidate',
            'Pragma': 'no-cache',
            'Expires': '0'
        }
    })
    .then(response => {
        console.log(`📡 System sessions response status: ${response.status}`);
        return response.json();
    })
    .then(data => {
        console.log(`📊 System sessions data:`, data);
        if (data.success && data.timestamps && data.timestamps.length > 0) {
            console.log(`✅ Creating system sessions chart with ${data.timestamps.length} points`);
            createSystemSessionsAreaChart(data);
        } else {
            console.log(`⚠️ No system sessions data available`);
            showNoDataMessage('systemSessionsAreaChart');
        }
    })
    .catch(error => {
        console.error('❌ Error loading system sessions data:', error);
        showNoDataMessage('systemSessionsAreaChart');
    });
}

// Update the connection monitoring function to include debugging
function loadConnectionMonitoringData(hours = null) {
    console.log('🚀 Loading all connection monitoring data...');
    console.log('📊 Server ID:', '{{ server.id }}');
    console.log('⏰ Hours:', hours);
    
    // Add a small delay to ensure DOM is ready
    setTimeout(() => {
        loadConnectedDevicesData(hours);
        loadConnectedUsersData(hours);
        loadUserSessionsData(hours);
        loadSystemSessionsData(hours);
    }, 100);
}

// Add debug button to the page
document.addEventListener('DOMContentLoaded', function() {
    console.log('🔍 Connection charts page loaded');
    
    // Add debug button to connection tab
    const connectionTab = document.querySelector('#h-pills-connection');
    if (connectionTab) {
        const debugButton = document.createElement('button');
        debugButton.innerHTML = '🔍 Debug APIs';
        debugButton.className = 'btn btn-warning btn-sm ms-2';
        debugButton.onclick = debugConnectionAPIs;
        
        const header = connectionTab.querySelector('.d-flex.justify-content-between');
        if (header) {
            header.appendChild(debugButton);
        }
    }
    
    // Auto-load charts when connection tab is shown
    const connectionTabButton = document.querySelector('button[data-bs-target="#h-pills-connection"]');
    if (connectionTabButton) {
        connectionTabButton.addEventListener('click', function() {
            console.log('📊 Connection tab clicked, loading charts...');
            setTimeout(loadConnectionMonitoringData, 500);
        });
    }
});
'''
    
    # Find the script tag and add the debug code
    script_start = content.find('<script>')
    if script_start != -1:
        # Insert the debug code after the existing functions
        content = content[:script_start + 8] + debug_code + content[script_start + 8:]
    
    # Write back to file
    with open('templates/database_monitoring/sqlserver_detail.html', 'w', encoding='utf-8') as f:
        f.write(content)
    
    print("Debugging added to frontend charts!")
    print("\nTo debug:")
    print("1. Open browser developer tools (F12)")
    print("2. Go to Console tab")
    print("3. Navigate to Connection tab")
    print("4. Click 'Debug APIs' button or watch console logs")
    print("5. Check for any error messages")

if __name__ == "__main__":
    add_debugging() 