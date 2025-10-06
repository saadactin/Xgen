// Clean Frontend Template - Replace chart functions

// Disable all chart loading functions
function loadConnectionMonitoringData(hours = null) {
    console.log('Connection monitoring disabled - rebuilding from scratch');
    showNoDataMessage('connectedDevicesChart');
    showNoDataMessage('connectedUsersChart');
    showNoDataMessage('sessionsChart');
}

function loadCpuMonitoringData(hours = null) {
    console.log('CPU monitoring disabled - rebuilding from scratch');
    showNoDataMessage('coreCountChart');
    showNoDataMessage('instanceCpuUtilizationChart');
    showNoDataMessage('osCpuUtilizationChart');
    showNoDataMessage('signalWaitsChart');
}

function loadDiskMonitoringData(hours = null) {
    console.log('Disk monitoring disabled - rebuilding from scratch');
    showNoDataMessage('pageReadsChart');
    showNoDataMessage('pageWritesChart');
    showNoDataMessage('diskQueueLengthChart');
    showNoDataMessage('ioWaitTimeChart');
}

function loadMemoryMonitoringData(hours = null) {
    console.log('Memory monitoring disabled - rebuilding from scratch');
    showNoDataMessage('bufferCacheHitRatioChart');
    showNoDataMessage('logActivityChart');
}

function loadWaitMonitoringData(hours = null) {
    console.log('Wait monitoring disabled - rebuilding from scratch');
    showNoDataMessage('totalInstanceWaitTimeChart');
    showNoDataMessage('sampledWaitTimeChart');
}

// Generic function to show no data message
function showNoDataMessage(chartId) {
    const canvas = document.getElementById(chartId);
    if (canvas) {
        const ctx = canvas.getContext('2d');
        ctx.clearRect(0, 0, canvas.width, canvas.height);
        ctx.font = '16px Arial';
        ctx.fillStyle = '#999';
        ctx.textAlign = 'center';
        ctx.fillText('No data available', canvas.width/2, canvas.height/2 - 10);
        ctx.fillText('Rebuilding from scratch...', canvas.width/2, canvas.height/2 + 10);
    }
}

// Disable chart creation functions
function createConnectionCharts(data) {
    console.log('Connection charts disabled');
    showNoDataMessage('connectedDevicesChart');
    showNoDataMessage('connectedUsersChart');
    showNoDataMessage('sessionsChart');
}

function createCpuCharts(data) {
    console.log('CPU charts disabled');
    showNoDataMessage('coreCountChart');
    showNoDataMessage('instanceCpuUtilizationChart');
    showNoDataMessage('osCpuUtilizationChart');
    showNoDataMessage('signalWaitsChart');
}

function createDiskCharts(data) {
    console.log('Disk charts disabled');
    showNoDataMessage('pageReadsChart');
    showNoDataMessage('pageWritesChart');
    showNoDataMessage('diskQueueLengthChart');
    showNoDataMessage('ioWaitTimeChart');
}

function createMemoryCharts(data) {
    console.log('Memory charts disabled');
    showNoDataMessage('bufferCacheHitRatioChart');
    showNoDataMessage('logActivityChart');
}

function createWaitCharts(data) {
    console.log('Wait charts disabled');
    showNoDataMessage('totalInstanceWaitTimeChart');
    showNoDataMessage('sampledWaitTimeChart');
}

// Disable auto-refresh
function initializeCharts() {
    console.log('Chart initialization disabled - rebuilding from scratch');
    // Show no data messages for all charts
    const chartIds = [
        'connectedDevicesChart', 'connectedUsersChart', 'sessionsChart',
        'coreCountChart', 'instanceCpuUtilizationChart', 'osCpuUtilizationChart', 'signalWaitsChart',
        'pageReadsChart', 'pageWritesChart', 'diskQueueLengthChart', 'ioWaitTimeChart',
        'bufferCacheHitRatioChart', 'logActivityChart',
        'totalInstanceWaitTimeChart', 'sampledWaitTimeChart'
    ];
    
    chartIds.forEach(chartId => {
        showNoDataMessage(chartId);
    });
    
    // Update timestamp
    updateLastUpdateTime();
}

// Keep the timestamp update function
function updateLastUpdateTime() {
    const now = new Date();
    const timeString = now.toLocaleTimeString('en-US', { 
        hour: '2-digit', 
        minute: '2-digit', 
        second: '2-digit',
        hour12: false 
    });
    const lastUpdateElement = document.getElementById('lastUpdateTime');
    if (lastUpdateElement) {
        lastUpdateElement.textContent = timeString;
    }
}
