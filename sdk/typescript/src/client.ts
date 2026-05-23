/**
 * Glasseye AI OS TypeScript SDK
 */

export enum ScanStatus {
  PENDING = 'pending',
  RUNNING = 'running',
  COMPLETED = 'completed',
  FAILED = 'failed',
  CANCELLED = 'cancelled',
}

export enum FindingSeverity {
  CRITICAL = 'critical',
  HIGH = 'high',
  MEDIUM = 'medium',
  LOW = 'low',
  INFO = 'info',
}

export enum AgentStatus {
  IDLE = 'idle',
  RUNNING = 'running',
  STOPPED = 'stopped',
  ERROR = 'error',
}

export enum UserRole {
  ADMIN = 'admin',
  OPERATOR = 'operator',
  READONLY = 'readonly',
}

export interface Scan {
  id: string;
  target: string;
  vectors: string[];
  status: ScanStatus;
  started_at: string;
  completed_at?: string;
  progress: number;
  findings_count: number;
}

export interface Finding {
  id: string;
  scan_id: string;
  severity: FindingSeverity;
  title: string;
  description: string;
  cwe_id?: string;
  cvss_score?: number;
  affected_url?: string;
  evidence: Record<string, any>;
  remediation?: string;
  discovered_at: string;
  submitted_to_hackerone: boolean;
  submission_id?: string;
}

export interface Agent {
  id: string;
  name: string;
  agent_type: string;
  status: AgentStatus;
  capabilities: string[];
  tasks_completed: number;
  tasks_failed: number;
  created_at: string;
  last_active?: string;
}

export interface TaskResult {
  task_id: string;
  agent_id: string;
  status: string;
  result?: Record<string, any>;
  error?: string;
  started_at: string;
  completed_at?: string;
  execution_time?: number;
}

export interface SystemMetrics {
  timestamp: string;
  cpu_percent: number;
  memory_percent: number;
  disk_percent: number;
  active_scans: number;
  active_agents: number;
  total_findings: number;
  uptime_seconds: number;
}

export interface RevenueReport {
  period: string;
  total_bounties: number;
  total_revenue: number;
  critical_findings: number;
  high_findings: number;
  medium_findings: number;
  low_findings: number;
  top_programs: Array<Record<string, any>>;
  revenue_by_severity: Record<string, number>;
}

export interface AgentPerformance {
  agent_id: string;
  agent_name: string;
  tasks_completed: number;
  tasks_failed: number;
  average_execution_time: number;
  success_rate: number;
  uptime_percent: number;
}

export interface Submission {
  submission_id: string;
  finding_id: string;
  report_id?: string;
  status: string;
  submitted_at: string;
}

export interface ScanRequest {
  target: string;
  vectors?: string[];
  scope?: Record<string, any>;
  priority?: number;
}

export interface AgentSpec {
  name: string;
  agent_type: string;
  capabilities?: string[];
  config?: Record<string, any>;
  max_concurrent_tasks?: number;
}

export interface TaskRequest {
  task_type: string;
  parameters?: Record<string, any>;
  timeout?: number;
  priority?: number;
}

export interface FindingFilters {
  scan_id?: string;
  severity?: FindingSeverity;
  submitted?: boolean;
  limit?: number;
  offset?: number;
}

export interface WebSocketMessage {
  type: string;
  data: Record<string, any>;
  timestamp: string;
}

export interface GlasseyeClientConfig {
  apiKey: string;
  baseUrl?: string;
}

export class GlasseyeClient {
  private apiKey: string;
  private baseUrl: string;
  private ws?: WebSocket;
  private wsCallbacks: Record<string, Array<(data: any) => void>> = {};

  constructor(config: GlasseyeClientConfig) {
    this.apiKey = config.apiKey;
    this.baseUrl = (config.baseUrl || 'http://localhost:8000').replace(/\/$/, '');
  }

  private async request<T>(
    method: string,
    endpoint: string,
    options?: {
      params?: Record<string, any>;
      body?: any;
    }
  ): Promise<T> {
    const url = new URL(`${this.baseUrl}${endpoint}`);

    if (options?.params) {
      Object.entries(options.params).forEach(([key, value]) => {
        if (value !== undefined && value !== null) {
          url.searchParams.append(key, String(value));
        }
      });
    }

    const headers: Record<string, string> = {
      'X-API-Key': this.apiKey,
      'Content-Type': 'application/json',
    };

    const response = await fetch(url.toString(), {
      method,
      headers,
      body: options?.body ? JSON.stringify(options.body) : undefined,
    });

    if (!response.ok) {
      const error = await response.json().catch(() => ({ message: response.statusText }));
      throw new Error(error.message || `Request failed with status ${response.status}`);
    }

    return response.json();
  }

  // Scan Operations

  async startScan(request: ScanRequest): Promise<Scan> {
    return this.request<Scan>('POST', '/api/v1/scans/start', { body: request });
  }

  async getScan(scanId: string): Promise<Scan> {
    return this.request<Scan>('GET', `/api/v1/scans/${scanId}`);
  }

  async getScanFindings(scanId: string): Promise<Finding[]> {
    return this.request<Finding[]>('GET', `/api/v1/scans/${scanId}/findings`);
  }

