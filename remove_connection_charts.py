#!/usr/bin/env python3
"""
Remove Connected Devices, Connected Users, and Sessions charts from the template
"""

def remove_connection_charts():
    print("Removing connection charts from template...")
    
    # Read the template file
    with open('templates/database_monitoring/sqlserver_detail.html', 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Remove the chart elements
    chart_section = '''                <!-- One chart per row layout with reduced height -->
                <div class="chart-card mb-3">
                    <div class="card-header py-2 d-flex justify-content-between align-items-center">
                        <h6 class="mb-0"><i class="fas fa-desktop me-2"></i>Connected Devices</h6>
                        <button class="btn btn-sm btn-outline-secondary" onclick="showThresholdModal('devices')">
                            <i class="fas fa-cog me-1"></i>Thresholds
                        </button>
                    </div>
                    <div class="card-body py-2">
                        <div class="chart-container" style="height: 200px;">
                                <canvas id="connectedDevicesChart"></canvas>
                            </div>
                        </div>
                    </div>
                    
                <div class="chart-card mb-3">
                    <div class="card-header py-2 d-flex justify-content-between align-items-center">
                        <h6 class="mb-0"><i class="fas fa-user me-2"></i>Connected Users</h6>
                        <button class="btn btn-sm btn-outline-secondary" onclick="showThresholdModal('users')">
                            <i class="fas fa-cog me-1"></i>Thresholds
                        </button>
                        </div>
                    <div class="card-body py-2">
                        <div class="chart-container" style="height: 200px;">
                                <canvas id="connectedUsersChart"></canvas>
                            </div>
                        </div>
                    </div>
                    
                <div class="chart-card mb-3">
                    <div class="card-header py-2 d-flex justify-content-between align-items-center">
                        <h6 class="mb-0"><i class="fas fa-users me-2"></i>Sessions</h6>
                        <button class="btn btn-sm btn-outline-secondary" onclick="showThresholdModal('sessions')">
                            <i class="fas fa-cog me-1"></i>Thresholds
                        </button>
                        </div>
                    <div class="card-body py-2">
                        <div class="chart-container" style="height: 200px;">
                                <canvas id="sessionsChart"></canvas>
                        </div>
                    </div>
                </div>'''
    
    replacement = '''                <!-- Connection charts removed as requested -->
                <div class="alert alert-info">
                    <i class="fas fa-info-circle me-2"></i>
                    Connection monitoring charts (Connected Devices, Connected Users, Sessions) have been removed.
                </div>'''
    
    # Replace the chart section
    new_content = content.replace(chart_section, replacement)
    
    # Write back to file
    with open('templates/database_monitoring/sqlserver_detail.html', 'w', encoding='utf-8') as f:
        f.write(new_content)
    
    print("Connection charts removed from template!")

if __name__ == "__main__":
    remove_connection_charts() 