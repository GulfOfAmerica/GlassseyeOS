"""Glasseye AI OS REST API Server"""

import asyncio
import uuid
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Depends, WebSocket, WebSocketDisconnect, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import uvicorn

from api.models import (
    ScanRequest, ScanResponse, ScanStatus, Finding, FindingFilters, FindingSeverity,
    AgentSpec, Agent, AgentStatus, TaskRequest, TaskResult,
    SystemMetrics, RevenueReport, AgentPerformance,
    TokenRequest, TokenResponse, CreateAPIKeyRequest, APIKey,
    HackerOneSubmission, SubmissionResponse,
    WebSocketMessage, ScanProgressUpdate, ErrorResponse,
    UserRole,
)
from api.auth import (
    verify_api_key, create_access_token, authenticate_user, check_role, rate_limit,
    create_api_key, API_KEYS,
)
from api.websocket import ConnectionManager


# In-memory storage (replace with database in production)
SCANS: Dict[str, ScanResponse] = {}
FINDINGS: Dict[str, Finding] = {}
AGENTS: Dict[str, Agent] = {}
TASKS: Dict[str, TaskResult] = {}


# WebSocket manager
ws_manager = ConnectionManager()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan"""
    # Startup
    print("🚀 Glasseye API Server starting...")
    
    # Initialize demo data
    _initialize_demo_data()
    
    yield
    
    # Shutdown
    print("👋 Glasseye API Server shutting down...")


app = FastAPI(
    title="Glasseye AI OS API",
    description="External API for Glasseye AI Operating System",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)


# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Exception handlers
@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc):
    return JSONResponse(
        status_code=exc.status_code,
        content=ErrorResponse(
            error=exc.__class__.__name__,
            message=exc.detail,
        ).model_dump(mode="json"),
    )


@app.exception_handler(Exception)
async def general_exception_handler(request, exc):
    return JSONResponse(
        status_code=500,
        content=ErrorResponse(
            error=exc.__class__.__name__,
            message="Internal server error",
            details={"trace": str(exc)},
        ).model_dump(mode="json"),
    )


# ============================================================================
# SCAN ENDPOINTS
# ============================================================================

@app.post("/api/v1/scans/start", response_model=ScanResponse, tags=["Scans"])
async def start_scan(
    request: ScanRequest,
    api_key: APIKey = Depends(check_role(UserRole.OPERATOR))
):
    """Start a new vulnerability scan"""
    scan_id = str(uuid.uuid4())
    
    scan = ScanResponse(
        id=scan_id,
        target=request.target,
        vectors=request.vectors,
        status=ScanStatus.PENDING,
        started_at=datetime.utcnow(),
        progress=0.0,
        findings_count=0,
    )
    
    SCANS[scan_id] = scan
    
    # Start scan in background
    asyncio.create_task(_run_scan(scan_id))
    
    # Notify via WebSocket
    await ws_manager.broadcast(WebSocketMessage(
        type="scan_started",
        data={"scan_id": scan_id, "target": request.target}
    ).model_dump(mode="json"))
    
    return scan


@app.get("/api/v1/scans/{scan_id}", response_model=ScanResponse, tags=["Scans"])
async def get_scan(
    scan_id: str,
    api_key: APIKey = Depends(verify_api_key)
):
    """Get scan status and details"""
    if scan_id not in SCANS:
        raise HTTPException(status_code=404, detail="Scan not found")
    
    return SCANS[scan_id]


@app.get("/api/v1/scans/{scan_id}/findings", response_model=List[Finding], tags=["Scans"])
async def get_scan_findings(
    scan_id: str,
    api_key: APIKey = Depends(verify_api_key)
):
    """Get findings for a specific scan"""
    if scan_id not in SCANS:
        raise HTTPException(status_code=404, detail="Scan not found")
    
    return [f for f in FINDINGS.values() if f.scan_id == scan_id]


@app.delete("/api/v1/scans/{scan_id}", tags=["Scans"])
async def cancel_scan(
    scan_id: str,
    api_key: APIKey = Depends(check_role(UserRole.OPERATOR))
):
    """Cancel a running scan"""
    if scan_id not in SCANS:
        raise HTTPException(status_code=404, detail="Scan not found")
    
    scan = SCANS[scan_id]
    
    if scan.status not in [ScanStatus.PENDING, ScanStatus.RUNNING]:
        raise HTTPException(status_code=400, detail="Scan cannot be cancelled")
    
    scan.status = ScanStatus.CANCELLED
    scan.completed_at = datetime.utcnow()
    
    await ws_manager.broadcast(WebSocketMessage(
        type="scan_cancelled",
        data={"scan_id": scan_id}
    ).model_dump(mode="json"))
    
    return {"message": "Scan cancelled", "scan_id": scan_id}


@app.get("/api/v1/scans", response_model=List[ScanResponse], tags=["Scans"])
async def list_scans(
    status: Optional[ScanStatus] = None,
    limit: int = Query(default=100, ge=1, le=1000),
    api_key: APIKey = Depends(verify_api_key)
):
    """List all scans with optional filtering"""
    scans = list(SCANS.values())
    
    if status:
        scans = [s for s in scans if s.status == status]
    
    # Sort by started_at desc
    scans.sort(key=lambda s: s.started_at, reverse=True)
    
    return scans[:limit]


# ============================================================================
# AGENT ENDPOINTS
# ============================================================================

@app.post("/api/v1/agents/create", response_model=Agent, tags=["Agents"])
async def create_agent(
    spec: AgentSpec,
    api_key: APIKey = Depends(check_role(UserRole.OPERATOR))
):
    """Create a new agent"""
    agent_id = str(uuid.uuid4())
    
    agent = Agent(
        id=agent_id,
        name=spec.name,
        agent_type=spec.agent_type,
        status=AgentStatus.IDLE,
        capabilities=spec.capabilities,
        created_at=datetime.utcnow(),
    )
    
    AGENTS[agent_id] = agent
    
    await ws_manager.broadcast(WebSocketMessage(
        type="agent_created",
        data={"agent_id": agent_id, "name": spec.name}
    ).model_dump(mode="json"))
    
    return agent


@app.get("/api/v1/agents", response_model=List[Agent], tags=["Agents"])
async def list_agents(
    status: Optional[AgentStatus] = None,
    api_key: APIKey = Depends(verify_api_key)
):
    """List all agents"""
    agents = list(AGENTS.values())
    
    if status:
        agents = [a for a in agents if a.status == status]
    
    return agents


@app.get("/api/v1/agents/{agent_id}", response_model=Agent, tags=["Agents"])
async def get_agent(
    agent_id: str,
    api_key: APIKey = Depends(verify_api_key)
):
    """Get agent details"""
    if agent_id not in AGENTS:
        raise HTTPException(status_code=404, detail="Agent not found")
    
    return AGENTS[agent_id]


@app.post("/api/v1/agents/{agent_id}/execute", response_model=TaskResult, tags=["Agents"])
async def execute_agent_task(
    agent_id: str,
    task: TaskRequest,
    api_key: APIKey = Depends(check_role(UserRole.OPERATOR))
):
    """Execute a task with an agent"""
    if agent_id not in AGENTS:
        raise HTTPException(status_code=404, detail="Agent not found")
    
    agent = AGENTS[agent_id]
    
    if agent.status == AgentStatus.STOPPED:
        raise HTTPException(status_code=400, detail="Agent is stopped")
    
    task_id = str(uuid.uuid4())
    
    result = TaskResult(
        task_id=task_id,
        agent_id=agent_id,
        status="running",
        started_at=datetime.utcnow(),
    )
    
    TASKS[task_id] = result
    
    # Execute task in background
    asyncio.create_task(_execute_task(agent_id, task_id, task))
    
    return result


@app.get("/api/v1/agents/{agent_id}/status", response_model=Dict[str, Any], tags=["Agents"])
async def get_agent_status(
    agent_id: str,
    api_key: APIKey = Depends(verify_api_key)
):
    """Get detailed agent status"""
    if agent_id not in AGENTS:
        raise HTTPException(status_code=404, detail="Agent not found")
    
    agent = AGENTS[agent_id]
    agent_tasks = [t for t in TASKS.values() if t.agent_id == agent_id]
    
    return {
        "agent": agent,
        "current_tasks": [t for t in agent_tasks if t.status == "running"],
        "completed_tasks": len([t for t in agent_tasks if t.status == "completed"]),
        "failed_tasks": len([t for t in agent_tasks if t.status == "failed"]),
    }


# ============================================================================
# FINDINGS ENDPOINTS
# ============================================================================

@app.get("/api/v1/findings", response_model=List[Finding], tags=["Findings"])
async def list_findings(
    scan_id: Optional[str] = None,
    severity: Optional[FindingSeverity] = None,
    submitted: Optional[bool] = None,
    limit: int = Query(default=100, ge=1, le=1000),
    offset: int = Query(default=0, ge=0),
    api_key: APIKey = Depends(verify_api_key)
):
    """List findings with filtering"""
    findings = list(FINDINGS.values())
    
    if scan_id:
        findings = [f for f in findings if f.scan_id == scan_id]
    
    if severity:
        findings = [f for f in findings if f.severity == severity]
    
    if submitted is not None:
        findings = [f for f in findings if f.submitted_to_hackerone == submitted]
    
    # Sort by severity and discovered_at
    severity_order = {
        FindingSeverity.CRITICAL: 0,
        FindingSeverity.HIGH: 1,
        FindingSeverity.MEDIUM: 2,
        FindingSeverity.LOW: 3,
        FindingSeverity.INFO: 4,
    }
    findings.sort(key=lambda f: (severity_order[f.severity], f.discovered_at), reverse=True)
    
    return findings[offset:offset + limit]


@app.get("/api/v1/findings/{finding_id}", response_model=Finding, tags=["Findings"])
async def get_finding(
    finding_id: str,
    api_key: APIKey = Depends(verify_api_key)
):
    """Get finding details"""
    if finding_id not in FINDINGS:
        raise HTTPException(status_code=404, detail="Finding not found")
    
    return FINDINGS[finding_id]


@app.post("/api/v1/findings/{finding_id}/submit", response_model=SubmissionResponse, tags=["Findings"])
async def submit_to_hackerone(
    finding_id: str,
    submission: HackerOneSubmission,
    api_key: APIKey = Depends(check_role(UserRole.OPERATOR))
):
    """Submit finding to HackerOne"""
    if finding_id not in FINDINGS:
        raise HTTPException(status_code=404, detail="Finding not found")
    
    finding = FINDINGS[finding_id]
    
    if finding.submitted_to_hackerone:
        raise HTTPException(status_code=400, detail="Finding already submitted")
    
    # Simulate HackerOne submission
    submission_id = str(uuid.uuid4())
    
    finding.submitted_to_hackerone = True
    finding.submission_id = submission_id
    
    response = SubmissionResponse(
        submission_id=submission_id,
        finding_id=finding_id,
        report_id=f"h1_{uuid.uuid4().hex[:8]}",
        status="submitted",
        submitted_at=datetime.utcnow(),
    )
    
    await ws_manager.broadcast(WebSocketMessage(
        type="finding_submitted",
        data={"finding_id": finding_id, "submission_id": submission_id}
    ).model_dump(mode="json"))
    
    return response


# ============================================================================
# METRICS ENDPOINTS
# ============================================================================

@app.get("/api/v1/metrics/system", response_model=SystemMetrics, tags=["Metrics"])
async def get_system_metrics(
    api_key: APIKey = Depends(verify_api_key)
):
    """Get system health metrics"""
    import psutil
    
    active_scans = len([s for s in SCANS.values() if s.status in [ScanStatus.PENDING, ScanStatus.RUNNING]])
    active_agents = len([a for a in AGENTS.values() if a.status == AgentStatus.RUNNING])
    
    return SystemMetrics(
        timestamp=datetime.utcnow(),
        cpu_percent=psutil.cpu_percent(interval=0.1),
        memory_percent=psutil.virtual_memory().percent,
        disk_percent=psutil.disk_usage('/').percent,
        active_scans=active_scans,
        active_agents=active_agents,
        total_findings=len(FINDINGS),
        uptime_seconds=int((datetime.utcnow() - datetime(2024, 1, 1)).total_seconds()),
    )


@app.get("/api/v1/metrics/revenue", response_model=RevenueReport, tags=["Metrics"])
async def get_revenue_report(
    period: str = Query(default="30d", regex="^[0-9]+[dwmy]$"),
    api_key: APIKey = Depends(verify_api_key)
):
    """Get revenue report for specified period"""
    # Calculate revenue from findings
    severity_bounties = {
        FindingSeverity.CRITICAL: 5000,
        FindingSeverity.HIGH: 2500,
        FindingSeverity.MEDIUM: 1000,
        FindingSeverity.LOW: 500,
        FindingSeverity.INFO: 100,
    }
    
    findings_by_severity = {severity: 0 for severity in FindingSeverity}
    total_revenue = 0.0
    
    for finding in FINDINGS.values():
        if finding.submitted_to_hackerone:
            findings_by_severity[finding.severity] += 1
            total_revenue += severity_bounties[finding.severity]
    
    return RevenueReport(
        period=period,
        total_bounties=sum(findings_by_severity.values()),
        total_revenue=total_revenue,
        critical_findings=findings_by_severity[FindingSeverity.CRITICAL],
        high_findings=findings_by_severity[FindingSeverity.HIGH],
        medium_findings=findings_by_severity[FindingSeverity.MEDIUM],
        low_findings=findings_by_severity[FindingSeverity.LOW],
        revenue_by_severity={
            severity.value: findings_by_severity[severity] * severity_bounties[severity]
            for severity in FindingSeverity
        },
    )


@app.get("/api/v1/metrics/agents", response_model=List[AgentPerformance], tags=["Metrics"])
async def get_agent_metrics(
    api_key: APIKey = Depends(verify_api_key)
):
    """Get agent performance metrics"""
    performance = []
    
    for agent in AGENTS.values():
        agent_tasks = [t for t in TASKS.values() if t.agent_id == agent.id]
        completed = [t for t in agent_tasks if t.status == "completed"]
        
        avg_exec_time = 0.0
        if completed:
            exec_times = [t.execution_time for t in completed if t.execution_time]
            avg_exec_time = sum(exec_times) / len(exec_times) if exec_times else 0.0
        
        success_rate = 0.0
        if agent_tasks:
            success_rate = len(completed) / len(agent_tasks) * 100
        
        performance.append(AgentPerformance(
            agent_id=agent.id,
            agent_name=agent.name,
            tasks_completed=agent.tasks_completed,
            tasks_failed=agent.tasks_failed,
            average_execution_time=avg_exec_time,
            success_rate=success_rate,
            uptime_percent=95.0,  # Mock data
        ))
    
    return performance


# ============================================================================
# AUTH ENDPOINTS
# ============================================================================

@app.post("/api/v1/auth/token", response_model=TokenResponse, tags=["Auth"])
async def login(request: TokenRequest):
    """Get JWT access token"""
    user = authenticate_user(request.username, request.password)
    
    if not user:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    access_token = create_access_token(
        data={"sub": user["username"], "role": user["role"].value}
    )
    
    return TokenResponse(
        access_token=access_token,
        token_type="bearer",
        expires_in=3600,
        role=user["role"],
    )


@app.post("/api/v1/auth/api-key", response_model=APIKey, tags=["Auth"])
async def create_new_api_key(
    request: CreateAPIKeyRequest,
    api_key: APIKey = Depends(check_role(UserRole.ADMIN))
):
    """Create a new API key"""
    new_key = create_api_key(
        name=request.name,
        role=request.role,
        expires_in_days=request.expires_in_days,
    )
    
    return new_key


@app.delete("/api/v1/auth/api-key/{key_id}", tags=["Auth"])
async def revoke_api_key(
    key_id: str,
    api_key: APIKey = Depends(check_role(UserRole.ADMIN))
):
    """Revoke an API key"""
    for key, key_obj in API_KEYS.items():
        if key == key_id or key_obj.name == key_id:
            key_obj.is_active = False
            return {"message": "API key revoked", "key_id": key_id}
    
    raise HTTPException(status_code=404, detail="API key not found")


@app.get("/api/v1/auth/api-keys", response_model=List[APIKey], tags=["Auth"])
async def list_api_keys(
    api_key: APIKey = Depends(check_role(UserRole.ADMIN))
):
    """List all API keys"""
    return list(API_KEYS.values())


# ============================================================================
# WEBSOCKET ENDPOINT
# ============================================================================

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket endpoint for real-time updates"""
    await ws_manager.connect(websocket)
    
    try:
        while True:
            data = await websocket.receive_text()
            # Echo for keep-alive
            await websocket.send_json({"type": "pong", "data": {}})
    except WebSocketDisconnect:
        ws_manager.disconnect(websocket)


