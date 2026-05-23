// Glasseye AI OS Dashboard - Real-Time Updates

let socket;
let systemChart, findingsChart;
let metricsHistory = {
    cpu: [],
    memory: [],
    disk: [],
    timestamps: []
};

// Initialize WebSocket connection
function initWebSocket() {
    socket = io();
    
    socket.on('connect', () => {
        console.log('WebSocket connected');
        updateConnectionStatus(true);
        socket.emit('subscribe_metrics', {});
    });
    
    socket.on('disconnect', () => {
        console.log('WebSocket disconnected');
        updateConnectionStatus(false);
    });
    
    socket.on('metrics_update', (data) => {
        updateDashboard(data);
    });
    
    socket.on('connection_response', (data) => {
        console.log('Connection response:', data);
    });
}

// Update connection status indicator
function updateConnectionStatus(connected) {
    const statusEl = document.getElementById('connection-status');
    if (statusEl) {
        if (connected) {
            statusEl.innerHTML = '<i class="bi bi-circle-fill text-success"></i> Connected';
        } else {
            statusEl.innerHTML = '<i class="bi bi-circle-fill text-danger"></i> Disconnected';
        }
    }
}

// Initialize charts
function initCharts() {
    // System metrics chart
    const systemCtx = document.getElementById('system-chart');
    if (systemCtx) {
        systemChart = new Chart(systemCtx.getContext('2d'), {
            type: 'line',
            data: {
                labels: [],
                datasets: [
                    {
                        label: 'CPU %',
                        data: [],
                        borderColor: 'rgb(255, 99, 132)',
                        backgroundColor: 'rgba(255, 99, 132, 0.1)',
                        tension: 0.4
                    },
                    {
                        label: 'Memory %',
                        data: [],
                        borderColor: 'rgb(54, 162, 235)',
                        backgroundColor: 'rgba(54, 162, 235, 0.1)',
                        tension: 0.4
                    },
                    {
                        label: 'Disk %',
                        data: [],
                        borderColor: 'rgb(255, 206, 86)',
                        backgroundColor: 'rgba(255, 206, 86, 0.1)',
                        tension: 0.4
                    }
                ]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                scales: {
                    y: {
                        beginAtZero: true,
                        max: 100
                    }
                },
                plugins: {
                    legend: {
                        display: true,
                        position: 'top'
                    }
                }
            }
        });
    }
    
    // Findings chart
    const findingsCtx = document.getElementById('findings-chart');
    if (findingsCtx) {
        findingsChart = new Chart(findingsCtx.getContext('2d'), {
            type: 'doughnut',
            data: {
                labels: ['Critical', 'High', 'Medium', 'Low', 'Info'],
                datasets: [{
                    data: [0, 0, 0, 0, 0],
                    backgroundColor: [
                        'rgba(220, 53, 69, 0.8)',
                        'rgba(255, 193, 7, 0.8)',
                        'rgba(13, 202, 240, 0.8)',
                        'rgba(108, 117, 125, 0.8)',
                        'rgba(33, 37, 41, 0.8)'
                    ],
                    borderWidth: 2
                }]
            },
            options: {
                responsive: true,
                plugins: {
                    legend: {
                        position: 'right'
                    }
                }
            }
        });
    }
}

// Update dashboard with new metrics
function updateDashboard(data) {
    if (!data) return;
    
    // Update status cards
    if (data.system) {
        updateStatusCard('cpu-usage', data.system.cpu, 'cpu-progress');
        updateStatusCard('memory-usage', data.system.memory, 'memory-progress');
        updateStatusCard('disk-usage', data.system.disk, 'disk-progress');
    }
    
    if (data.revenue !== undefined) {
        const revenueEl = document.getElementById('total-revenue');
        if (revenueEl) {
            revenueEl.textContent = '$' + data.revenue.toLocaleString();
        }
    }
    
    // Update system chart
    if (systemChart && data.system) {
        const now = new Date().toLocaleTimeString();
        
        metricsHistory.timestamps.push(now);
        metricsHistory.cpu.push(data.system.cpu);
        metricsHistory.memory.push(data.system.memory);
        metricsHistory.disk.push(data.system.disk);
        
        // Keep only last 20 data points
        if (metricsHistory.timestamps.length > 20) {
            metricsHistory.timestamps.shift();
            metricsHistory.cpu.shift();
            metricsHistory.memory.shift();
            metricsHistory.disk.shift();
        }
        
        systemChart.data.labels = metricsHistory.timestamps;
        systemChart.data.datasets[0].data = metricsHistory.cpu;
        systemChart.data.datasets[1].data = metricsHistory.memory;
        systemChart.data.datasets[2].data = metricsHistory.disk;
        systemChart.update('none');
    }
}

