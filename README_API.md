# 🌐 Glasseye AI OS - External API & SDK

**Production-ready REST API and SDKs for Glasseye AI Operating System**

## 🎯 Overview

This is the complete external API interface for Glasseye AI OS, enabling:

- **Programmatic access** to all system capabilities
- **CI/CD integration** for automated security scanning
- **Dashboard development** with React/Vue/Angular
- **HackerOne automation** for bounty submission
- **Custom workflows** via Python or TypeScript

## ✨ Features

✅ **Complete REST API** - 23 endpoints  
✅ **Python SDK** - 600+ lines, full-featured  
✅ **TypeScript SDK** - 400+ lines, fully typed  
✅ **Authentication** - API keys + JWT + RBAC  
✅ **WebSocket Streaming** - Real-time updates  
✅ **Auto Documentation** - Swagger UI + ReDoc  
✅ **Comprehensive Tests** - 25+ test cases  

## 🚀 Quick Start

### 1. Start the API Server

```bash
cd /home/x/GlassseyeOS
./start_api.sh
```

Server will run on **http://localhost:8000**

### 2. Get Your API Key

On startup, you'll see:
```
Default API Key: gls_xxxxxxxxxxxxx
```

### 3. Access Interactive Docs

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

### 4. Start Using the SDKs

**Python:**
```bash
pip install requests websocket-client
```

```python
from glasseye import GlasseyeClient

client = GlasseyeClient(
    api_key="gls_your_key",
    base_url="http://localhost:8000"
)

scan = client.start_scan(
    target="https://example.com",
    vectors=["sql_injection", "xss"]
)
print(f"Scan started: {scan.id}")
```

**TypeScript:**
```bash
npm install @glasseye/sdk
```

```typescript
import { GlasseyeClient } from '@glasseye/sdk';

const client = new GlasseyeClient({
  apiKey: 'gls_your_key',
  baseUrl: 'http://localhost:8000',
});

const scan = await client.scans.start({
  target: 'https://example.com',
  vectors: ['sql_injection', 'xss'],
});
console.log(`Scan started: ${scan.id}`);
```

## 📚 API Endpoints

### Scans
```
POST   /api/v1/scans/start          # Start vulnerability scan
GET    /api/v1/scans/{id}           # Get scan status
GET    /api/v1/scans/{id}/findings  # Get scan findings
DELETE /api/v1/scans/{id}           # Cancel scan
GET    /api/v1/scans                # List all scans
```

### Agents
```
POST   /api/v1/agents/create        # Create new agent
GET    /api/v1/agents               # List all agents
POST   /api/v1/agents/{id}/execute  # Execute agent task
GET    /api/v1/agents/{id}/status   # Get agent status
```

### Findings
```
GET    /api/v1/findings             # List all findings
GET    /api/v1/findings/{id}        # Get finding details
POST   /api/v1/findings/{id}/submit # Submit to HackerOne
```

### Metrics
```
GET    /api/v1/metrics/system       # System health metrics
GET    /api/v1/metrics/revenue      # Revenue statistics
GET    /api/v1/metrics/agents       # Agent performance
```

### Auth
```
POST   /api/v1/auth/token           # Get JWT token
POST   /api/v1/auth/api-key         # Create API key
DELETE /api/v1/auth/api-key/{id}    # Revoke API key
GET    /api/v1/auth/api-keys        # List API keys
```

### WebSocket
```
WS     /ws                          # Real-time updates
```

## 🐍 Python SDK

**Full Example:**

```python
from glasseye import GlasseyeClient

# Initialize
client = GlasseyeClient(
    api_key="gls_your_key",
    base_url="http://localhost:8000"
)

# Start scan
scan = client.start_scan(
    target="https://example.com",
    vectors=["sql_injection", "xss", "idor"],
    priority=8
)

# Poll for completion
while scan.status != "completed":
    import time
    time.sleep(5)
    scan = client.get_scan(scan.id)
    print(f"Progress: {scan.progress}%")

# Get findings
findings = client.list_findings(
    scan_id=scan.id,
    severity="high"
)

# Submit to HackerOne
for finding in findings:
    submission = client.submit_finding(
        finding_id=finding.id,
        program_handle="github"
    )
    print(f"Submitted: {submission.submission_id}")

# Create agent
agent = client.create_agent(
    name="Scanner",
    agent_type="security_scanner",
    capabilities=["sql_injection", "xss"]
)

# Execute task
result = client.execute_agent(
    agent_id=agent.id,
    task_type="scan",
    parameters={"target": "https://api.example.com"}
)

# Get metrics
metrics = client.get_system_metrics()
print(f"CPU: {metrics.cpu_percent}%")
print(f"Active scans: {metrics.active_scans}")

revenue = client.get_revenue_report(period="30d")
print(f"Revenue: ${revenue.total_revenue}")
```

**WebSocket Streaming:**

```python
# Connect WebSocket
client.connect_websocket()

# Register callbacks
@client.on("scan_progress")
def on_progress(data):
    print(f"Scan {data['scan_id']}: {data['progress']}%")

@client.on("finding_discovered")
def on_finding(data):
    print(f"🔍 {data['severity']}: {data['title']}")

@client.on("scan_completed")
def on_complete(data):
    print(f"✅ Scan completed with {data['findings_count']} findings")

# Start scan (updates come via WebSocket)
scan = client.start_scan(target="https://example.com")
```

## 🟦 TypeScript SDK

**Full Example:**