  async cancelScan(scanId: string): Promise<{ message: string; scan_id: string }> {
    return this.request('DELETE', `/api/v1/scans/${scanId}`);
  }

  async listScans(options?: { status?: ScanStatus; limit?: number }): Promise<Scan[]> {
    return this.request<Scan[]>('GET', '/api/v1/scans', { params: options });
  }

  // Agent Operations

  async createAgent(spec: AgentSpec): Promise<Agent> {
    return this.request<Agent>('POST', '/api/v1/agents/create', { body: spec });
  }

  async listAgents(options?: { status?: AgentStatus }): Promise<Agent[]> {
    return this.request<Agent[]>('GET', '/api/v1/agents', { params: options });
  }

  async getAgent(agentId: string): Promise<Agent> {
    return this.request<Agent>('GET', `/api/v1/agents/${agentId}`);
  }

  async executeAgent(agentId: string, task: TaskRequest): Promise<TaskResult> {
    return this.request<TaskResult>('POST', `/api/v1/agents/${agentId}/execute`, {
      body: task,
    });
  }

  async getAgentStatus(agentId: string): Promise<{
    agent: Agent;
    current_tasks: TaskResult[];
    completed_tasks: number;
    failed_tasks: number;
  }> {
    return this.request('GET', `/api/v1/agents/${agentId}/status`);
  }

  // Finding Operations

  async listFindings(filters?: FindingFilters): Promise<Finding[]> {
    return this.request<Finding[]>('GET', '/api/v1/findings', { params: filters });
  }

  async getFinding(findingId: string): Promise<Finding> {
    return this.request<Finding>('GET', `/api/v1/findings/${findingId}`);
  }

  async submitFinding(
    findingId: string,
    submission: {
      program_handle: string;
      title?: string;
      vulnerability_information?: string;
      severity_rating?: string;
      proof_of_concept?: string;
    }
  ): Promise<Submission> {
    return this.request<Submission>('POST', `/api/v1/findings/${findingId}/submit`, {
      body: { finding_id: findingId, ...submission },
    });
  }

  // Metrics Operations

  async getSystemMetrics(): Promise<SystemMetrics> {
    return this.request<SystemMetrics>('GET', '/api/v1/metrics/system');
  }

  async getRevenueReport(period: string = '30d'): Promise<RevenueReport> {
    return this.request<RevenueReport>('GET', '/api/v1/metrics/revenue', {
      params: { period },
    });
  }

  async getAgentMetrics(): Promise<AgentPerformance[]> {
    return this.request<AgentPerformance[]>('GET', '/api/v1/metrics/agents');
  }

  // WebSocket Operations

  connectWebSocket(): void {
    const wsUrl = this.baseUrl
      .replace('http://', 'ws://')
      .replace('https://', 'wss://');

    this.ws = new WebSocket(`${wsUrl}/ws`);

    this.ws.onopen = () => {
      console.log('WebSocket connection established');
    };

    this.ws.onmessage = (event) => {
      try {
        const message: WebSocketMessage = JSON.parse(event.data);
        const callbacks = this.wsCallbacks[message.type] || [];
        callbacks.forEach((callback) => callback(message.data));
      } catch (error) {
        console.error('Failed to parse WebSocket message:', error);
      }
    };

    this.ws.onerror = (error) => {
      console.error('WebSocket error:', error);
    };

    this.ws.onclose = () => {
      console.log('WebSocket connection closed');
    };
  }

  on(eventType: string, callback: (data: any) => void): void {
    if (!this.wsCallbacks[eventType]) {
      this.wsCallbacks[eventType] = [];
    }
    this.wsCallbacks[eventType].push(callback);
  }

  disconnectWebSocket(): void {
    if (this.ws) {
      this.ws.close();
      this.ws = undefined;
    }
  }

  // Scans namespace for grouped API
  scans = {
    start: (request: ScanRequest) => this.startScan(request),
    get: (scanId: string) => this.getScan(scanId),
    getFindings: (scanId: string) => this.getScanFindings(scanId),
    cancel: (scanId: string) => this.cancelScan(scanId),
    list: (options?: { status?: ScanStatus; limit?: number }) => this.listScans(options),
  };

  // Agents namespace
  agents = {
    create: (spec: AgentSpec) => this.createAgent(spec),
    list: (options?: { status?: AgentStatus }) => this.listAgents(options),
    get: (agentId: string) => this.getAgent(agentId),
    execute: (agentId: string, task: TaskRequest) => this.executeAgent(agentId, task),
    getStatus: (agentId: string) => this.getAgentStatus(agentId),
  };

  // Findings namespace
  findings = {
    list: (filters?: FindingFilters) => this.listFindings(filters),
    get: (findingId: string) => this.getFinding(findingId),
    submit: (
      findingId: string,
      submission: {
        program_handle: string;
        title?: string;
        vulnerability_information?: string;
        severity_rating?: string;
        proof_of_concept?: string;
      }
    ) => this.submitFinding(findingId, submission),
  };

  // Metrics namespace
  metrics = {
    system: () => this.getSystemMetrics(),
    revenue: (period: string = '30d') => this.getRevenueReport(period),
    agents: () => this.getAgentMetrics(),
  };
}

// Convenience function
export function connect(config: GlasseyeClientConfig): GlasseyeClient {
  return new GlasseyeClient(config);
}
