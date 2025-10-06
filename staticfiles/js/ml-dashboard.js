// Global variables for charts
let cpuActualVsPredictedChart = null;
let memoryActualVsPredictedChart = null;
let futurePredictionsChart = null;
let advancedPredictionsChart = null;

// Get server ID from hidden input
function getServerId() {
    const serverIdInput = document.getElementById('server-id');
    if (serverIdInput) {
        return serverIdInput.value;
    }
    // Fallback: extract from URL
    const pathParts = window.location.pathname.split('/');
    return pathParts[3] || '';
}

// Initialize everything when the document is ready
document.addEventListener('DOMContentLoaded', function() {
    console.log('Initializing ML Dashboard...');
    initializeCharts();
});

function initializeCharts() {
    try {
        // Load initial data
        loadActualVsPredicted();
        loadFuturePredictions();
        loadModelPerformance();
        
        // Set up auto-refresh every 5 minutes
        setInterval(() => {
            console.log('Auto-refreshing data...');
            loadActualVsPredicted();
            loadFuturePredictions();
            loadModelPerformance();
        }, 5 * 60 * 1000);
    } catch (error) {
        console.error('Error initializing charts:', error);
    }
}

// Button Handler Functions
function refreshAllAnalysis() {
    console.log('Refreshing all analysis data...');
    
    // Show loading state
    const refreshBtn = document.querySelector('button[onclick="refreshAllAnalysis()"]');
    if (refreshBtn) {
        const originalText = refreshBtn.innerHTML;
        refreshBtn.innerHTML = '<i class="fas fa-spinner fa-spin me-1"></i>Refreshing...';
        refreshBtn.disabled = true;
        
        // Reset button after 3 seconds
        setTimeout(() => {
            refreshBtn.innerHTML = originalText;
            refreshBtn.disabled = false;
        }, 3000);
    }
    
    // Reload all data
    loadActualVsPredicted();
    loadFuturePredictions();
    loadModelPerformance();
}

function trainModels() {
    console.log('Training models...');
    const serverId = getServerId();
    
    if (!serverId) {
        alert('Error: Server ID not found');
        return;
    }
    
    // Show loading state
    const trainBtn = document.querySelector('button[onclick="trainModels()"]');
    if (trainBtn) {
        const originalText = trainBtn.innerHTML;
        trainBtn.innerHTML = '<i class="fas fa-spinner fa-spin me-1"></i>Training...';
        trainBtn.disabled = true;
        
        // Make API call to train models
        fetch(`/database/ml/${serverId}/train-models/`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': getCsrfToken()
            }
        })
        .then(response => {
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            return response.json();
        })
        .then(data => {
            console.log('Training response:', data);
            alert(data.message || 'Model training started successfully');
            
            // Refresh data after training
            setTimeout(() => {
                refreshAllAnalysis();
            }, 2000);
        })
        .catch(error => {
            console.error('Error training models:', error);
            alert('Error training models: ' + error.message);
        })
        .finally(() => {
            // Reset button
            trainBtn.innerHTML = originalText;
            trainBtn.disabled = false;
        });
    }
}

// Helper function to get CSRF token
function getCsrfToken() {
    const csrfToken = document.querySelector('[name=csrfmiddlewaretoken]');
    if (csrfToken) {
        return csrfToken.value;
    }
    
    // Try to get from cookies
    const name = 'csrftoken';
    let cookieValue = null;
    if (document.cookie && document.cookie !== '') {
        const cookies = document.cookie.split(';');
        for (let i = 0; i < cookies.length; i++) {
            const cookie = cookies[i].trim();
            if (cookie.substring(0, name.length + 1) === (name + '=')) {
                cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                break;
            }
        }
    }
    return cookieValue;
}

// Actual vs Predicted Loading
function loadActualVsPredicted() {
    console.log('Loading actual vs predicted data...');
    const serverId = getServerId();
    
    fetch(`/database/ml/${serverId}/actual-vs-predicted/`)
        .then(response => {
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            return response.json();
        })
        .then(data => {
            updateCpuActualVsPredictedChart(data);
            updateMemoryActualVsPredictedChart(data);
            updateCpuSummary(data);
            updateMemorySummary(data);
        })
        .catch(error => {
            console.error('Error loading actual vs predicted data:', error);
            showChartError('Actual vs Predicted', error);
        });
}

