/*
 * ActMon Offline Handler
 * Handles offline functionality and fallbacks
 */

(function() {
    'use strict';
    
    // Use unique variable names to avoid conflicts
    let actMonOfflineState = false;
    let actMonOfflineIndicator = null;

    // Initialize offline detection when DOM is ready
    document.addEventListener('DOMContentLoaded', function() {
        initializeOfflineSupport();
    });

    function initializeOfflineSupport() {
        checkNetworkStatus();
        setupOfflineHandlers();
        setupResourceFallbacks();
        console.log('✅ ActMon offline support initialized');
    }

    function checkNetworkStatus() {
        // Check if navigator.onLine is available
        if (typeof navigator.onLine !== 'undefined') {
            actMonOfflineState = !navigator.onLine;
            updateOfflineStatus();
        }
        
        // Test if external resources can be loaded
        testExternalResources();
    }

    function setupOfflineHandlers() {
        // Listen for network events
        if (typeof window.addEventListener !== 'undefined') {
            window.addEventListener('online', function() {
                actMonOfflineState = false;
                updateOfflineStatus();
                console.log('🌐 Network connection restored');
            });

            window.addEventListener('offline', function() {
                actMonOfflineState = true;
                updateOfflineStatus();
                console.log('📡 Network connection lost - switching to offline mode');
            });
        }
    }

    function setupResourceFallbacks() {
        // Set up fallbacks for CSS and JS resources
        const resourceFallbacks = [
            {
                selector: 'link[href*="bootstrap"]',
                fallback: 'static/vendor/bootstrap/css/bootstrap.min.css'
            },
            {
                selector: 'link[href*="fontawesome"]',
                fallback: 'static/vendor/fontawesome/css/all.min.css'
            }
        ];

        resourceFallbacks.forEach(function(resource) {
            const elements = document.querySelectorAll(resource.selector);
            elements.forEach(function(element) {
                element.addEventListener('error', function() {
                    console.log('🔄 Loading local fallback:', resource.fallback);
                    element.href = '/' + resource.fallback;
                });
            });
        });
    }

    function testExternalResources() {
        // Test connectivity by attempting to load a small external resource
        const testImg = new Image();
        testImg.onload = function() {
            if (actMonOfflineState) {
                actMonOfflineState = false;
                updateOfflineStatus();
            }
        };
        testImg.onerror = function() {
            if (!actMonOfflineState) {
                actMonOfflineState = true;
                updateOfflineStatus();
            }
        };
        // Use a small, reliable test URL
        testImg.src = 'data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7';
    }

    function updateOfflineStatus() {
        // Update UI to reflect offline status
        if (actMonOfflineState) {
            showOfflineIndicator();
            enableOfflineFallbacks();
        } else {
            hideOfflineIndicator();
            disableOfflineFallbacks();
        }
    }

    function showOfflineIndicator() {
        if (!actMonOfflineIndicator) {
            actMonOfflineIndicator = document.createElement('div');
            actMonOfflineIndicator.id = 'actmon-offline-indicator';
            actMonOfflineIndicator.innerHTML = '📡 Offline Mode - Limited functionality';
            actMonOfflineIndicator.style.cssText = `
                position: fixed;
                top: 0;
                left: 0;
                right: 0;
                background: #ff6b35;
                color: white;
                padding: 8px;
                text-align: center;
                font-weight: bold;
                z-index: 9999;
                font-size: 14px;
            `;
            document.body.insertBefore(actMonOfflineIndicator, document.body.firstChild);
        }
        actMonOfflineIndicator.style.display = 'block';
    }

    function hideOfflineIndicator() {
        if (actMonOfflineIndicator) {
            actMonOfflineIndicator.style.display = 'none';
        }
    }

    function enableOfflineFallbacks() {
        // Replace external icons with emoji fallbacks
        const iconReplacements = {
            'fa-database': '🗄',
            'fa-chart-line': '📈',
            'fa-chart-pie': '📊',
            'fa-server': '🖥',
            'fa-users': '👥',
            'fa-bell': '🔔',
            'fa-cog': '⚙',
            'fa-sync-alt': '🔄',
            'fa-plus': '➕',
            'fa-edit': '✏',
            'fa-check': '✅',
            'fa-times': '❌'
        };

        Object.keys(iconReplacements).forEach(function(iconClass) {
            const elements = document.querySelectorAll('.' + iconClass);
            elements.forEach(function(element) {
                if (!element.dataset.originalText) {
                    element.dataset.originalText = element.textContent;
                    element.textContent = iconReplacements[iconClass];
                    element.style.fontFamily = 'Arial, sans-serif';
                }
            });
        });

        // Replace broken charts with messages
        replaceBrokenCharts();
    }

    function disableOfflineFallbacks() {
        // Restore original icons
        const elements = document.querySelectorAll('[data-original-text]');
        elements.forEach(function(element) {
            element.textContent = element.dataset.originalText;
            element.style.fontFamily = '';
            delete element.dataset.originalText;
        });
    }

    function replaceBrokenCharts() {
        // Find canvas elements that might be broken charts
        const canvases = document.querySelectorAll('canvas');
        canvases.forEach(function(canvas) {
            const context = canvas.getContext('2d');
            if (context && !canvas.dataset.offlineReplaced) {
                canvas.dataset.offlineReplaced = 'true';
                
                // Clear canvas and show offline message
                context.clearRect(0, 0, canvas.width, canvas.height);
                context.fillStyle = '#f8f9fa';
                context.fillRect(0, 0, canvas.width, canvas.height);
                
                context.fillStyle = '#6c757d';
                context.font = '16px Arial, sans-serif';
                context.textAlign = 'center';
                context.fillText('📊 Chart offline', canvas.width / 2, canvas.height / 2 - 10);
                context.fillText('Refresh when online', canvas.width / 2, canvas.height / 2 + 20);
            }
        });
    }

    // Export status for other scripts to check
    window.ActMonOffline = {
        isOffline: function() {
            return actMonOfflineState;
        },
        forceOfflineMode: function() {
            actMonOfflineState = true;
            updateOfflineStatus();
        },
        forceOnlineMode: function() {
            actMonOfflineState = false;
            updateOfflineStatus();
        }
    };

})(); 