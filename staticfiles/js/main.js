// ActMon - Enterprise Monitoring Application JavaScript

// Global variables
let refreshInterval;
let lastUpdateTime = new Date();

// Initialize application
document.addEventListener('DOMContentLoaded', function() {
    initializeApp();
});

function initializeApp() {
    console.log('ActMon initialized successfully');
    
    // Initialize form validation
    initializeFormValidation();
    
    // Update time displays
    updateTimeDisplay();
    setInterval(updateTimeDisplay, 1000);
}

function updateTimeDisplay() {
    const timeElements = document.querySelectorAll('.current-time, #lastUpdated');
    const now = new Date();
    const timeString = now.toLocaleTimeString();
    
    timeElements.forEach(element => {
        element.textContent = timeString;
    });
}

// Form validation
function initializeFormValidation() {
    const forms = document.querySelectorAll('.needs-validation');
    
    Array.from(forms).forEach(function(form) {
        form.addEventListener('submit', function(event) {
            if (!form.checkValidity()) {
                event.preventDefault();
                event.stopPropagation();
            }
            
            form.classList.add('was-validated');
        }, false);
    });
}

// Alert management
function acknowledgeAlert(alertId) {
    if (!alertId) return;
    
    const button = event.target;
    const originalText = button.textContent;
    
    // Show loading state
    button.disabled = true;
    button.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Processing...';
    
    fetch(`/alerts/acknowledge/${alertId}/`, {
        method: 'POST',
        headers: {
            'X-CSRFToken': getCSRFToken(),
            'Content-Type': 'application/json'
        }
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            showNotification('Alert acknowledged successfully', 'success');
            setTimeout(() => location.reload(), 1000);
        } else {
            showNotification('Error acknowledging alert: ' + data.message, 'error');
            button.disabled = false;
            button.textContent = originalText;
        }
    })
    .catch(error => {
        console.error('Error:', error);
        showNotification('Network error occurred', 'error');
        button.disabled = false;
        button.textContent = originalText;
    });
}

// Utility functions
function getCSRFToken() {
    const cookieValue = document.querySelector('[name=csrfmiddlewaretoken]');
    return cookieValue ? cookieValue.value : '';
}

function showNotification(message, type = 'info') {
    const alertClass = type === 'success' ? 'alert-success' : 
                      type === 'error' ? 'alert-danger' : 
                      type === 'warning' ? 'alert-warning' : 'alert-info';
    
    const alertHtml = `
        <div class="alert ${alertClass} alert-dismissible fade show position-fixed" 
             style="top: 20px; right: 20px; z-index: 9999; min-width: 300px;" role="alert">
            ${message}
            <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
        </div>
    `;
    
    document.body.insertAdjacentHTML('beforeend', alertHtml);
    
    // Auto-dismiss after 5 seconds
    setTimeout(() => {
        const alert = document.querySelector('.alert:last-of-type');
        if (alert) {
            const bsAlert = new bootstrap.Alert(alert);
            bsAlert.close();
        }
    }, 5000);
}

function refreshData() {
    location.reload();
}

// Tooltip initialization
function initializeTooltips() {
    const tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    tooltipTriggerList.map(function(tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });
}

// Real-time updates
function initializeRealTimeUpdates() {
    // Auto-refresh data every 5 minutes
    if (window.location.pathname === '/dashboard/') {
        refreshInterval = setInterval(refreshDashboardData, 300000);
    }
}

function refreshDashboardData() {
    // Refresh system metrics
    if (typeof updateSystemMetrics === 'function') {
        updateSystemMetrics();
    }
    
    // Update last refresh time
    lastUpdateTime = new Date();
    const lastUpdatedElements = document.querySelectorAll('#lastUpdated, .last-updated');
    lastUpdatedElements.forEach(element => {
        element.textContent = lastUpdateTime.toLocaleTimeString();
    });
}

// Responsive behavior
function initializeResponsive() {
    // Handle sidebar collapse on mobile
    const sidebarToggle = document.querySelector('.sidebar-toggle');
    if (sidebarToggle) {
        sidebarToggle.addEventListener('click', function() {
            document.querySelector('.sidebar').classList.toggle('show');
        });
    }
    
    // Handle table responsiveness
    makeTablesResponsive();
}

function makeTablesResponsive() {
    const tables = document.querySelectorAll('table:not(.table-responsive table)');
    tables.forEach(table => {
        if (!table.closest('.table-responsive')) {
            const wrapper = document.createElement('div');
            wrapper.className = 'table-responsive';
            table.parentNode.insertBefore(wrapper, table);
            wrapper.appendChild(table);
        }
    });
}

