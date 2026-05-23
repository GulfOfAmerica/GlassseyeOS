# Glasseye API & SDK - Quick Start Guide

## 🚀 Start the API Server

### Method 1: Using the start script
```bash
cd /home/x/GlassseyeOS
./start_api.sh
```

### Method 2: Manual start
```bash
cd /home/x/GlassseyeOS/api
python server.py
```

The server will start on **http://localhost:8000**

## 🔑 API Key

On server startup, you'll see:
```
Default API Key: gls_xxxxxxxxxxxxx
```

Copy this key for authentication.

## 📚 Interactive Documentation

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc
- **OpenAPI Schema**: http://localhost:8000/openapi.json

## 🐍 Python SDK Usage

```python
from glasseye import GlasseyeClient

# Initialize client
client = GlasseyeClient(
    api_key="gls_your_api_key",
    base_url="http://localhost:8000"
)

# Start a scan
scan = client.start_scan(
    target="https://example.com",
    vectors=["sql_injection", "xss", "idor"]
)

print(f"Scan started: {scan.id}")

# Get findings
findings = client.list_findings(scan_id=scan.id)
for finding in findings:
    print(f"{finding.severity}: {finding.title}")

# Submit to HackerOne
if findings:
    submission = client.submit_finding(
        finding_id=findings[0].id,
        program_handle="github"
    )
    print(f"Submitted: {submission.submission_id}")
```

## 🟦 TypeScript SDK Usage

```typescript
import { GlasseyeClient } from '@glasseye/sdk';

const client = new GlasseyeClient({
  apiKey: 'gls_your_api_key',
  baseUrl: 'http://localhost:8000',
});

// Start a scan
const scan = await client.scans.start({
  target: 'https://example.com',
  vectors: ['sql_injection', 'xss', 'idor'],
});

console.log(`Scan started: ${scan.id}`);

// Get findings
const findings = await client.findings.list({ scan_id: scan.id });
findings.forEach((finding) => {
  console.log(`${finding.severity}: ${finding.title}`);
});

// Submit to HackerOne
if (findings.length > 0) {
  const submission = await client.findings.submit(findings[0].id, {
    program_handle: 'github',
  });
  console.log(`Submitted: ${submission.submission_id}`);
}
```

## 🌐 WebSocket Streaming

### Python
```python
client.connect_websocket()

@client.on("scan_progress")
def on_progress(data):
    print(f"Scan {data['scan_id']}: {data['progress']}%")

@client.on("finding_discovered")
def on_finding(data):
    print(f"New finding: {data['title']}")
```

### TypeScript
```typescript
client.connectWebSocket();

client.on('scan_progress', (data) => {
  console.log(`Scan ${data.scan_id}: ${data.progress}%`);
});

client.on('finding_discovered', (data) => {
  console.log(`New finding: ${data.title}`);
});
```

## 🧪 Testing

```bash
# Run API tests
cd /home/x/GlassseyeOS
pytest tests/api/test_api.py -v

# Run SDK tests
pytest tests/api/test_sdk.py -v
```

## 📖 Full Documentation

See `/home/x/GlassseyeOS/docs/api.md` for complete API reference.

## 🎯 Common Use Cases

### CI/CD Integration
```python
# In your CI pipeline
scan = client.start_scan(target=os.environ["DEPLOY_URL"])
while scan.status == "running":
    time.sleep(5)
    scan = client.get_scan(scan.id)

# Fail if critical findings
critical = client.list_findings(scan_id=scan.id, severity="critical")
if critical:
    sys.exit(1)
```

### Dashboard Integration
```typescript
// React component
const [metrics, setMetrics] = useState<SystemMetrics>();

useEffect(() => {
  const fetchMetrics = async () => {
    const m = await client.metrics.system();
    setMetrics(m);
  };
  fetchMetrics();
}, []);
```

### HackerOne Automation
```python
# Auto-submit findings
findings = client.list_findings(severity="high", submitted=False)
for finding in findings:
    client.submit_finding(finding.id, program_handle="target")
```

## 🛠️ Troubleshooting

### Import Error
```bash
# Install SDK dependencies
pip install requests websocket-client
```

### Connection Refused
```bash
# Make sure server is running
curl http://localhost:8000/health
```

### Authentication Failed
```bash
# Verify API key in headers
curl -H "X-API-Key: gls_your_key" http://localhost:8000/api/v1/scans
```

## 🎉 You're Ready!

Start the server, grab your API key, and begin integrating Glasseye AI OS!