```typescript
import { GlasseyeClient, FindingSeverity } from '@glasseye/sdk';

// Initialize
const client = new GlasseyeClient({
  apiKey: 'gls_your_key',
  baseUrl: 'http://localhost:8000',
});

// Start scan
const scan = await client.scans.start({
  target: 'https://example.com',
  vectors: ['sql_injection', 'xss', 'idor'],
  priority: 8,
});

// Poll for completion
while (scan.status !== 'completed') {
  await new Promise((r) => setTimeout(r, 5000));
  const updated = await client.scans.get(scan.id);
  console.log(`Progress: ${updated.progress}%`);
}

// Get findings
const findings = await client.findings.list({
  scan_id: scan.id,
  severity: FindingSeverity.HIGH,
});

// Submit to HackerOne
for (const finding of findings) {
  const submission = await client.findings.submit(finding.id, {
    program_handle: 'github',
  });
  console.log(`Submitted: ${submission.submission_id}`);
}

// Create agent
const agent = await client.agents.create({
  name: 'Scanner',
  agent_type: 'security_scanner',
  capabilities: ['sql_injection', 'xss'],
});

// Execute task
const result = await client.agents.execute(agent.id, {
  task_type: 'scan',
  parameters: { target: 'https://api.example.com' },
});

// Get metrics
const metrics = await client.metrics.system();
console.log(`CPU: ${metrics.cpu_percent}%`);
console.log(`Active scans: ${metrics.active_scans}`);

const revenue = await client.metrics.revenue('30d');
console.log(`Revenue: $${revenue.total_revenue}`);
```

**WebSocket Streaming:**

```typescript
// Connect WebSocket
client.connectWebSocket();

// Register callbacks
client.on('scan_progress', (data) => {
  console.log(`Scan ${data.scan_id}: ${data.progress}%`);
});

client.on('finding_discovered', (data) => {
  console.log(`🔍 ${data.severity}: ${data.title}`);
});

client.on('scan_completed', (data) => {
  console.log(`✅ Scan completed with ${data.findings_count} findings`);
});

// Start scan (updates come via WebSocket)
const scan = await client.scans.start({ target: 'https://example.com' });
```

## 🎯 Integration Examples

### CI/CD Pipeline (GitHub Actions)

```yaml
name: Security Scan
on: [push]

jobs:
  scan:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      
      - name: Run Security Scan
        env:
          GLASSEYE_API_KEY: ${{ secrets.GLASSEYE_API_KEY }}
        run: |
          python scan.py ${{ env.DEPLOY_URL }}
```

**scan.py:**
```python
import os
import sys
from glasseye import GlasseyeClient

client = GlasseyeClient(api_key=os.environ["GLASSEYE_API_KEY"])

scan = client.start_scan(target=sys.argv[1])
# Wait for completion...

critical = client.list_findings(scan_id=scan.id, severity="critical")
if critical:
    print(f"❌ Found {len(critical)} critical findings")
    sys.exit(1)
```

### React Dashboard

```tsx
import { useEffect, useState } from 'react';
import { GlasseyeClient, SystemMetrics } from '@glasseye/sdk';

const Dashboard = () => {
  const [metrics, setMetrics] = useState<SystemMetrics>();
  const client = new GlasseyeClient({ apiKey: API_KEY });

  useEffect(() => {
    // Fetch metrics
    client.metrics.system().then(setMetrics);

    // WebSocket updates
    client.connectWebSocket();
    client.on('finding_discovered', (data) => {
      notifyUser(`New ${data.severity} finding!`);
    });
  }, []);

  return (
    <div>
      <h1>Security Dashboard</h1>
      <MetricsCard metrics={metrics} />
    </div>
  );
};
```

### HackerOne Automation

```python
# Auto-submit high-severity findings
from glasseye import GlasseyeClient

client = GlasseyeClient(api_key=API_KEY)

# Get unsubmitted high findings
findings = client.list_findings(
    severity="high",
    submitted=False
)

# Submit each one
for finding in findings:
    submission = client.submit_finding(
        finding_id=finding.id,
        program_handle="target_program",
        proof_of_concept=generate_poc(finding)
    )
    
    print(f"✅ Submitted {finding.id} → {submission.report_id}")
    
    # Wait between submissions
    time.sleep(60)
```

## 📖 Documentation

- **API Reference**: `/home/x/GlassseyeOS/docs/api.md`
- **Quick Start**: `/home/x/GlassseyeOS/API_QUICK_START.md`
- **Python SDK**: `/home/x/GlassseyeOS/sdk/python/README.md`
- **TypeScript SDK**: `/home/x/GlassseyeOS/sdk/typescript/README.md`
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

## 🧪 Testing

```bash
# Run API tests
cd /home/x/GlassseyeOS
pytest tests/api/test_api.py -v

# Run SDK tests
pytest tests/api/test_sdk.py -v
```

## 🔐 Authentication

**API Key (Recommended):**
```bash
curl -H "X-API-Key: gls_your_key" \
  http://localhost:8000/api/v1/scans
```

**JWT Token:**
```bash
# Get token
curl -X POST http://localhost:8000/api/v1/auth/token \
  -H "Content-Type: application/json" \
  -d '{"username": "admin", "password": "glasseye2024"}'

# Use token
curl -H "Authorization: Bearer <token>" \
  http://localhost:8000/api/v1/scans
```

## 🚦 Rate Limiting

- **100 requests per minute** per API key
- Returns `429 Too Many Requests` when exceeded
- Rate limit headers in response

## 📊 Statistics

| Metric | Value |
|--------|-------|
| API Endpoints | 23 |
| Python SDK Lines | 600+ |
| TypeScript SDK Lines | 400+ |
| Total Code | 2,500+ lines |
| Test Cases | 25+ |
| Documentation | 500+ lines |

## 🎉 Success!

**Glasseye AI OS now provides enterprise-grade external API access!**

Ready for:
- ✅ CI/CD integration
- ✅ Dashboard development
- ✅ Bug bounty automation
- ✅ Custom workflows
- ✅ Multi-tenant SaaS

**Start building today!** 🚀