function formatBytes(bytes, decimals = 2) {
    if (bytes === 0) return '0 Bytes';
    
    const k = 1024;
    const dm = decimals < 0 ? 0 : decimals;
    const sizes = ['Bytes', 'KB', 'MB', 'GB', 'TB', 'PB', 'EB', 'ZB', 'YB'];
    
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    
    return parseFloat((bytes / Math.pow(k, i)).toFixed(dm)) + ' ' + sizes[i];
}

function formatUptime(seconds) {
    const days = Math.floor(seconds / 86400);
    const hours = Math.floor((seconds % 86400) / 3600);
    const minutes = Math.floor((seconds % 3600) / 60);
    
    if (days > 0) {
        return `${days}d ${hours}h ${minutes}m`;
    } else if (hours > 0) {
        return `${hours}h ${minutes}m`;
    } else {
        return `${minutes}m`;
    }
}

function animateCounter(element, targetValue, duration = 1000) {
    const startValue = 0;
    const startTime = performance.now();
    
    function updateCounter(currentTime) {
        const elapsed = currentTime - startTime;
        const progress = Math.min(elapsed / duration, 1);
        
        const currentValue = Math.floor(startValue + (targetValue - startValue) * progress);
        element.textContent = currentValue;
        
        if (progress < 1) {
            requestAnimationFrame(updateCounter);
        }
    }
    
    requestAnimationFrame(updateCounter);
}

// System metrics functions
function updateSystemMetrics() {
    fetch('/api/system-metrics/')
        .then(response => response.json())
        .then(data => {
            updateMetricCards(data);
            updateCharts(data);
        })
        .catch(error => {
            console.error('Error fetching system metrics:', error);
        });
}

function updateMetricCards(data) {
    // Update CPU usage
    const cpuElement = document.querySelector('.cpu-usage');
    if (cpuElement) {
        cpuElement.textContent = data.cpu_usage.toFixed(1) + '%';
    }
    
    // Update Memory usage
    const memoryElement = document.querySelector('.memory-usage');
    if (memoryElement) {
        memoryElement.textContent = data.memory_usage.toFixed(1) + '%';
    }
    
    // Update progress bars
    updateProgressBars(data);
}

function updateProgressBars(data) {
    const progressBars = document.querySelectorAll('.progress-bar');
    progressBars.forEach(bar => {
        const metric = bar.getAttribute('data-metric');
        if (metric && data[metric]) {
            bar.style.width = data[metric] + '%';
            bar.setAttribute('aria-valuenow', data[metric]);
        }
    });
}

function updateCharts(data) {
    // Chart update logic would go here
    // This depends on what charting library is being used
    console.log('Updating charts with data:', data);
}

// Search functionality
function initializeSearch() {
    const searchInputs = document.querySelectorAll('.search-input');
    searchInputs.forEach(input => {
        input.addEventListener('input', function() {
            const query = this.value.toLowerCase();
            const targetTable = document.querySelector(this.getAttribute('data-target'));
            
            if (targetTable) {
                filterTable(targetTable, query);
            }
        });
    });
}

function filterTable(table, query) {
    const rows = table.querySelectorAll('tbody tr');
    rows.forEach(row => {
        const text = row.textContent.toLowerCase();
        row.style.display = text.includes(query) ? '' : 'none';
    });
}

// Export functionality
function exportTableToCSV(tableId, filename = 'export.csv') {
    const table = document.querySelector(`#${tableId}`);
    if (!table) return;
    
    const rows = table.querySelectorAll('tr');
    const csvContent = Array.from(rows).map(row => {
        const cells = row.querySelectorAll('th, td');
        return Array.from(cells).map(cell => 
            `"${cell.textContent.replace(/"/g, '""')}"`
        ).join(',');
    }).join('\n');
    
    const blob = new Blob([csvContent], { type: 'text/csv' });
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    a.click();
    window.URL.revokeObjectURL(url);
}

// Theme toggle
function toggleTheme() {
    const body = document.body;
    const isDark = body.classList.contains('dark-theme');
    
    if (isDark) {
        body.classList.remove('dark-theme');
        localStorage.setItem('theme', 'light');
    } else {
        body.classList.add('dark-theme');
        localStorage.setItem('theme', 'dark');
    }
}

// Initialize theme from localStorage
function initializeTheme() {
    const savedTheme = localStorage.getItem('theme');
    if (savedTheme === 'dark') {
        document.body.classList.add('dark-theme');
    }
}

// Cleanup function
function cleanup() {
    if (refreshInterval) {
        clearInterval(refreshInterval);
    }
}

// Handle page unload
window.addEventListener('beforeunload', cleanup);

// Global error handler
window.addEventListener('error', function(e) {
    console.error('Global error:', e.error);
    showNotification('An error occurred. Please refresh the page.', 'error');
});

// Service worker registration (if needed for PWA features)
if ('serviceWorker' in navigator) {
    navigator.serviceWorker.register('/sw.js')
        .then(registration => console.log('SW registered'))
        .catch(error => console.log('SW registration failed'));
} 