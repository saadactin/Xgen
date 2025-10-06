
// Enhanced Error Handling for Database Monitoring
// Prevents "Unexpected token '<'" errors and improves debugging

(function() {
    'use strict';
    
    // Enhanced fetch wrapper with better error handling
    window.safeFetch = function(url, options = {}) {
        return fetch(url, options)
            .then(response => {
                // Check if response is actually JSON
                const contentType = response.headers.get('content-type');
                
                if (!response.ok) {
                    // For HTTP errors, try to get error message
                    if (contentType && contentType.includes('application/json')) {
                        return response.json().then(data => {
                            throw new Error(data.message || data.error || `HTTP ${response.status}: ${response.statusText}`);
                        });
                    } else {
                        throw new Error(`HTTP ${response.status}: ${response.statusText}`);
                    }
                }
                
                // Check if response is JSON
                if (contentType && contentType.includes('application/json')) {
                    return response.json();
                } else {
                    // If not JSON, check if it's an error page
                    return response.text().then(text => {
                        if (text.includes('<html') || text.includes('<!DOCTYPE')) {
                            throw new Error('Server returned HTML instead of JSON - possible authentication or permission error');
                        }
                        throw new Error('Server returned non-JSON response');
                    });
                }
            });
    };
    
    // Enhanced error logging
    window.logDatabaseError = function(operation, error, context = {}) {
        const errorInfo = {
            operation: operation,
            error: error.message,
            stack: error.stack,
            timestamp: new Date().toISOString(),
            url: window.location.href,
            userAgent: navigator.userAgent,
            context: context
        };
        
        console.group(`❌ Database Error: ${operation}`);
        console.error('Error:', error.message);
        console.warn('Context:', context);
        console.debug('Full info:', errorInfo);
        console.groupEnd();
        
        // Optional: Send to error tracking service
        // sendErrorToService(errorInfo);
    };
    
    // Utility function to check authentication
    window.checkAuthentication = function() {
        const csrfToken = document.querySelector('[name=csrfmiddlewaretoken]');
        const isAuthenticated = !!csrfToken;
        
        if (!isAuthenticated) {
            console.warn('⚠️ User not authenticated - some features may not work');
        }
        
        return {
            isAuthenticated: isAuthenticated,
            csrfToken: csrfToken?.value
        };
    };
    
    // Global error handler improvements
    window.addEventListener('error', function(e) {
        if (e.error && e.error.message && e.error.message.includes('Unexpected token')) {
            logDatabaseError('JavaScript Parse Error', e.error, {
                filename: e.filename,
                lineno: e.lineno,
                colno: e.colno
            });
            
            // Show user-friendly message
            if (window.showNotification) {
                showNotification('A data loading error occurred. Please refresh the page.', 'warning');
            }
        }
    });
    
    // Unhandled promise rejection handler
    window.addEventListener('unhandledrejection', function(e) {
        logDatabaseError('Unhandled Promise Rejection', new Error(e.reason), {
            type: 'promise',
            reason: e.reason
        });
        
        // Prevent default browser behavior
        e.preventDefault();
        
        // Show user-friendly message
        if (window.showNotification) {
            showNotification('A background operation failed. Some data may not be current.', 'info');
        }
    });
    
    console.log('🛡️ Enhanced error handling initialized');
    
})();
