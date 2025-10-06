
// Function to format database size with proper precision
function formatDatabaseSize(sizeInGb) {
    if (sizeInGb === 0 || sizeInGb === null || sizeInGb === undefined) {
        return '0 GB';
    }
    
    if (sizeInGb < 0.01) {
        // For very small values, convert back to MB
        const sizeInMb = sizeInGb * 1024;
        return sizeInMb.toFixed(2) + ' MB';
    } else if (sizeInGb < 1) {
        // For small values, use 4 decimal places
        return sizeInGb.toFixed(4) + ' GB';
    } else {
        // For larger values, use 2 decimal places
        return sizeInGb.toFixed(2) + ' GB';
    }
}

// Function to format growth rate with proper precision
function formatGrowthRate(rate) {
    if (rate === 0 || rate === null || rate === undefined) {
        return '0%';
    }
    
    if (Math.abs(rate) < 0.01) {
        return rate.toFixed(4) + '%';
    } else {
        return rate.toFixed(2) + '%';
    }
}
