# Glasseye Python SDK

Official Python SDK for the Glasseye AI OS API.

## Installation

```bash
pip install glasseye
```

## Quick Start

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

# Get scan status
scan = client.get_scan(scan.id)
print(f"Progress: {scan.progress}%")

# List findings
findings = client.list_findings(scan_id=scan.id)
for finding in findings:
    print(f"{finding.severity}: {finding.title}")

# Submit finding to HackerOne
if findings:
    submission = client.submit_finding(
        finding_id=findings[0].id,
        program_handle="github"
    )
    print(f"Submitted: {submission.submission_id}")
```

## WebSocket Streaming

```python
from glasseye import GlasseyeClient

client = GlasseyeClient(api_key="your_key")

# Connect WebSocket
client.connect_websocket()

# Register event handlers
@client.on("scan_progress")
def on_progress(data):
    print(f"Scan progress: {data['progress']}%")

@client.on("finding_discovered")
def on_finding(data):
    print(f"New finding: {data['title']}")

# Start scan
scan = client.start_scan(target="https://example.com")

# Keep running to receive updates
import time
while scan.status != "completed":
    time.sleep(1)
    scan = client.get_scan(scan.id)
```

## API Reference

### Scans

- `start_scan(target, vectors, **kwargs)` - Start a new scan
- `get_scan(scan_id)` - Get scan details
- `get_scan_findings(scan_id)` - Get scan findings
- `cancel_scan(scan_id)` - Cancel a scan
- `list_scans(status, limit)` - List all scans

### Agents

- `create_agent(name, agent_type, capabilities, **kwargs)` - Create agent
- `list_agents(status)` - List all agents
- `get_agent(agent_id)` - Get agent details
- `execute_agent(agent_id, task_type, parameters, **kwargs)` - Execute task
- `get_agent_status(agent_id)` - Get agent status

### Findings

- `list_findings(scan_id, severity, submitted, limit, offset)` - List findings
- `get_finding(finding_id)` - Get finding details
- `submit_finding(finding_id, program_handle, **kwargs)` - Submit to HackerOne

### Metrics

- `get_system_metrics()` - Get system metrics
- `get_revenue_report(period)` - Get revenue report
- `get_agent_metrics()` - Get agent performance

## License

MIT
