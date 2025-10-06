#!/usr/bin/env python3
"""
Create four area charts for the connection tab
"""

def create_connection_charts():
    print("Creating four area charts for connection tab...")
    
    # Read the template file
    with open('templates/database_monitoring/sqlserver_detail.html', 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Replace the info message with four area charts
    chart_section = '''                <!-- Connection charts removed as requested -->
                <div class="alert alert-info">
                    <i class="fas fa-info-circle me-2"></i>
                    Connection monitoring charts (Connected Devices, Connected Users, Sessions) have been removed.
                </div>'''
    
    new_charts = '''                <!-- Four Area Charts for Connection Monitoring -->
                <div class="chart-grid">
                    <!-- Connected Devices Chart -->
                    <div class="chart-card">
                        <div class="card-header">
                            <h6><i class="fas fa-desktop me-2"></i>Connected Devices</h6>
                        </div>
                        <div class="card-body">
                            <div class="chart-container">
                                <canvas id="connectedDevicesAreaChart"></canvas>
                            </div>
                        </div>
                    </div>
                    
                    <!-- Connected Users Chart -->
                    <div class="chart-card">
                        <div class="card-header">
                            <h6><i class="fas fa-user me-2"></i>Connected Users</h6>
                        </div>
                        <div class="card-body">
                            <div class="chart-container">
                                <canvas id="connectedUsersAreaChart"></canvas>
                            </div>
                        </div>
                    </div>
                    
                    <!-- User Sessions Chart -->
                    <div class="chart-card">
                        <div class="card-header">
                            <h6><i class="fas fa-users me-2"></i>User Sessions</h6>
                        </div>
                        <div class="card-body">
                            <div class="chart-container">
                                <canvas id="userSessionsAreaChart"></canvas>
                            </div>
                        </div>
                    </div>
                    
                    <!-- System Sessions Chart -->
                    <div class="chart-card">
                        <div class="card-header">
                            <h6><i class="fas fa-server me-2"></i>System Sessions</h6>
                        </div>
                        <div class="card-body">
                            <div class="chart-container">
                                <canvas id="systemSessionsAreaChart"></canvas>
                            </div>
                        </div>
                    </div>
                </div>'''
    
    # Replace the chart section
    new_content = content.replace(chart_section, new_charts)
    
    # Add JavaScript functions for the new charts
    js_functions = '''
// New Connection Charts Functions
function loadConnectedDevicesData(hours = null) {
    if (hours === null) {
        const selectedRange = document.querySelector('input[name="connectionTimeRange"]:checked');
        hours = selectedRange ? selectedRange.value : '1';
    }
    
    console.log(`Loading connected devices data for ${hours} hours...`);
    
    const timestamp = new Date().getTime();
    const url = `{% url 'database_monitoring:connected_devices_api' server.id %}?hours=${hours}&_t=${timestamp}`;
    
    fetch(url, {
        method: 'GET',
        headers: {
            'Cache-Control': 'no-cache, no-store, must-revalidate',
            'Pragma': 'no-cache',
            'Expires': '0'
        }
    })
    .then(response => response.json())
    .then(data => {
        if (data.success && data.timestamps && data.timestamps.length > 0) {
            createConnectedDevicesAreaChart(data);
        } else {
            showNoDataMessage('connectedDevicesAreaChart');
        }
    })
    .catch(error => {
        console.error('Error loading connected devices data:', error);
        showNoDataMessage('connectedDevicesAreaChart');
    });
}

function loadConnectedUsersData(hours = null) {
    if (hours === null) {
        const selectedRange = document.querySelector('input[name="connectionTimeRange"]:checked');
        hours = selectedRange ? selectedRange.value : '1';
    }
    
    console.log(`Loading connected users data for ${hours} hours...`);
    
    const timestamp = new Date().getTime();
    const url = `{% url 'database_monitoring:connected_users_api' server.id %}?hours=${hours}&_t=${timestamp}`;
    
    fetch(url, {
        method: 'GET',
        headers: {
            'Cache-Control': 'no-cache, no-store, must-revalidate',
            'Pragma': 'no-cache',
            'Expires': '0'
        }
    })
    .then(response => response.json())
    .then(data => {
        if (data.success && data.timestamps && data.timestamps.length > 0) {
            createConnectedUsersAreaChart(data);
        } else {
            showNoDataMessage('connectedUsersAreaChart');
        }
    })
    .catch(error => {
        console.error('Error loading connected users data:', error);
        showNoDataMessage('connectedUsersAreaChart');
    });
}

function loadUserSessionsData(hours = null) {
    if (hours === null) {
        const selectedRange = document.querySelector('input[name="connectionTimeRange"]:checked');
        hours = selectedRange ? selectedRange.value : '1';
    }
    
    console.log(`Loading user sessions data for ${hours} hours...`);
    
    const timestamp = new Date().getTime();
    const url = `{% url 'database_monitoring:user_sessions_api' server.id %}?hours=${hours}&_t=${timestamp}`;
    
    fetch(url, {
        method: 'GET',
        headers: {
            'Cache-Control': 'no-cache, no-store, must-revalidate',
            'Pragma': 'no-cache',
            'Expires': '0'
        }
    })
    .then(response => response.json())
    .then(data => {
        if (data.success && data.timestamps && data.timestamps.length > 0) {
            createUserSessionsAreaChart(data);
        } else {
            showNoDataMessage('userSessionsAreaChart');
        }
    })
    .catch(error => {
        console.error('Error loading user sessions data:', error);
        showNoDataMessage('userSessionsAreaChart');
    });
}

function loadSystemSessionsData(hours = null) {
    if (hours === null) {
        const selectedRange = document.querySelector('input[name="connectionTimeRange"]:checked');
        hours = selectedRange ? selectedRange.value : '1';
    }
    
    console.log(`Loading system sessions data for ${hours} hours...`);
    
    const timestamp = new Date().getTime();
    const url = `{% url 'database_monitoring:system_sessions_api' server.id %}?hours=${hours}&_t=${timestamp}`;
    
    fetch(url, {
        method: 'GET',
        headers: {
            'Cache-Control': 'no-cache, no-store, must-revalidate',
            'Pragma': 'no-cache',
            'Expires': '0'
        }
    })
    .then(response => response.json())
    .then(data => {
        if (data.success && data.timestamps && data.timestamps.length > 0) {
            createSystemSessionsAreaChart(data);
        } else {
            showNoDataMessage('systemSessionsAreaChart');
        }
    })
    .catch(error => {
        console.error('Error loading system sessions data:', error);
        showNoDataMessage('systemSessionsAreaChart');
    });
}

function createConnectedDevicesAreaChart(data) {
    const ctx = document.getElementById('connectedDevicesAreaChart').getContext('2d');
    
    if (window.charts && window.charts['connectedDevicesAreaChart']) {
        window.charts['connectedDevicesAreaChart'].destroy();
    }
    
    window.charts['connectedDevicesAreaChart'] = new Chart(ctx, {
        type: 'line',
        data: {
            labels: data.timestamps.map(t => new Date(t).toLocaleTimeString()),
            datasets: [{
                label: 'Connected Devices',
                data: data.connected_devices,
                borderColor: '#20c997',
                backgroundColor: 'rgba(32, 201, 151, 0.1)',
                fill: true,
                tension: 0.4,
                pointRadius: 3,
                pointHoverRadius: 5
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    display: true,
                    position: 'top'
                }
            },
            scales: {
                y: {
                    beginAtZero: true,
                    grid: {
                        color: 'rgba(0,0,0,0.1)'
                    }
                },
                x: {
                    grid: {
                        color: 'rgba(0,0,0,0.1)'
                    }
                }
            }
        }
    });
}

function createConnectedUsersAreaChart(data) {
    const ctx = document.getElementById('connectedUsersAreaChart').getContext('2d');
    
    if (window.charts && window.charts['connectedUsersAreaChart']) {
        window.charts['connectedUsersAreaChart'].destroy();
    }
    
    window.charts['connectedUsersAreaChart'] = new Chart(ctx, {
        type: 'line',
        data: {
            labels: data.timestamps.map(t => new Date(t).toLocaleTimeString()),
            datasets: [{
                label: 'Connected Users',
                data: data.connected_users,
                borderColor: '#17a2b8',
                backgroundColor: 'rgba(23, 162, 184, 0.1)',
                fill: true,
                tension: 0.4,
                pointRadius: 3,
                pointHoverRadius: 5
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    display: true,
                    position: 'top'
                }
            },
            scales: {
                y: {
                    beginAtZero: true,
                    grid: {
                        color: 'rgba(0,0,0,0.1)'
                    }
                },
                x: {
                    grid: {
                        color: 'rgba(0,0,0,0.1)'
                    }
                }
            }
        }
    });
}

function createUserSessionsAreaChart(data) {
    const ctx = document.getElementById('userSessionsAreaChart').getContext('2d');
    
    if (window.charts && window.charts['userSessionsAreaChart']) {
        window.charts['userSessionsAreaChart'].destroy();
    }
    
    window.charts['userSessionsAreaChart'] = new Chart(ctx, {
        type: 'line',
        data: {
            labels: data.timestamps.map(t => new Date(t).toLocaleTimeString()),
            datasets: [{
                label: 'User Sessions',
                data: data.user_sessions,
                borderColor: '#6f42c1',
                backgroundColor: 'rgba(111, 66, 193, 0.1)',
                fill: true,
                tension: 0.4,
                pointRadius: 3,
                pointHoverRadius: 5
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    display: true,
                    position: 'top'
                }
            },
            scales: {
                y: {
                    beginAtZero: true,
                    grid: {
                        color: 'rgba(0,0,0,0.1)'
                    }
                },
                x: {
                    grid: {
                        color: 'rgba(0,0,0,0.1)'
                    }
                }
            }
        }
    });
}

function createSystemSessionsAreaChart(data) {
    const ctx = document.getElementById('systemSessionsAreaChart').getContext('2d');
    
    if (window.charts && window.charts['systemSessionsAreaChart']) {
        window.charts['systemSessionsAreaChart'].destroy();
    }
    
    window.charts['systemSessionsAreaChart'] = new Chart(ctx, {
        type: 'line',
        data: {
            labels: data.timestamps.map(t => new Date(t).toLocaleTimeString()),
            datasets: [{
                label: 'System Sessions',
                data: data.system_sessions,
                borderColor: '#fd7e14',
                backgroundColor: 'rgba(253, 126, 20, 0.1)',
                fill: true,
                tension: 0.4,
                pointRadius: 3,
                pointHoverRadius: 5
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    display: true,
                    position: 'top'
                }
            },
            scales: {
                y: {
                    beginAtZero: true,
                    grid: {
                        color: 'rgba(0,0,0,0.1)'
                    }
                },
                x: {
                    grid: {
                        color: 'rgba(0,0,0,0.1)'
                    }
                }
            }
        }
    });
}

// Update the connection monitoring function to load all four charts
function loadConnectionMonitoringData(hours = null) {
    console.log('Loading all connection monitoring data...');
    loadConnectedDevicesData(hours);
    loadConnectedUsersData(hours);
    loadUserSessionsData(hours);
    loadSystemSessionsData(hours);
}
'''
    
    # Find the script tag and add the new functions
    script_start = new_content.find('<script>')
    if script_start != -1:
        # Insert the new functions after the existing disabled functions
        new_content = new_content[:script_start + 8] + js_functions + new_content[script_start + 8:]
    
    # Write back to file
    with open('templates/database_monitoring/sqlserver_detail.html', 'w', encoding='utf-8') as f:
        f.write(new_content)
    
    print("Four area charts created for connection tab!")

if __name__ == "__main__":
    create_connection_charts() 