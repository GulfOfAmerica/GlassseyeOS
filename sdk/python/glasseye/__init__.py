"""Glasseye AI OS Python SDK"""

import requests
import websocket
import json
import threading
from typing import List, Optional, Dict, Any, Callable
from datetime import datetime
from enum import Enum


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


class Scan:
    """Scan object"""
    
    def __init__(self, data: dict):
        self.id: str = data["id"]
        self.target: str = data["target"]
        self.vectors: List[str] = data["vectors"]
        self.status: ScanStatus = ScanStatus(data["status"])
        self.started_at: datetime = datetime.fromisoformat(data["started_at"].replace("Z", "+00:00"))
        self.completed_at: Optional[datetime] = None
        if data.get("completed_at"):
            self.completed_at = datetime.fromisoformat(data["completed_at"].replace("Z", "+00:00"))
        self.progress: float = data.get("progress", 0.0)
        self.findings_count: int = data.get("findings_count", 0)
    
    def __repr__(self):
        return f"<Scan id={self.id} target={self.target} status={self.status.value}>"


class Finding:
    """Finding object"""
    
    def __init__(self, data: dict):
        self.id: str = data["id"]
        self.scan_id: str = data["scan_id"]
        self.severity: FindingSeverity = FindingSeverity(data["severity"])
        self.title: str = data["title"]
        self.description: str = data["description"]
        self.cwe_id: Optional[str] = data.get("cwe_id")
        self.cvss_score: Optional[float] = data.get("cvss_score")
        self.affected_url: Optional[str] = data.get("affected_url")
        self.evidence: Dict[str, Any] = data.get("evidence", {})
        self.remediation: Optional[str] = data.get("remediation")
        self.discovered_at: datetime = datetime.fromisoformat(data["discovered_at"].replace("Z", "+00:00"))
        self.submitted_to_hackerone: bool = data.get("submitted_to_hackerone", False)
        self.submission_id: Optional[str] = data.get("submission_id")
    
    def __repr__(self):
        return f"<Finding id={self.id} severity={self.severity.value} title={self.title}>"


class Agent:
    """Agent object"""
    
    def __init__(self, data: dict):
        self.id: str = data["id"]
        self.name: str = data["name"]
        self.agent_type: str = data["agent_type"]
        self.status: AgentStatus = AgentStatus(data["status"])
        self.capabilities: List[str] = data["capabilities"]
        self.tasks_completed: int = data.get("tasks_completed", 0)
        self.tasks_failed: int = data.get("tasks_failed", 0)
        self.created_at: datetime = datetime.fromisoformat(data["created_at"].replace("Z", "+00:00"))
        self.last_active: Optional[datetime] = None
        if data.get("last_active"):
            self.last_active = datetime.fromisoformat(data["last_active"].replace("Z", "+00:00"))
    
    def __repr__(self):
        return f"<Agent id={self.id} name={self.name} status={self.status.value}>"


class TaskResult:
    """Task result object"""
    
    def __init__(self, data: dict):
        self.task_id: str = data["task_id"]
        self.agent_id: str = data["agent_id"]
        self.status: str = data["status"]
        self.result: Optional[Dict[str, Any]] = data.get("result")
        self.error: Optional[str] = data.get("error")
        self.started_at: datetime = datetime.fromisoformat(data["started_at"].replace("Z", "+00:00"))
        self.completed_at: Optional[datetime] = None
        if data.get("completed_at"):
            self.completed_at = datetime.fromisoformat(data["completed_at"].replace("Z", "+00:00"))
        self.execution_time: Optional[float] = data.get("execution_time")
    
    def __repr__(self):
        return f"<TaskResult task_id={self.task_id} status={self.status}>"


class SystemMetrics:
    """System metrics object"""
    
    def __init__(self, data: dict):
        self.timestamp: datetime = datetime.fromisoformat(data["timestamp"].replace("Z", "+00:00"))
        self.cpu_percent: float = data["cpu_percent"]
        self.memory_percent: float = data["memory_percent"]
        self.disk_percent: float = data["disk_percent"]
        self.active_scans: int = data["active_scans"]
        self.active_agents: int = data["active_agents"]
        self.total_findings: int = data["total_findings"]
        self.uptime_seconds: int = data["uptime_seconds"]
    
    def __repr__(self):
        return f"<SystemMetrics cpu={self.cpu_percent}% mem={self.memory_percent}%>"


class RevenueReport:
    """Revenue report object"""
    
    def __init__(self, data: dict):
        self.period: str = data["period"]
        self.total_bounties: int = data["total_bounties"]
        self.total_revenue: float = data["total_revenue"]
        self.critical_findings: int = data["critical_findings"]
        self.high_findings: int = data["high_findings"]
        self.medium_findings: int = data["medium_findings"]
        self.low_findings: int = data["low_findings"]
        self.top_programs: List[Dict[str, Any]] = data.get("top_programs", [])
        self.revenue_by_severity: Dict[str, float] = data.get("revenue_by_severity", {})
    
    def __repr__(self):
        return f"<RevenueReport period={self.period} revenue=${self.total_revenue}>"


