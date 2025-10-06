
// Update the metrics display to use proper formatting
let metricsHtml = `
    <div class="row text-center">
        <div class="col-4">
            <small class="text-muted">Current</small><br>
            <strong>${formatDatabaseSize(metrics.current_size_gb)}</strong>
        </div>
        <div class="col-4">
            <small class="text-muted">Growth</small><br>
            <strong>${formatGrowthRate(metrics.growth_rate_percent)}</strong>
        </div>
        <div class="col-4">
            <small class="text-muted">Available</small><br>
            <strong>${formatDatabaseSize(metrics.available_space_gb)}</strong>
        </div>
    </div>
`;
