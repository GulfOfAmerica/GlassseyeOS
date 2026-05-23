"""API data models for Glasseye AI OS"""

from datetime import datetime
from typing import List, Optional, Dict, Any
from enum import Enum
from pydantic import BaseModel, Field


class ScanStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class FindingSeverity(str, Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"


class AgentStatus(str, Enum):
    IDLE = "idle"
    RUNNING = "running"
    STOPPED = "stopped"
    ERROR = "error"


class UserRole(str, Enum):
    ADMIN = "admin"
    OPERATOR = "operator"
    READONLY = "readonly"


# Scan Models
class ScanRequest(BaseModel):
    target: str = Field(..., description="Target URL or identifier")
    vectors: List[str] = Field(default=[], description="Attack vectors to test")
    scope: Optional[Dict[str, Any]] = Field(default=None, description="Scan scope configuration")
    priority: int = Field(default=5, ge=1, le=10, description="Scan priority (1-10)")


class ScanResponse(BaseModel):
    id: str
    target: str
    vectors: List[str]
    status: ScanStatus
    started_at: datetime
    completed_at: Optional[datetime] = None
    progress: float = Field(default=0.0, ge=0.0, le=100.0)
    findings_count: int = 0


class Finding(BaseModel):
    id: str
    scan_id: str
    severity: FindingSeverity
    title: str
    description: str
    cwe_id: Optional[str] = None
    cvss_score: Optional[float] = None
    affected_url: Optional[str] = None
    evidence: Dict[str, Any] = {}
    remediation: Optional[str] = None
    discovered_at: datetime
    submitted_to_hackerone: bool = False
    submission_id: Optional[str] = None


class FindingFilters(BaseModel):
    scan_id: Optional[str] = None
    severity: Optional[FindingSeverity] = None
    submitted: Optional[bool] = None
    limit: int = Field(default=100, ge=1, le=1000)
    offset: int = Field(default=0, ge=0)


# Agent Models
class AgentSpec(BaseModel):
    name: str
    agent_type: str
    capabilities: List[str] = []
    config: Dict[str, Any] = {}
    max_concurrent_tasks: int = Field(default=5, ge=1, le=50)


class Agent(BaseModel):
    id: str
    name: str
    agent_type: str
    status: AgentStatus
    capabilities: List[str]
    tasks_completed: int = 0
    tasks_failed: int = 0
    created_at: datetime
    last_active: Optional[datetime] = None


class TaskRequest(BaseModel):
    task_type: str
    parameters: Dict[str, Any] = {}
    timeout: Optional[int] = Field(default=300, ge=1, le=3600)
    priority: int = Field(default=5, ge=1, le=10)


class TaskResult(BaseModel):
    task_id: str
    agent_id: str
    status: str
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    started_at: datetime
    completed_at: Optional[datetime] = None
    execution_time: Optional[float] = None


# Metrics Models
class SystemMetrics(BaseModel):
    timestamp: datetime
    cpu_percent: float
    memory_percent: float
    disk_percent: float
    active_scans: int
    active_agents: int
    total_findings: int
    uptime_seconds: int


class RevenueReport(BaseModel):
    period: str
    total_bounties: int
    total_revenue: float
    critical_findings: int
    high_findings: int
    medium_findings: int
    low_findings: int
    top_programs: List[Dict[str, Any]] = []
    revenue_by_severity: Dict[str, float] = {}


class AgentPerformance(BaseModel):
    agent_id: str
    agent_name: str
    tasks_completed: int
    tasks_failed: int
    average_execution_time: float
    success_rate: float
    uptime_percent: float


# Auth Models
class TokenRequest(BaseModel):
    username: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    role: UserRole


class APIKey(BaseModel):
    key: str
    name: str
    role: UserRole
    created_at: datetime
    expires_at: Optional[datetime] = None
    last_used: Optional[datetime] = None
    is_active: bool = True


class CreateAPIKeyRequest(BaseModel):
    name: str
    role: UserRole
    expires_in_days: Optional[int] = None


# HackerOne Submission Models
class HackerOneSubmission(BaseModel):
    finding_id: str
    program_handle: str
    title: str
    vulnerability_information: str
    severity_rating: str
    proof_of_concept: Optional[str] = None


class SubmissionResponse(BaseModel):
    submission_id: str
    finding_id: str
    report_id: Optional[str] = None
    status: str
    submitted_at: datetime


# WebSocket Models
class WebSocketMessage(BaseModel):
    type: str
    data: Dict[str, Any]
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class ScanProgressUpdate(BaseModel):
    scan_id: str
    progress: float
    status: ScanStatus
    current_vector: Optional[str] = None
    findings_count: int


# Error Response
class ErrorResponse(BaseModel):
    error: str
    message: str
    details: Optional[Dict[str, Any]] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)
