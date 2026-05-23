# Glasseye AI OS Monitoring - Quick Start Guide

## 🚀 Start in 3 Steps

### 1. Ensure Redis is Running
```bash
redis-cli ping
# Should return: PONG
```

If Redis is not running:
```bash
redis-server --daemonize yes
```

### 2. Install Dependencies
```bash
cd /home/x/GlassseyeOS/dashboard
pip install -r requirements.txt
```

### 3. Start Dashboard
```bash
cd /home/x/GlassseyeOS
./start-monitoring.sh
```

## 📊 Access the Dashboard

- **Main Dashboard:** http://localhost:5000
- **Agents:** http://localhost:5000/agents
- **Findings:** http://localhost:5000/findings
- **Revenue:** http://localhost:5000/revenue

## 🔧 API Endpoints

- `GET /api/health` - System health
- `GET /api/metrics/system` - System metrics
- `GET /api/metrics/agents` - Agent status
- `GET /api/metrics/bounty` - Bug bounty metrics
- `GET /api/alerts` - Active alerts
- `GET /api/prometheus` - Prometheus metrics

## 📖 Full Documentation

See `/home/x/GlassseyeOS/docs/monitoring.md` for complete documentation.

## 🧪 Run Tests

```bash
cd /home/x/GlassseyeOS
pytest tests/test_monitoring.py -v
```

## 📝 Example Integration

See `/home/x/GlassseyeOS/examples/monitoring_integration.py` for integration example.