# ============================================================================
# HEALTH CHECK
# ============================================================================

@app.get("/health", tags=["System"])
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "version": "1.0.0",
    }


@app.get("/", tags=["System"])
async def root():
    """API root"""
    return {
        "name": "Glasseye AI OS API",
        "version": "1.0.0",
        "docs": "/docs",
        "redoc": "/redoc",
    }


# ============================================================================
# BACKGROUND TASKS
# ============================================================================

async def _run_scan(scan_id: str):
    """Simulate running a scan"""
    scan = SCANS[scan_id]
    scan.status = ScanStatus.RUNNING
    
    # Simulate scan progress
    for i in range(1, 11):
        await asyncio.sleep(1)
        scan.progress = i * 10.0
        
        # Broadcast progress
        await ws_manager.broadcast(WebSocketMessage(
            type="scan_progress",
            data=ScanProgressUpdate(
                scan_id=scan_id,
                progress=scan.progress,
                status=scan.status,
                findings_count=scan.findings_count,
            ).model_dump(mode="json")
        ).model_dump(mode="json"))
        
        # Simulate finding discovery
        if i % 3 == 0:
            finding_id = str(uuid.uuid4())
            finding = Finding(
                id=finding_id,
                scan_id=scan_id,
                severity=FindingSeverity.HIGH,
                title=f"SQL Injection in {scan.target}",
                description="SQL injection vulnerability detected",
                cwe_id="CWE-89",
                cvss_score=8.5,
                affected_url=scan.target,
                evidence={"payload": "' OR '1'='1", "response": "200 OK"},
                remediation="Use parameterized queries",
                discovered_at=datetime.utcnow(),
            )
            FINDINGS[finding_id] = finding
            scan.findings_count += 1
            
            await ws_manager.broadcast(WebSocketMessage(
                type="finding_discovered",
                data=finding.model_dump(mode="json")
            ).model_dump(mode="json"))
    
    scan.status = ScanStatus.COMPLETED
    scan.completed_at = datetime.utcnow()
    scan.progress = 100.0
    
    await ws_manager.broadcast(WebSocketMessage(
        type="scan_completed",
        data={"scan_id": scan_id, "findings_count": scan.findings_count}
    ).model_dump(mode="json"))