// Update status card
function updateStatusCard(elementId, value, progressId) {
    const element = document.getElementById(elementId);
    const progress = document.getElementById(progressId);
    
    if (element) {
        element.textContent = value.toFixed(1) + '%';
    }
    
    if (progress) {
        progress.style.width = value + '%';
        
        // Change color based on value
        progress.className = 'progress-bar';
        if (value >= 90) {
            progress.classList.add('bg-danger');
        } else if (value >= 75) {
            progress.classList.add('bg-warning');
        } else {
            progress.classList.add('bg-success');
        }
    }
}

// Load system metrics
function loadSystemMetrics() {
    fetch('/api/metrics/system')
        .then(res => res.json())
        .then(data => {
            if (data.cpu) {
                updateStatusCard('cpu-usage', data.cpu.usage_percent, 'cpu-progress');
            }
            if (data.memory) {
                updateStatusCard('memory-usage', data.memory.usage_percent, 'memory-progress');
            }
            if (data.disk) {
                updateStatusCard('disk-usage', data.disk.usage_percent, 'disk-progress');
            }
        })
        .catch(err => console.error('Error loading system metrics:', err));
}

// Load agent metrics
function loadAgentMetrics() {
    fetch('/api/metrics/agents')
        .then(res => res.json())
        .then(data => {
            const grid = document.getElementById('agents-grid');
            if (grid && data.agents) {
                if (data.agents.length === 0) {
                    grid.innerHTML = '<div class="col-12 text-center text-muted">No agents running</div>';
                    return;
                }
                
                grid.innerHTML = data.agents.map(agent => `
                    <div class="col-md-4 mb-3">
                        <div class="agent-card ${agent.status}">
                            <h6 class="mb-1">${agent.name}</h6>
                            <span class="badge bg-${getStatusColor(agent.status)}">${agent.status}</span>
                            <small class="d-block mt-2">
                                <i class="bi bi-check-circle"></i> ${agent.tasks_completed} tasks
                                <i class="bi bi-shield-check ms-2"></i> ${agent.findings} findings
                            </small>
                        </div>
                    </div>
                `).join('');
            }
        })
        .catch(err => console.error('Error loading agent metrics:', err));
}

// Load bounty metrics
function loadBountyMetrics() {
    fetch('/api/metrics/bounty')
        .then(res => res.json())
        .then(data => {
            // Update revenue
            const revenueEl = document.getElementById('total-revenue');
            if (revenueEl) {
                revenueEl.textContent = '$' + (data.revenue?.total || 0).toLocaleString();
            }
            
            // Update findings chart
            if (findingsChart && data.findings_by_severity) {
                findingsChart.data.datasets[0].data = [
                    data.findings_by_severity.critical || 0,
                    data.findings_by_severity.high || 0,
                    data.findings_by_severity.medium || 0,
                    data.findings_by_severity.low || 0,
                    data.findings_by_severity.info || 0
                ];
                findingsChart.update();
            }
        })
        .catch(err => console.error('Error loading bounty metrics:', err));
}

// Load active alerts
function loadAlerts() {
    fetch('/api/alerts')
        .then(res => res.json())
        .then(data => {
            const alertsList = document.getElementById('alerts-list');
            if (alertsList && data.alerts) {
                if (data.alerts.length === 0) {
                    alertsList.innerHTML = '<p class="text-muted">No active alerts</p>';
                    return;
                }
                
                alertsList.innerHTML = data.alerts.map(alert => `
                    <div class="alert-item ${alert.severity}">
                        <strong>${alert.severity.toUpperCase()}</strong>: ${alert.message}
                        <br>
                        <small class="text-muted">${alert.component} - ${new Date(alert.timestamp).toLocaleString()}</small>
                    </div>
                `).join('');
            }
        })
        .catch(err => console.error('Error loading alerts:', err));
}

// Get status color for badges
function getStatusColor(status) {
    const colors = {
        'running': 'success',
        'idle': 'info',
        'crashed': 'danger',
        'maintenance': 'warning',
        'stopped': 'secondary'
    };
    return colors[status] || 'secondary';
}

// Initialize on page load
document.addEventListener('DOMContentLoaded', () => {
    initCharts();
    initWebSocket();
    
    // Initial data load
    loadSystemMetrics();
    loadAgentMetrics();
    loadBountyMetrics();
    loadAlerts();
    
    // Periodic refresh (fallback if WebSocket fails)
    setInterval(() => {
        if (!socket || !socket.connected) {
            loadSystemMetrics();
            loadAgentMetrics();
            loadBountyMetrics();
            loadAlerts();
        }
    }, 10000);
});
