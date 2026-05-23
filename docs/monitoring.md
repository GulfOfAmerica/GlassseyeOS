# Glasseye AI OS - Monitoring & Analytics System

## Overview

The Glasseye AI OS Monitoring & Analytics System provides comprehensive real-time visibility into the operation of autonomous security agents, bug bounty activities, and system health.

## Architecture

### Components

```
monitoring/
├── core/monitoring.py          # Core monitoring system
├── dashboard/                  # Web dashboard
│   ├── app.py                 # Flask application
│   ├── static/                # CSS/JS assets
│   ├── templates/             # HTML templates
│   └── api/                   # REST & WebSocket APIs
└── tests/test_monitoring.py   # Comprehensive tests
```

### System Diagram

```
┌─────────────────────────────────────────────────────┐
│                 Monitoring System                    │
├─────────────────────────────────────────────────────┤
│                                                      │
│  ┌──────────────┐  ┌──────────────┐  ┌───────────┐ │
│  │   Metrics    │  │    Alert     │  │ Prometheus│ │
│  │  Collector   │  │   Manager    │  │  Exporter │ │
│  └──────┬───────┘  └──────┬───────┘  └─────┬─────┘ │
│         │                 │                 │        │
│         └─────────┬───────┴─────────────────┘        │
│                   │                                  │
│              ┌────▼────┐                             │
│              │  Redis  │                             │
│              └─────────┘                             │
└─────────────────────────────────────────────────────┘
                        │
        ┌───────────────┼───────────────┐
        │               │               │
   ┌────▼────┐    ┌────▼────┐    ┌────▼────┐
   │   Web   │    │ WebSocket│    │ Grafana │
   │Dashboard│    │  Clients │    │         │
   └─────────┘    └─────────┘    └─────────┘
```

## Features

### 1. System Health Monitoring

Tracks critical system resources in real-time:

- **CPU Usage**: Percentage utilization with threshold alerts
- **Memory Usage**: RAM consumption and availability
- **Disk Usage**: Storage capacity and free space
- **Network I/O**: Bytes sent/received
- **Process Counts**: Total processes and Python processes

**Thresholds:**
- CPU: 85% warning, 95% critical
- Memory: 85% warning, 95% critical
- Disk: 90% warning, 95% critical

### 2. Agent Status Tracking

Monitors all security agents 24/7:

**Agent Metrics:**
- Status (running, idle, crashed, maintenance, stopped)
- Uptime in seconds
- Tasks completed/failed
- Findings discovered
- CPU and memory usage per agent
- Error count

**Example:**
```python
from core.monitoring import MonitoringSystem

ms = MonitoringSystem()
await ms.start()

agent_stats = ms.get_agent_stats()
for agent_id, metrics in agent_stats.items():
    print(f"{metrics.agent_name}: {metrics.status}")
    print(f"  Findings: {metrics.findings_discovered}")
    print(f"  Uptime: {metrics.uptime_seconds}s")
```

### 3. Bug Bounty Metrics

Comprehensive tracking of vulnerability research:

**Finding Metrics:**
- Total findings by severity (Critical, High, Medium, Low, Info)
- Active vulnerability scans
- Time to discovery

**Submission Metrics:**
- Pending submissions
- Triaged reports
- Accepted findings
- Rejected reports
- Duplicate submissions
- Acceptance rate percentage

**Revenue Tracking:**
- Total revenue (USD)
- Revenue by month
- Revenue by target program
- Revenue by agent
- Average payout per finding

### 4. Performance Analytics

**Tracked Metrics:**
- Agent execution time per task
- Success rate by attack vector
- Resource utilization per agent
- API rate limit consumption
- Cache hit rates
- Database query performance

### 5. Alert System

Intelligent alerting with configurable thresholds:

**Alert Severities:**
- **INFO**: Informational events
- **WARNING**: Potential issues (80-90% thresholds)
- **ERROR**: Serious problems requiring attention
- **CRITICAL**: System-threatening issues (>95% resource usage, agent crashes)

**Alert Types:**
- Resource exhaustion (CPU, memory, disk)
- Agent crashes and errors
- High-value finding discoveries
- Rate limit approaching
- Security sandbox breaches

**Example:**
```python
from core.monitoring import Alert, AlertSeverity

alert = Alert(
    id='high-cpu-001',
    severity=AlertSeverity.CRITICAL,
    component='system',
    message='CPU usage at 98%',
    metadata={'cpu_percent': 98.0}
)

await ms.trigger_alert(alert)
```

## Usage

### Starting the Monitoring System

```python
import asyncio
from core.monitoring import MonitoringSystem

async def main():
    # Initialize monitoring
    ms = MonitoringSystem(
        redis_url="redis://localhost:6379",
        collection_interval=10,  # seconds
        alert_check_interval=30   # seconds
    )
    
    # Start monitoring
    await ms.start()
    
    # System runs continuously
    try:
        while True:
            await asyncio.sleep(1)
    except KeyboardInterrupt:
        await ms.stop()

asyncio.run(main())
```

### Starting the Web Dashboard