// Future Predictions Loading
function loadFuturePredictions() {
    console.log('Loading future predictions...');
    const serverId = getServerId();
    
    fetch(`/database/ml/${serverId}/enhanced-future-predictions/`)
        .then(response => {
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            return response.json();
        })
        .then(data => {
            updateFuturePredictionsChart(data);
            if (data.cpu_metrics) {
                updateCpuSummary(data.cpu_metrics);
            }
            if (data.memory_metrics) {
                updateMemorySummary(data.memory_metrics);
            }
        })
        .catch(error => {
            console.error('Error loading future predictions:', error);
            showChartError('Future Predictions', error);
        });
}

// Model Performance Loading
function loadModelPerformance() {
    console.log('Loading model performance...');
    const serverId = getServerId();
    
    fetch(`/database/ml/${serverId}/model-performance/`)
        .then(response => {
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            return response.json();
        })
        .then(data => {
            updatePerformanceTrends(data);
        })
        .catch(error => {
            console.error('Error loading model performance:', error);
            showChartError('Model Performance', error);
        });
}

// Chart Update Functions
function updateCpuActualVsPredictedChart(data) {
    const ctx = document.getElementById('cpuActualVsPredictedChart');
    if (!ctx) {
        console.warn('CPU chart element not found');
        return;
    }

    // Destroy existing chart if it exists
    if (cpuActualVsPredictedChart) {
        cpuActualVsPredictedChart.destroy();
    }

    if (data.error) {
        ctx.parentElement.innerHTML = `<div class="alert alert-info">${data.error}</div>`;
        return;
    }

    if (!data.timestamps || !data.actual_cpu || !data.predicted_cpu) {
        ctx.parentElement.innerHTML = '<div class="alert alert-warning">No CPU data available</div>';
        return;
    }

    const timestamps = data.timestamps.map(ts => new Date(ts));

    cpuActualVsPredictedChart = new Chart(ctx, {
        type: 'line',
        data: {
            labels: timestamps,
            datasets: [{
                label: 'Actual CPU %',
                data: data.actual_cpu,
                borderColor: '#dc3545',
                backgroundColor: 'rgba(220, 53, 69, 0.1)',
                lineTension: 0.4,
                pointRadius: 2,
                fill: false
            }, {
                label: 'Predicted CPU %',
                data: data.predicted_cpu,
                borderColor: '#ff6b9d',
                backgroundColor: 'rgba(255, 107, 157, 0.1)',
                borderDash: [5, 5],
                lineTension: 0.4,
                pointRadius: 2,
                fill: false
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            title: {
                display: true,
                text: 'CPU Performance: Actual vs Predicted',
                fontSize: 14
            },
            legend: {
                position: 'top'
            },
            scales: {
                xAxes: [{
                    type: 'time',
                    time: {
                        unit: 'hour',
                        displayFormats: { hour: 'HH:mm' },
                        tooltipFormat: 'MMM DD, HH:mm'
                    },
                    scaleLabel: { display: true, labelString: 'Time' }
                }],
                yAxes: [{
                    scaleLabel: { display: true, labelString: 'CPU Usage (%)' },
                    ticks: { min: 0, max: 100 }
                }]
            }
        }
    });
}

function updateMemoryActualVsPredictedChart(data) {
    const ctx = document.getElementById('memoryActualVsPredictedChart');
    if (!ctx) {
        console.warn('Memory chart element not found');
        return;
    }

    // Destroy existing chart if it exists
    if (memoryActualVsPredictedChart) {
        memoryActualVsPredictedChart.destroy();
    }

    if (data.error) {
        ctx.parentElement.innerHTML = `<div class="alert alert-info">${data.error}</div>`;
        return;
    }

    if (!data.timestamps || !data.actual_memory || !data.predicted_memory) {
        ctx.parentElement.innerHTML = '<div class="alert alert-warning">No memory data available</div>';
        return;
    }

    const timestamps = data.timestamps.map(ts => new Date(ts));

    memoryActualVsPredictedChart = new Chart(ctx, {
        type: 'line',
        data: {
            labels: timestamps,
            datasets: [{
                label: 'Actual Memory %',
                data: data.actual_memory,
                borderColor: '#3498db',
                backgroundColor: 'rgba(52, 152, 219, 0.1)',
                lineTension: 0.4,
                pointRadius: 2,
                fill: false
            }, {
                label: 'Predicted Memory %',
                data: data.predicted_memory,
                borderColor: '#6c5ce7',
                backgroundColor: 'rgba(108, 92, 231, 0.1)',
                borderDash: [5, 5],
                lineTension: 0.4,
                pointRadius: 2,
                fill: false
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            title: {
                display: true,
                text: 'Memory Performance: Actual vs Predicted',
                fontSize: 14
            },
            legend: {
                position: 'top'
            },
            scales: {
                xAxes: [{
                    type: 'time',
                    time: {
                        unit: 'hour',
                        displayFormats: { hour: 'HH:mm' },
                        tooltipFormat: 'MMM DD, HH:mm'
                    },
                    scaleLabel: { display: true, labelString: 'Time' }
                }],
                yAxes: [{
                    scaleLabel: { display: true, labelString: 'Memory Usage (%)' },
                    ticks: { min: 0, max: 100 }
                }]
            }
        }
    });
}

function updateFuturePredictionsChart(data) {
    const ctx = document.getElementById('futurePredictionsChart');
    if (!ctx) {
        console.warn('Future predictions chart element not found');
        return;
    }

    // Destroy existing chart if it exists
    if (futurePredictionsChart) {
        futurePredictionsChart.destroy();
    }

    if (!data.timestamps || !data.cpu_predictions || !data.memory_predictions) {
        ctx.parentElement.innerHTML = '<div class="alert alert-warning">No future prediction data available</div>';
        return;
    }

    const timestamps = data.timestamps.map(ts => new Date(ts));

    futurePredictionsChart = new Chart(ctx, {
        type: 'line',
        data: {
            labels: timestamps,
            datasets: [{
                label: 'CPU Usage Prediction',
                data: data.cpu_predictions,
                borderColor: 'rgba(255, 99, 132, 1)',
                backgroundColor: 'rgba(255, 99, 132, 0.2)',
                borderWidth: 2,
                fill: true
            }, {
                label: 'Memory Usage Prediction',
                data: data.memory_predictions,
                borderColor: 'rgba(54, 162, 235, 1)',
                backgroundColor: 'rgba(54, 162, 235, 0.2)',
                borderWidth: 2,
                fill: true
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            title: {
                display: true,
                text: 'Future Performance Predictions',
                fontSize: 14
            },
            scales: {
                xAxes: [{
                    type: 'time',
                    time: {
                        unit: 'hour',
                        displayFormats: { hour: 'HH:mm' },
                        tooltipFormat: 'MMM DD, HH:mm'
                    },
                    scaleLabel: { display: true, labelString: 'Time' }
                }],
                yAxes: [{
                    scaleLabel: { display: true, labelString: 'Usage' },
                    ticks: { min: 0 }
                }]
            }
        }
    });
}

// Summary Updates
function updateCpuSummary(cpuMetrics) {
    const cpuSummaryElement = document.getElementById('cpu-summary');
    if (!cpuSummaryElement) {
        console.warn('CPU summary element not found');
        return;
    }

    const trend = cpuMetrics.trend || 'stable';
    const currentUsage = cpuMetrics.current_usage || 0;
    const predictedUsage = cpuMetrics.predicted_usage || 0;
    
    let trendIcon = '';
    let trendClass = '';
    
    switch(trend) {
        case 'increasing':
            trendIcon = '<i class="fas fa-arrow-up text-danger"></i>';
            trendClass = 'text-danger';
            break;
        case 'decreasing':
            trendIcon = '<i class="fas fa-arrow-down text-success"></i>';
            trendClass = 'text-success';
            break;
        default:
            trendIcon = '<i class="fas fa-minus text-warning"></i>';
            trendClass = 'text-warning';
    }

    cpuSummaryElement.innerHTML = `
        <div class="metric-value ${trendClass}">
            <span class="current-value">${currentUsage}%</span>
            ${trendIcon}
            <span class="predicted-value">(Predicted: ${predictedUsage}%)</span>
        </div>
        <div class="metric-label">CPU Usage</div>
    `;
}

function updateMemorySummary(memoryMetrics) {
    const memorySummaryElement = document.getElementById('memory-summary');
    if (!memorySummaryElement) {
        console.warn('Memory summary element not found');
        return;
    }

    const trend = memoryMetrics.trend || 'stable';
    const currentUsage = memoryMetrics.current_usage || 0;
    const predictedUsage = memoryMetrics.predicted_usage || 0;
    
    let trendIcon = '';
    let trendClass = '';
    
    switch(trend) {
        case 'increasing':
            trendIcon = '<i class="fas fa-arrow-up text-danger"></i>';
            trendClass = 'text-danger';
            break;
        case 'decreasing':
            trendIcon = '<i class="fas fa-arrow-down text-success"></i>';
            trendClass = 'text-success';
            break;
        default:
            trendIcon = '<i class="fas fa-minus text-warning"></i>';
            trendClass = 'text-warning';
    }

    memorySummaryElement.innerHTML = `
        <div class="metric-value ${trendClass}">
            <span class="current-value">${currentUsage} MB</span>
            ${trendIcon}
            <span class="predicted-value">(Predicted: ${predictedUsage} MB)</span>
        </div>
        <div class="metric-label">Memory Usage</div>
    `;
}

function updatePerformanceTrends(data) {
    const trendsElement = document.getElementById('performance-trends');
    if (!trendsElement) {
        console.warn('Performance trends element not found');
        return;
    }

    if (!data || !data.metrics) {
        trendsElement.innerHTML = '<div class="alert alert-warning">No performance trend data available</div>';
        return;
    }

    const metrics = data.metrics || {};
    const accuracy = metrics.accuracy || 0;
    const rmse = metrics.rmse || 0;
    const trend = metrics.trend || 'stable';

    let trendIcon = '';
    let trendClass = '';
    
    switch(trend) {
        case 'improving':
            trendIcon = '<i class="fas fa-arrow-up text-success"></i>';
            trendClass = 'text-success';
            break;
        case 'degrading':
            trendIcon = '<i class="fas fa-arrow-down text-danger"></i>';
            trendClass = 'text-danger';
            break;
        default:
            trendIcon = '<i class="fas fa-minus text-warning"></i>';
            trendClass = 'text-warning';
    }

    trendsElement.innerHTML = `
        <div class="row">
            <div class="col-md-6">
                <div class="performance-metric">
                    <div class="metric-label">Model Accuracy</div>
                    <div class="metric-value ${trendClass}">
                        ${(accuracy * 100).toFixed(1)}% ${trendIcon}
                    </div>
                </div>
            </div>
            <div class="col-md-6">
                <div class="performance-metric">
                    <div class="metric-label">RMSE</div>
                    <div class="metric-value">
                        ${rmse.toFixed(2)}
                    </div>
                </div>
            </div>
        </div>
    `;
}

// Error Display
function showChartError(chartName, error) {
    const errorDiv = document.createElement('div');
    errorDiv.className = 'alert alert-danger';
    errorDiv.innerHTML = `
        <strong>Error loading ${chartName} data:</strong><br>
        ${error.message || 'Unknown error occurred'}
    `;
    
    // Find the chart container and display error
    const containers = document.querySelectorAll('.chart-container');
    containers.forEach(container => {
        const canvas = container.querySelector('canvas');
        if (canvas && canvas.id.includes(chartName.replace(/\s+/g, ''))) {
            container.innerHTML = '';
            container.appendChild(errorDiv);
        }
    });
} 