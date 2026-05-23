# Glasseye AI OS API Documentation

Complete API reference for the Glasseye AI OS external API.

## Table of Contents

- [Authentication](#authentication)
- [Endpoints](#endpoints)
  - [Scans](#scans)
  - [Agents](#agents)
  - [Findings](#findings)
  - [Metrics](#metrics)
  - [Auth Management](#auth-management)
- [WebSocket Streaming](#websocket-streaming)
- [Error Handling](#error-handling)
- [Rate Limiting](#rate-limiting)
- [SDKs](#sdks)

## Authentication

The Glasseye API uses API key authentication. Include your API key in the `X-API-Key` header:

```bash
curl -H "X-API-Key: gls_your_api_key" https://api.glasseye.ai/api/v1/scans
```

### Getting an API Key

Default API key is printed on server startup. To create additional keys:

```bash
POST /api/v1/auth/api-key
```

### Roles

- **admin** - Full access to all operations
- **operator** - Can create/modify scans, agents, submit findings
- **readonly** - Read-only access to data

## Endpoints

### Scans

#### Start Scan

Start a new vulnerability scan.

```
POST /api/v1/scans/start
```

**Request Body:**

```json
{
  "target": "https://example.com",
  "vectors": ["sql_injection", "xss", "idor"],
  "scope": {},
  "priority": 5
}
```

**Response:**

```json
{
  "id": "scan_123",
  "target": "https://example.com",
  "vectors": ["sql_injection", "xss", "idor"],
  "status": "pending",
  "started_at": "2024-01-15T10:30:00Z",
  "progress": 0.0,
  "findings_count": 0
}
```

#### Get Scan

Get scan status and details.

```
GET /api/v1/scans/{scan_id}
```

**Response:**

```json
{
  "id": "scan_123",
  "target": "https://example.com",
  "status": "running",
  "progress": 45.0,
  "findings_count": 3
}
```

#### Get Scan Findings

Get all findings for a specific scan.

```
GET /api/v1/scans/{scan_id}/findings
```

**Response:**

```json
[
  {
    "id": "finding_456",
    "scan_id": "scan_123",
    "severity": "high",
    "title": "SQL Injection in login form",
    "description": "SQL injection vulnerability detected...",
    "cwe_id": "CWE-89",
    "cvss_score": 8.5,
    "affected_url": "https://example.com/login",
    "evidence": {
      "payload": "' OR '1'='1",
      "response": "200 OK"
    },
    "remediation": "Use parameterized queries",
    "discovered_at": "2024-01-15T10:35:00Z",
    "submitted_to_hackerone": false
  }
]
```

#### Cancel Scan

Cancel a running scan.

```
DELETE /api/v1/scans/{scan_id}
```

**Response:**

```json
{
  "message": "Scan cancelled",
  "scan_id": "scan_123"
}
```

#### List Scans

List all scans with optional filtering.

```
GET /api/v1/scans?status=running&limit=100
```

**Query Parameters:**

- `status` - Filter by scan status (pending, running, completed, failed, cancelled)
- `limit` - Maximum number of results (1-1000, default: 100)

### Agents

#### Create Agent

Create a new agent.

```
POST /api/v1/agents/create
```

**Request Body:**

```json
{
  "name": "Security Scanner",
  "agent_type": "security_scanner",
  "capabilities": ["sql_injection", "xss", "idor"],
  "config": {},
  "max_concurrent_tasks": 5
}
```

**Response:**

```json
{
  "id": "agent_789",
  "name": "Security Scanner",
  "agent_type": "security_scanner",
  "status": "idle",
  "capabilities": ["sql_injection", "xss", "idor"],
  "tasks_completed": 0,
  "tasks_failed": 0,
  "created_at": "2024-01-15T10:00:00Z"
}
```

#### List Agents

List all agents.

```
GET /api/v1/agents?status=idle
```

**Query Parameters:**

- `status` - Filter by agent status (idle, running, stopped, error)

#### Execute Agent Task

Execute a task with an agent.

```
POST /api/v1/agents/{agent_id}/execute
```

**Request Body:**

```json
{
  "task_type": "scan",
  "parameters": {
    "target": "https://example.com"
  },
  "timeout": 300,
  "priority": 5
}
```

**Response:**

```json
{
  "task_id": "task_101",
  "agent_id": "agent_789",
  "status": "running",
  "started_at": "2024-01-15T10:40:00Z"
}
```

#### Get Agent Status

Get detailed agent status.

```
GET /api/v1/agents/{agent_id}/status
```

**Response:**

```json
{
  "agent": { /* Agent object */ },
  "current_tasks": [ /* Running tasks */ ],
  "completed_tasks": 42,
  "failed_tasks": 3
}
```

### Findings

#### List Findings

List findings with filtering.

```
GET /api/v1/findings?severity=high&limit=100&offset=0
```

**Query Parameters:**

- `scan_id` - Filter by scan ID
- `severity` - Filter by severity (critical, high, medium, low, info)
- `submitted` - Filter by submission status (true/false)
- `limit` - Maximum results (1-1000, default: 100)
- `offset` - Pagination offset (default: 0)

#### Get Finding

Get finding details.

```
GET /api/v1/findings/{finding_id}
```

#### Submit to HackerOne

Submit finding to HackerOne.

```
POST /api/v1/findings/{finding_id}/submit
```

**Request Body:**

```json
{
  "finding_id": "finding_456",
  "program_handle": "github",
  "title": "SQL Injection in login form",
  "vulnerability_information": "Detailed description...",
  "severity_rating": "high",
  "proof_of_concept": "Steps to reproduce..."
}
```

**Response:**

```json
{
  "submission_id": "sub_202",
  "finding_id": "finding_456",
  "report_id": "h1_12345678",
  "status": "submitted",
  "submitted_at": "2024-01-15T11:00:00Z"
}
```

### Metrics

#### System Metrics

Get system health metrics.

```
GET /api/v1/metrics/system
```

**Response:**

```json
{
  "timestamp": "2024-01-15T11:00:00Z",
  "cpu_percent": 45.2,
  "memory_percent": 62.8,
  "disk_percent": 55.3,
  "active_scans": 3,
  "active_agents": 5,
  "total_findings": 127,
  "uptime_seconds": 86400
}
```

#### Revenue Report

Get revenue report for specified period.

```
GET /api/v1/metrics/revenue?period=30d
```

**Query Parameters:**

- `period` - Time period (7d, 30d, 90d, etc.)

**Response:**

```json
{
  "period": "30d",
  "total_bounties": 45,
  "total_revenue": 125000.00,
  "critical_findings": 5,
  "high_findings": 15,
  "medium_findings": 20,
  "low_findings": 5,
  "revenue_by_severity": {
    "critical": 25000,
    "high": 37500,
    "medium": 20000,
    "low": 2500
  }
}
```

#### Agent Performance

Get agent performance metrics.

```
GET /api/v1/metrics/agents
```

**Response:**

```json
[
  {
    "agent_id": "agent_789",
    "agent_name": "Security Scanner",
    "tasks_completed": 150,
    "tasks_failed": 5,
    "average_execution_time": 45.2,
    "success_rate": 96.8,
    "uptime_percent": 99.5
  }
]
```

### Auth Management

#### Create API Key

Create a new API key (admin only).

```
POST /api/v1/auth/api-key
```

**Request Body:**

```json
{
  "name": "CI/CD Pipeline",
  "role": "operator",
  "expires_in_days": 90
}
```

#### List API Keys

List all API keys (admin only).

```
GET /api/v1/auth/api-keys
```

#### Revoke API Key

Revoke an API key (admin only).

```
DELETE /api/v1/auth/api-key/{key_id}
```

## WebSocket Streaming

Connect to real-time updates via WebSocket.

```javascript
const ws = new WebSocket('ws://localhost:8000/ws');

ws.onmessage = (event) => {
  const message = JSON.parse(event.data);
  console.log(`Event: ${message.type}`, message.data);
};
```

### Event Types

- `scan_started` - New scan started
- `scan_progress` - Scan progress update
- `scan_completed` - Scan completed
- `scan_cancelled` - Scan cancelled
- `finding_discovered` - New finding discovered
- `finding_submitted` - Finding submitted to HackerOne
- `agent_created` - New agent created

### Message Format

```json
{
  "type": "scan_progress",
  "data": {
    "scan_id": "scan_123",
    "progress": 75.0,
    "status": "running",
    "findings_count": 5
  },
  "timestamp": "2024-01-15T11:15:00Z"
}
```

## Error Handling

All errors return a consistent format:

```json
{
  "error": "HTTPException",
  "message": "Scan not found",
  "details": {},
  "timestamp": "2024-01-15T11:20:00Z"
}
```

### HTTP Status Codes

- `200` - Success
- `400` - Bad request
- `401` - Unauthorized (missing/invalid API key)
- `403` - Forbidden (insufficient permissions)
- `404` - Not found
- `429` - Rate limit exceeded
- `500` - Internal server error

## Rate Limiting

Default rate limits per API key:

- **100 requests per minute** for normal operations
- Separate limits for heavy operations (scans, etc.)

Rate limit headers:

```
X-RateLimit-Limit: 100
X-RateLimit-Remaining: 95
X-RateLimit-Reset: 1610712000
```

When rate limit is exceeded:

```json
{
  "error": "RateLimitExceeded",
  "message": "Rate limit exceeded. Limit: 100 requests per 60 seconds",
  "timestamp": "2024-01-15T11:25:00Z"
}
```

## SDKs

### Python SDK

```python
from glasseye import GlasseyeClient

client = GlasseyeClient(
    api_key="gls_your_api_key",
    base_url="http://localhost:8000"
)

# Start scan
scan = client.start_scan(
    target="https://example.com",
    vectors=["sql_injection", "xss"]
)

# Get findings
findings = client.list_findings(scan_id=scan.id)
```

### TypeScript SDK

```typescript
import { GlasseyeClient } from '@glasseye/sdk';

const client = new GlasseyeClient({
  apiKey: 'gls_your_api_key',
  baseUrl: 'http://localhost:8000',
});

// Start scan
const scan = await client.scans.start({
  target: 'https://example.com',
  vectors: ['sql_injection', 'xss'],
});

// Get findings
const findings = await client.findings.list({ scan_id: scan.id });
```

## Interactive API Documentation

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc
- **OpenAPI Schema**: http://localhost:8000/openapi.json

## Support

For issues or questions:

- GitHub Issues: https://github.com/glasseye/api/issues
- Documentation: https://docs.glasseye.ai
- Email: support@glasseye.ai
