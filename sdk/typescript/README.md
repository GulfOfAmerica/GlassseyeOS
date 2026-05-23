# Glasseye TypeScript SDK

Official TypeScript/JavaScript SDK for the Glasseye AI OS API.

## Installation

```bash
npm install @glasseye/sdk
# or
yarn add @glasseye/sdk
```

## Quick Start

```typescript
import { GlasseyeClient, ScanStatus } from '@glasseye/sdk';

// Initialize client
const client = new GlasseyeClient({
  apiKey: 'gls_your_api_key',
  baseUrl: 'http://localhost:8000',
});

// Start a scan
const scan = await client.scans.start({
  target: 'https://example.com',
  vectors: ['sql_injection', 'xss', 'idor'],
  priority: 8,
});

console.log(`Scan started: ${scan.id}`);

// Get scan status
const status = await client.scans.get(scan.id);
console.log(`Progress: ${status.progress}%`);

// List findings
const findings = await client.findings.list({ scan_id: scan.id });
findings.forEach((finding) => {
  console.log(`${finding.severity}: ${finding.title}`);
});

// Submit finding to HackerOne
if (findings.length > 0) {
  const submission = await client.findings.submit(findings[0].id, {
    program_handle: 'github',
  });
  console.log(`Submitted: ${submission.submission_id}`);
}
```

## WebSocket Streaming

```typescript
import { GlasseyeClient } from '@glasseye/sdk';

const client = new GlasseyeClient({ apiKey: 'your_key' });

// Connect WebSocket
client.connectWebSocket();

// Register event handlers
client.on('scan_progress', (data) => {
  console.log(`Scan progress: ${data.progress}%`);
});

client.on('finding_discovered', (data) => {
  console.log(`New finding: ${data.title}`);
});

// Start scan
const scan = await client.scans.start({ target: 'https://example.com' });

// Updates will be received via WebSocket callbacks
```

## API Reference

### Scans

```typescript
client.scans.start(request: ScanRequest): Promise<Scan>
client.scans.get(scanId: string): Promise<Scan>
client.scans.getFindings(scanId: string): Promise<Finding[]>
client.scans.cancel(scanId: string): Promise<void>
client.scans.list(options?: { status?: ScanStatus; limit?: number }): Promise<Scan[]>
```

### Agents

```typescript
client.agents.create(spec: AgentSpec): Promise<Agent>
client.agents.list(options?: { status?: AgentStatus }): Promise<Agent[]>
client.agents.get(agentId: string): Promise<Agent>
client.agents.execute(agentId: string, task: TaskRequest): Promise<TaskResult>
client.agents.getStatus(agentId: string): Promise<AgentStatus>
```

### Findings

```typescript
client.findings.list(filters?: FindingFilters): Promise<Finding[]>
client.findings.get(findingId: string): Promise<Finding>
client.findings.submit(findingId: string, submission: SubmissionRequest): Promise<Submission>
```

### Metrics

```typescript
client.metrics.system(): Promise<SystemMetrics>
client.metrics.revenue(period?: string): Promise<RevenueReport>
client.metrics.agents(): Promise<AgentPerformance[]>
```

## TypeScript Support

The SDK is written in TypeScript and provides full type definitions for all API operations.

## License

MIT