async def _execute_task(agent_id: str, task_id: str, task: TaskRequest):
    """Execute agent task"""
    agent = AGENTS[agent_id]
    result = TASKS[task_id]
    
    agent.status = AgentStatus.RUNNING
    agent.last_active = datetime.utcnow()
    
    try:
        # Simulate task execution
        await asyncio.sleep(2)
        
        result.status = "completed"
        result.result = {"output": f"Task {task.task_type} completed successfully"}
        result.completed_at = datetime.utcnow()
        result.execution_time = (result.completed_at - result.started_at).total_seconds()
        
        agent.tasks_completed += 1
        agent.status = AgentStatus.IDLE
        
    except Exception as e:
        result.status = "failed"
        result.error = str(e)
        result.completed_at = datetime.utcnow()
        
        agent.tasks_failed += 1
        agent.status = AgentStatus.ERROR


def _initialize_demo_data():
    """Initialize demo data"""
    # Create demo agent
    agent_id = str(uuid.uuid4())
    AGENTS[agent_id] = Agent(
        id=agent_id,
        name="Demo Scanner",
        agent_type="security_scanner",
        status=AgentStatus.IDLE,
        capabilities=["sql_injection", "xss", "idor"],
        tasks_completed=42,
        tasks_failed=3,
        created_at=datetime.utcnow() - timedelta(days=7),
        last_active=datetime.utcnow(),
    )


if __name__ == "__main__":
    uvicorn.run(
        "server:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info",
    )
