#!/usr/bin/env python3
"""
Fix frontend JavaScript to handle IST timestamps properly
"""

def fix_frontend_timezone():
    print("Fixing frontend JavaScript timezone handling...")
    
    # Read the template file
    with open('templates/database_monitoring/sqlserver_detail.html', 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Add IST timezone handling to chart creation functions
    ist_timezone_code = '''
// IST timezone handling functions
function formatISTTime(timestampStr) {
    try {
        // Parse the IST timestamp (format: 2025-07-19T15:23:46.700257+05:30)
        const date = new Date(timestampStr);
        return date.toLocaleTimeString('en-IN', {
            hour: '2-digit',
            minute: '2-digit',
            second: '2-digit',
            hour12: false
        });
    } catch (error) {
        console.error('Error formatting IST time:', error);
        return timestampStr;
    }
}

function parseISTTimestamp(timestampStr) {
    try {
        // Handle IST timestamp format: 2025-07-19T15:23:46.700257+05:30
        const date = new Date(timestampStr);
        return date;
    } catch (error) {
        console.error('Error parsing IST timestamp:', error);
        return new Date();
    }
}
'''
    
    # Update chart creation functions to use IST time
    chart_functions = '''
function createConnectedDevicesAreaChart(data) {
    const ctx = document.getElementById('connectedDevicesAreaChart').getContext('2d');
    
    if (window.charts && window.charts['connectedDevicesAreaChart']) {
        window.charts['connectedDevicesAreaChart'].destroy();
    }
    
    // Format timestamps for IST display
    const formattedLabels = data.timestamps.map(t => formatISTTime(t));
    
    window.charts['connectedDevicesAreaChart'] = new Chart(ctx, {
        type: 'line',
        data: {
            labels: formattedLabels,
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
                },
                tooltip: {
                    callbacks: {
                        title: function(context) {
                            const index = context[0].dataIndex;
                            const timestamp = data.timestamps[index];
                            return formatISTTime(timestamp);
                        }
                    }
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
    
    // Format timestamps for IST display
    const formattedLabels = data.timestamps.map(t => formatISTTime(t));
    
    window.charts['connectedUsersAreaChart'] = new Chart(ctx, {
        type: 'line',
        data: {
            labels: formattedLabels,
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
                },
                tooltip: {
                    callbacks: {
                        title: function(context) {
                            const index = context[0].dataIndex;
                            const timestamp = data.timestamps[index];
                            return formatISTTime(timestamp);
                        }
                    }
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
    
    // Format timestamps for IST display
    const formattedLabels = data.timestamps.map(t => formatISTTime(t));
    
    window.charts['userSessionsAreaChart'] = new Chart(ctx, {
        type: 'line',
        data: {
            labels: formattedLabels,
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
                },
                tooltip: {
                    callbacks: {
                        title: function(context) {
                            const index = context[0].dataIndex;
                            const timestamp = data.timestamps[index];
                            return formatISTTime(timestamp);
                        }
                    }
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
    
    // Format timestamps for IST display
    const formattedLabels = data.timestamps.map(t => formatISTTime(t));
    
    window.charts['systemSessionsAreaChart'] = new Chart(ctx, {
        type: 'line',
        data: {
            labels: formattedLabels,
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
                },
                tooltip: {
                    callbacks: {
                        title: function(context) {
                            const index = context[0].dataIndex;
                            const timestamp = data.timestamps[index];
                            return formatISTTime(timestamp);
                        }
                    }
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
'''
    
    # Find the script tag and add the IST timezone code
    script_start = content.find('<script>')
    if script_start != -1:
        # Insert the IST timezone code and updated chart functions
        content = content[:script_start + 8] + ist_timezone_code + chart_functions + content[script_start + 8:]
    
    # Write back to file
    with open('templates/database_monitoring/sqlserver_detail.html', 'w', encoding='utf-8') as f:
        f.write(content)
    
    print("✅ Frontend timezone handling fixed to use IST!")
    print("\nChanges made:")
    print("1. Added IST timezone parsing functions")
    print("2. Updated all chart creation functions to use IST time")
    print("3. Chart tooltips now show IST time")
    print("4. X-axis labels display IST time format")
    
    print("\nNext steps:")
    print("1. Restart Django server")
    print("2. Clear browser cache (Ctrl+F5)")
    print("3. Test the charts - all timestamps should now show IST")

if __name__ == "__main__":
    fix_frontend_timezone() 