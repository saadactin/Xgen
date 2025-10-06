
// Global Auto-Collection for Database Monitoring
// This script runs on all pages and performs background metric collection

(function() {
    'use strict';
    
    let globalAutoCollectEnabled = true;
    let globalCollectionInterval;
    
    // Configuration
    const COLLECTION_INTERVAL = 5 * 60 * 1000; // 5 minutes
    const MAX_RETRY_ATTEMPTS = 3;
    let retryAttempts = {};
    
    function initializeGlobalAutoCollect() {
        console.log('🌐 Initializing Global Auto-Collection...');
        
        // Only run if we're authenticated
        if (!document.querySelector('[name=csrfmiddlewaretoken]')) {
            console.log('❌ No CSRF token found - skipping auto-collection');
            return;
        }
        
        // Start the collection interval
        startGlobalCollection();
        
        // Add status indicator to page
        addGlobalStatusIndicator();
    }
    
    function startGlobalCollection() {
        if (globalCollectionInterval) {
            clearInterval(globalCollectionInterval);
        }
        
        globalCollectionInterval = setInterval(() => {
            if (globalAutoCollectEnabled) {
                collectAllDatabaseMetrics();
            }
        }, COLLECTION_INTERVAL);
        
        console.log('🔄 Global auto-collection started (every 5 minutes)');
    }
    
    function collectAllDatabaseMetrics() {
        console.log('🔄 Starting global database metrics collection...');
        
        // Get all active databases from the backend
        fetch('/database/dashboard-metrics-api/')
            .then(response => {
                if (!response.ok) {
                    throw new Error(`HTTP ${response.status}: ${response.statusText}`);
                }
                return response.json();
            })
            .then(data => {
                if (data.success && data.databases) {
                    console.log(`📊 Found ${data.databases.length} databases for collection`);
                    
                    // Collect metrics for each database
                    data.databases.forEach((db, index) => {
                        setTimeout(() => {
                            collectDatabaseMetrics(db.id, db.name);
                        }, index * 2000); // Stagger requests by 2 seconds
                    });
                }
            })
            .catch(error => {
                console.warn('⚠️ Failed to get database list for global collection:', error);
            });
    }
    
    function collectDatabaseMetrics(databaseId, databaseName) {
        const retryKey = databaseId;
        
        if (!retryAttempts[retryKey]) {
            retryAttempts[retryKey] = 0;
        }
        
        if (retryAttempts[retryKey] >= MAX_RETRY_ATTEMPTS) {
            console.warn(`⚠️ Max retries reached for database ${databaseName}, skipping`);
            return;
        }
        
        const csrfToken = document.querySelector('[name=csrfmiddlewaretoken]')?.value;
        
        fetch(`/database/database/${databaseId}/collect-metrics-bg/`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/x-www-form-urlencoded',
                'X-CSRFToken': csrfToken || ''
            }
        })
        .then(response => {
            if (!response.ok) {
                throw new Error(`HTTP ${response.status}: ${response.statusText}`);
            }
            return response.json();
        })
        .then(data => {
            if (data.success) {
                console.log(`✅ Collected metrics for ${databaseName}`);
                retryAttempts[retryKey] = 0; // Reset retry count on success
                updateGlobalStatus(`Last collected: ${new Date().toLocaleTimeString()}`);
            } else {
                console.warn(`⚠️ Failed to collect metrics for ${databaseName}:`, data.message);
                retryAttempts[retryKey]++;
            }
        })
        .catch(error => {
            console.error(`❌ Error collecting metrics for ${databaseName}:`, error);
            retryAttempts[retryKey]++;
            
            // For authentication errors, disable global collection
            if (error.message.includes('401') || error.message.includes('403')) {
                console.log('🔒 Authentication error detected, disabling global collection');
                globalAutoCollectEnabled = false;
                updateGlobalStatus('❌ Auth error - collection disabled');
            }
        });
    }
    
    function addGlobalStatusIndicator() {
        const navbar = document.querySelector('.navbar') || document.querySelector('nav');
        if (navbar) {
            const statusDiv = document.createElement('div');
            statusDiv.id = 'global-auto-collect-status';
            statusDiv.className = 'text-muted small ms-3';
            statusDiv.style.display = 'inline-block';
            statusDiv.innerHTML = '🔄 Auto-collecting every 5 min';
            
            // Add toggle button
            const toggleBtn = document.createElement('button');
            toggleBtn.className = 'btn btn-sm btn-outline-secondary ms-2';
            toggleBtn.innerHTML = '<i class="fas fa-pause"></i>';
            toggleBtn.title = 'Toggle global auto-collection';
            toggleBtn.onclick = toggleGlobalCollection;
            
            statusDiv.appendChild(toggleBtn);
            navbar.appendChild(statusDiv);
        }
    }
    
    function toggleGlobalCollection() {
        globalAutoCollectEnabled = !globalAutoCollectEnabled;
        const btn = document.querySelector('#global-auto-collect-status button');
        const status = document.querySelector('#global-auto-collect-status');
        
        if (globalAutoCollectEnabled) {
            btn.innerHTML = '<i class="fas fa-pause"></i>';
            btn.className = 'btn btn-sm btn-outline-warning ms-2';
            updateGlobalStatus('🔄 Auto-collecting every 5 min');
            console.log('🔄 Global auto-collection enabled');
        } else {
            btn.innerHTML = '<i class="fas fa-play"></i>';
            btn.className = 'btn btn-sm btn-outline-success ms-2';
            updateGlobalStatus('⏸️ Auto-collection paused');
            console.log('⏸️ Global auto-collection paused');
        }
    }
    
    function updateGlobalStatus(message) {
        const status = document.querySelector('#global-auto-collect-status');
        if (status) {
            const button = status.querySelector('button');
            status.innerHTML = message;
            if (button) {
                status.appendChild(button);
            }
        }
    }
    
    // Initialize when DOM is ready
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', initializeGlobalAutoCollect);
    } else {
        initializeGlobalAutoCollect();
    }
    
    // Cleanup on page unload
    window.addEventListener('beforeunload', function() {
        if (globalCollectionInterval) {
            clearInterval(globalCollectionInterval);
        }
    });
    
})();
