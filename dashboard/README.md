# Glasseye AI OS Monitoring Dashboard

Real-time monitoring and analytics dashboard for Glasseye AI OS security agents.

## Features

- **Real-time Metrics**: WebSocket-powered live updates
- **System Health**: CPU, memory, disk, network monitoring
- **Agent Status**: Track 9+ security agents 24/7
- **Bug Bounty Metrics**: Findings, submissions, revenue tracking
- **Alert System**: Configurable thresholds and notifications
- **Prometheus Export**: Integration with Grafana

## Quick Start

### Prerequisites

- Python 3.11+
- Redis server
- Node.js (for frontend assets, optional)

### Installation

1. Install dependencies:
```bash
cd /home/x/GlassseyeOS
pip install -e .
pip install flask flask-socketio redis psutil
```

2. Start Redis:
```bash
redis-server
```

3. Start the dashboard:
```bash
cd dashboard
python app.py
```

4. Open browser: `http://localhost:5000`

## Usage

### Starting Monitoring System

```python
import asyncio
from core.monitoring import MonitoringSystem

async def main():
    ms = MonitoringSystem()
    await ms.start()
    
    # Run continuously
    while True:
        await asyncio.sleep(1)

asyncio.run(main())
```

### Dashboard Pages

- **Main Dashboard** (`/`) - Overview with real-time metrics
- **Agents** (`/agents`) - Detailed agent status
- **Findings** (`/findings`) - Vulnerability summary
- **Revenue** (`/revenue`) - Financial metrics

### API Endpoints

- `GET /api/health` - System health check
- `GET /api/metrics/system` - System metrics
- `GET /api/metrics/agents` - Agent metrics
- `GET /api/metrics/bounty` - Bounty metrics
- `GET /api/alerts` - Active alerts
- `GET /api/prometheus` - Prometheus metrics

## Configuration

Environment variables:

```bash
REDIS_URL=redis://localhost:6379
METRICS_COLLECTION_INTERVAL=10
ALERT_CHECK_INTERVAL=30
CPU_THRESHOLD=85.0
MEMORY_THRESHOLD=85.0
DISK_THRESHOLD=90.0
```

## Architecture

```
monitoring/
├── core/monitoring.py          # Core monitoring system
├── dashboard/
│   ├── app.py                 # Flask application
│   ├── static/
│   │   ├── css/style.css
│   │   └── js/dashboard.js
│   ├── templates/
│   │   ├── index.html
│   │   ├── agents.html
│   │   ├── findings.html
│   │   └── revenue.html
│   └── api/
│       ├── metrics.py
│       └── websocket.py
└── tests/test_monitoring.py
```

## Testing

Run tests:
```bash
pytest tests/test_monitoring.py -v
```

## Documentation

Full documentation: `/home/x/GlassseyeOS/docs/monitoring.md`

## License

MIT License