class Submission:
    """HackerOne submission object"""
    
    def __init__(self, data: dict):
        self.submission_id: str = data["submission_id"]
        self.finding_id: str = data["finding_id"]
        self.report_id: Optional[str] = data.get("report_id")
        self.status: str = data["status"]
        self.submitted_at: datetime = datetime.fromisoformat(data["submitted_at"].replace("Z", "+00:00"))
    
    def __repr__(self):
        return f"<Submission id={self.submission_id} status={self.status}>"


class GlasseyeClient:
    """Glasseye AI OS API Client"""
    
    def __init__(self, api_key: str, base_url: str = "http://localhost:8000"):
        """Initialize Glasseye client
        
        Args:
            api_key: API key for authentication
            base_url: Base URL of the API server
        """
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.session = requests.Session()
        self.session.headers.update({"X-API-Key": api_key})
        
        self._ws = None
        self._ws_thread = None
        self._ws_callbacks = {}
    
    def _request(self, method: str, endpoint: str, **kwargs) -> dict:
        """Make HTTP request"""
        url = f"{self.base_url}{endpoint}"
        response = self.session.request(method, url, **kwargs)
        response.raise_for_status()
        return response.json()
    
    # Scan Operations
    
    def start_scan(self, target: str, vectors: List[str] = None, **kwargs) -> Scan:
        """Start a new vulnerability scan
        
        Args:
            target: Target URL or identifier
            vectors: List of attack vectors to test
            **kwargs: Additional scan parameters
        
        Returns:
            Scan object
        """
        data = {
            "target": target,
            "vectors": vectors or [],
            **kwargs
        }
        result = self._request("POST", "/api/v1/scans/start", json=data)
        return Scan(result)
    
    def get_scan(self, scan_id: str) -> Scan:
        """Get scan details
        
        Args:
            scan_id: Scan ID
        
        Returns:
            Scan object
        """
        result = self._request("GET", f"/api/v1/scans/{scan_id}")
        return Scan(result)
    
    def get_scan_findings(self, scan_id: str) -> List[Finding]:
        """Get findings for a scan
        
        Args:
            scan_id: Scan ID
        
        Returns:
            List of Finding objects
        """
        result = self._request("GET", f"/api/v1/scans/{scan_id}/findings")
        return [Finding(f) for f in result]
    
    def cancel_scan(self, scan_id: str) -> bool:
        """Cancel a running scan
        
        Args:
            scan_id: Scan ID
        
        Returns:
            True if cancelled successfully
        """
        self._request("DELETE", f"/api/v1/scans/{scan_id}")
        return True
    
    def list_scans(self, status: Optional[str] = None, limit: int = 100) -> List[Scan]:
        """List all scans
        
        Args:
            status: Filter by status
            limit: Maximum number of results
        
        Returns:
            List of Scan objects
        """
        params = {"limit": limit}
        if status:
            params["status"] = status
        
        result = self._request("GET", "/api/v1/scans", params=params)
        return [Scan(s) for s in result]
    
    # Agent Operations
    
    def create_agent(self, name: str, agent_type: str, capabilities: List[str] = None, **kwargs) -> Agent:
        """Create a new agent
        
        Args:
            name: Agent name
            agent_type: Type of agent
            capabilities: List of agent capabilities
            **kwargs: Additional agent configuration
        
        Returns:
            Agent object
        """
        data = {
            "name": name,
            "agent_type": agent_type,
            "capabilities": capabilities or [],
            "config": kwargs
        }
        result = self._request("POST", "/api/v1/agents/create", json=data)
        return Agent(result)
    
    def list_agents(self, status: Optional[str] = None) -> List[Agent]:
        """List all agents
        
        Args:
            status: Filter by status
        
        Returns:
            List of Agent objects
        """
        params = {}
        if status:
            params["status"] = status
        
        result = self._request("GET", "/api/v1/agents", params=params)
        return [Agent(a) for a in result]
    
    def get_agent(self, agent_id: str) -> Agent:
        """Get agent details
        
        Args:
            agent_id: Agent ID
        
        Returns:
            Agent object
        """
        result = self._request("GET", f"/api/v1/agents/{agent_id}")
        return Agent(result)
    
    def execute_agent(self, agent_id: str, task_type: str, parameters: Dict[str, Any] = None, **kwargs) -> TaskResult:
        """Execute a task with an agent
        
        Args:
            agent_id: Agent ID
            task_type: Type of task to execute
            parameters: Task parameters
            **kwargs: Additional task configuration
        
        Returns:
            TaskResult object
        """
        data = {
            "task_type": task_type,
            "parameters": parameters or {},
            **kwargs
        }
        result = self._request("POST", f"/api/v1/agents/{agent_id}/execute", json=data)
        return TaskResult(result)
    
    def get_agent_status(self, agent_id: str) -> Dict[str, Any]:
        """Get detailed agent status
        
        Args:
            agent_id: Agent ID
        
        Returns:
            Agent status dictionary
        """
        return self._request("GET", f"/api/v1/agents/{agent_id}/status")
    
    # Finding Operations
    
    def list_findings(self, scan_id: Optional[str] = None, severity: Optional[str] = None,
                     submitted: Optional[bool] = None, limit: int = 100, offset: int = 0) -> List[Finding]:
        """List findings with filtering
        
        Args:
            scan_id: Filter by scan ID
            severity: Filter by severity
            submitted: Filter by submission status
            limit: Maximum number of results
            offset: Offset for pagination
        
        Returns:
            List of Finding objects
        """
        params = {"limit": limit, "offset": offset}
        if scan_id:
            params["scan_id"] = scan_id
        if severity:
            params["severity"] = severity
        if submitted is not None:
            params["submitted"] = submitted
        
        result = self._request("GET", "/api/v1/findings", params=params)
        return [Finding(f) for f in result]
    
    def get_finding(self, finding_id: str) -> Finding:
        """Get finding details
        
        Args:
            finding_id: Finding ID
        
        Returns:
            Finding object
        """
        result = self._request("GET", f"/api/v1/findings/{finding_id}")
        return Finding(result)
    
    def submit_finding(self, finding_id: str, program_handle: str, **kwargs) -> Submission:
        """Submit finding to HackerOne
        
        Args:
            finding_id: Finding ID
            program_handle: HackerOne program handle
            **kwargs: Additional submission parameters
        
        Returns:
            Submission object
        """
        # Get finding details
        finding = self.get_finding(finding_id)
        
        data = {
            "finding_id": finding_id,
            "program_handle": program_handle,
            "title": finding.title,
            "vulnerability_information": finding.description,
            "severity_rating": finding.severity.value,
            **kwargs
        }
        
        result = self._request("POST", f"/api/v1/findings/{finding_id}/submit", json=data)
        return Submission(result)
    
    # Metrics Operations
    
    def get_system_metrics(self) -> SystemMetrics:
        """Get system health metrics
        
        Returns:
            SystemMetrics object
        """
        result = self._request("GET", "/api/v1/metrics/system")
        return SystemMetrics(result)
    
    def get_revenue_report(self, period: str = "30d") -> RevenueReport:
        """Get revenue report
        
        Args:
            period: Time period (e.g., "7d", "30d", "90d")
        
        Returns:
            RevenueReport object
        """
        result = self._request("GET", "/api/v1/metrics/revenue", params={"period": period})
        return RevenueReport(result)
    
    def get_agent_metrics(self) -> List[Dict[str, Any]]:
        """Get agent performance metrics
        
        Returns:
            List of agent performance dictionaries
        """
        return self._request("GET", "/api/v1/metrics/agents")
    
    # WebSocket Operations
    
    def connect_websocket(self):
        """Connect to WebSocket for real-time updates"""
        ws_url = self.base_url.replace("http://", "ws://").replace("https://", "wss://")
        
        def on_message(ws, message):
            data = json.loads(message)
            msg_type = data.get("type")
            
            if msg_type in self._ws_callbacks:
                for callback in self._ws_callbacks[msg_type]:
                    callback(data.get("data", {}))
        
        def on_error(ws, error):
            print(f"WebSocket error: {error}")
        
        def on_close(ws, close_status_code, close_msg):
            print("WebSocket connection closed")
        
        def on_open(ws):
            print("WebSocket connection established")
        
        self._ws = websocket.WebSocketApp(
            f"{ws_url}/ws",
            on_message=on_message,
            on_error=on_error,
            on_close=on_close,
            on_open=on_open,
        )
        
        self._ws_thread = threading.Thread(target=self._ws.run_forever)
        self._ws_thread.daemon = True
        self._ws_thread.start()
    
    def on(self, event_type: str, callback: Callable):
        """Register callback for WebSocket event
        
        Args:
            event_type: Type of event (scan_started, scan_progress, finding_discovered, etc.)
            callback: Callback function to call when event occurs
        """
        if event_type not in self._ws_callbacks:
            self._ws_callbacks[event_type] = []
        self._ws_callbacks[event_type].append(callback)
    
    def disconnect_websocket(self):
        """Disconnect WebSocket"""
        if self._ws:
            self._ws.close()
    
    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.disconnect_websocket()


# Convenience functions

def connect(api_key: str, base_url: str = "http://localhost:8000") -> GlasseyeClient:
    """Create a Glasseye client
    
    Args:
        api_key: API key for authentication
        base_url: Base URL of the API server
    
    Returns:
        GlasseyeClient instance
    """
    return GlasseyeClient(api_key, base_url)