```bash
cd /home/x/GlassseyeOS/dashboard
python app.py
```

Access at: `http://localhost:5000`

### Collecting Metrics Manually

```python
# Get current health report
health = ms.get_system_health()

print(f"Overall Status: {health.overall_status}")
print(f"CPU: {health.system_metrics.cpu_usage_percent}%")
print(f"Memory: {health.system_metrics.memory_usage_percent}%")
print(f"Active Agents: {len(health.agent_metrics)}")
print(f"Total Findings: {health.bounty_metrics.total_findings}")
print(f"Revenue: ${health.bounty_metrics.total_revenue}")
```

### Recording Events

```python
from core.monitoring import Event

event = Event(
    event_type='vulnerability_discovered',
    component='sql-injection-agent',
    message='SQL injection found in login endpoint',
    metadata={
        'severity': 'high',
        'target': 'example.com',
        'endpoint': '/api/login'
    }
)

await ms.record_event(event)
```

### Revenue Reports

```python
from core.monitoring import TimePeriod

# Get monthly revenue report
report = await ms.get_revenue_report(TimePeriod.MONTH)

print(f"Period: {report['period']}")
print(f"Total Revenue: ${report['total_revenue']}")
print(f"Acceptance Rate: {report['acceptance_rate']}%")
print(f"Findings by Severity:")
for severity, count in report['findings_by_severity'].items():
    print(f"  {severity}: {count}")
```

## Web Dashboard

### Pages

1. **Dashboard** (`/`) - Main overview with real-time metrics
2. **Agents** (`/agents`) - Detailed agent status table
3. **Findings** (`/findings`) - Vulnerability findings summary
4. **Revenue** (`/revenue`) - Financial metrics and charts

### Real-Time Updates

The dashboard uses WebSocket for live updates every 5 seconds:

```javascript
// Client-side JavaScript
socket.on('metrics_update', (data) => {
    updateCPU(data.system.cpu);
    updateMemory(data.system.memory);
    updateDisk(data.system.disk);
    updateRevenue(data.revenue);
});
```

### API Endpoints

#### GET `/api/health`
System health check

**Response:**
```json
{
    "status": "ok",
    "overall_status": "healthy",
    "timestamp": "2024-01-15T10:30:00Z",
    "system": {
        "cpu_usage": 45.2,
        "memory_usage": 62.1,
        "disk_usage": 75.3,
        "processes": 342
    }
}
```

#### GET `/api/metrics/system`
Detailed system metrics

**Response:**
```json
{
    "timestamp": "2024-01-15T10:30:00Z",
    "cpu": {
        "usage_percent": 45.2,
        "count": 8
    },
    "memory": {
        "usage_percent": 62.1,
        "total_gb": 16.0,
        "available_gb": 6.1
    },
    "disk": {
        "usage_percent": 75.3,
        "total_gb": 500.0,
        "free_gb": 123.5
    }
}
```

#### GET `/api/metrics/agents`
Agent status and metrics

**Response:**
```json
{
    "agents": [
        {
            "id": "agent-001",
            "name": "SQL Injection Scanner",
            "status": "running",
            "uptime_seconds": 86400,
            "tasks_completed": 142,
            "tasks_failed": 3,
            "findings": 12,
            "cpu_usage": 15.2,
            "memory_mb": 256.5,
            "error_count": 0
        }
    ]
}
```

#### GET `/api/metrics/bounty`
Bug bounty metrics

**Response:**
```json
{
    "total_findings": 127,
    "findings_by_severity": {
        "critical": 3,
        "high": 15,
        "medium": 42,
        "low": 58,
        "info": 9
    },
    "submissions": {
        "pending": 5,
        "triaged": 3,
        "accepted": 89,
        "rejected": 25,
        "duplicate": 8
    },
    "revenue": {
        "total": 45750.00,
        "by_month": {"2024-01": 12500, "2024-02": 18250},
        "by_target": {"hackerone": 25000, "bugcrowd": 20750},
        "by_agent": {"sql-scanner": 15000, "xss-hunter": 12500}
    },
    "acceptance_rate": 71.2
}
```

#### GET `/api/alerts`
Active alerts

**Response:**
```json
{
    "alerts": [
        {
            "id": "cpu_1705318200",
            "severity": "warning",
            "component": "system",
            "message": "High CPU usage: 88.5%",
            "timestamp": "2024-01-15T10:30:00Z",
            "acknowledged": false,
            "resolved": false,
            "metadata": {"cpu_percent": 88.5}
        }
    ]
}
```

#### GET `/api/revenue/<period>`
Revenue report for time period

**Periods:** `hour`, `day`, `week`, `month`, `year`

## Prometheus Integration

### Metrics Exported

The system exposes Prometheus metrics at `/api/prometheus`:

```
# HELP glasseye_cpu_usage_percent CPU usage percentage
# TYPE glasseye_cpu_usage_percent gauge
glasseye_cpu_usage_percent 45.2

# HELP glasseye_memory_usage_percent Memory usage percentage
# TYPE glasseye_memory_usage_percent gauge
glasseye_memory_usage_percent 62.1

# HELP glasseye_active_agents_total Number of active agents
# TYPE glasseye_active_agents_total gauge
glasseye_active_agents_total{status="running"} 8
glasseye_active_agents_total{status="idle"} 2

# HELP glasseye_bounty_revenue_usd Total revenue in USD
# TYPE glasseye_bounty_revenue_usd gauge
glasseye_bounty_revenue_usd 45750.0
```

### Grafana Configuration

1. Add Prometheus data source:
   ```yaml
   datasources:
     - name: Glasseye Prometheus
       type: prometheus
       url: http://localhost:5000/api/prometheus
   ```

2. Import dashboard JSON (see `grafana-dashboard.json`)

3. Key panels:
   - System resource usage (CPU, memory, disk)
   - Agent status grid
   - Revenue over time
   - Findings by severity
   - Alert timeline

## Configuration

### Environment Variables

```bash
# Redis connection
REDIS_URL=redis://localhost:6379

# Collection intervals
METRICS_COLLECTION_INTERVAL=10  # seconds
ALERT_CHECK_INTERVAL=30         # seconds

# Alert thresholds
CPU_THRESHOLD=85.0              # percent
MEMORY_THRESHOLD=85.0           # percent
DISK_THRESHOLD=90.0             # percent

# Dashboard
FLASK_SECRET_KEY=your-secret-key
DASHBOARD_PORT=5000
```

### Redis Schema

The monitoring system uses Redis for:

**Agent Data:**
```
agent:{agent_id} -> hash
  name: agent-name
  status: running|idle|crashed|maintenance|stopped
  uptime: seconds
  tasks_completed: count
  tasks_failed: count
  findings: count
  cpu_usage: percent
  memory_mb: megabytes
  errors: count
```

**Bounty Metrics:**
```
bounty:findings -> hash
  critical: count
  high: count
  medium: count
  low: count
  info: count

bounty:submissions -> hash
  pending: count
  triaged: count
  accepted: count
  rejected: count
  duplicate: count

bounty:revenue -> hash
  total: amount (float)
```

**Events Log:**
```
events:log -> list (max 10000 items)
  [JSON event objects]
```

**Active Alerts:**
```
alerts:active -> list
  [JSON alert objects]
```

## Testing

Run the comprehensive test suite:

```bash
cd /home/x/GlassseyeOS
pytest tests/test_monitoring.py -v
```

**Test Coverage:**
- System metrics collection
- Agent metrics collection
- Bounty metrics calculation
- Alert threshold checking
- Alert acknowledgment/resolution
- Prometheus exporter
- Event recording
- Revenue reporting

## Performance Considerations

### Optimization Tips

1. **Collection Interval**: Adjust based on load
   - High activity: 5-10 seconds
   - Normal operation: 10-30 seconds
   - Low activity: 30-60 seconds

2. **History Retention**: Limit in-memory history
   ```python
   metricsHistory = deque(maxlen=1000)  # Last 1000 metrics
   ```

3. **Redis Connection Pooling**: Use connection pool for high throughput

4. **WebSocket Scaling**: Use Redis pub/sub for multi-instance deployments

### Resource Usage

Typical resource consumption:
- **CPU**: 2-5% (during collection)
- **Memory**: 50-100 MB
- **Disk**: Minimal (Redis persistence)
- **Network**: ~10-50 KB/s (WebSocket updates)

## Troubleshooting

### Common Issues

**1. "Monitoring system not initialized"**
- Ensure Redis is running: `redis-cli ping`
- Check Redis connection string
- Verify network connectivity

**2. WebSocket not connecting**
- Check CORS settings in `app.py`
- Verify port 5000 is accessible
- Check browser console for errors

**3. Missing metrics**
- Verify agents are writing to Redis
- Check collection interval isn't too long
- Review Redis key patterns

**4. High memory usage**
- Reduce `maxlen` on deque collections
- Trim Redis lists more frequently
- Increase collection intervals

### Debug Mode

Enable detailed logging:

```python
import logging
logging.basicConfig(level=logging.DEBUG)

ms = MonitoringSystem()
await ms.start()
```

## Security Considerations

1. **Authentication**: Add authentication to dashboard endpoints
2. **Rate Limiting**: Implement rate limits on API endpoints
3. **HTTPS**: Use TLS for production deployments
4. **Redis Security**: Use password authentication for Redis
5. **Input Validation**: Sanitize all user inputs

## Future Enhancements

- [ ] Historical trend analysis with ML
- [ ] Anomaly detection for unusual patterns
- [ ] Predictive alerts (forecast resource exhaustion)
- [ ] Custom dashboard widgets
- [ ] Mobile app for alerts
- [ ] Integration with Slack/Discord for notifications
- [ ] Automated remediation actions
- [ ] Multi-region monitoring

## Support

For issues or questions:
- GitHub Issues: [glasseye-os/issues](https://github.com/glasseye-os/issues)
- Documentation: `/home/x/GlassseyeOS/docs/`
- Examples: `/home/x/GlassseyeOS/examples/monitoring/`

## License

MIT License - See LICENSE file for details
