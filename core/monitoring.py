"""
Comprehensive Real-Time Monitoring & Analytics System for Glasseye AI OS

This module provides:
- System health monitoring (CPU, memory, disk, network)
- Agent status tracking and lifecycle monitoring
- Bug bounty metrics (findings, submissions, revenue)
- Performance analytics and resource utilization
- Alert system with configurable thresholds
- Integration with Prometheus and Grafana
"""

import asyncio
import psutil
import time
import json
from typing import Dict, Any, Optional, List, Set
from datetime import datetime, timedelta
from enum import Enum
from dataclasses import dataclass, field, asdict
from collections import defaultdict, deque
import redis.asyncio as redis
from prometheus_client import Counter, Gauge, Histogram, Summary, CollectorRegistry


class AlertSeverity(str, Enum):
    """Alert severity levels"""
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


class AgentStatus(str, Enum):
    """Agent status enumeration"""
    RUNNING = "running"
    IDLE = "idle"
    CRASHED = "crashed"
    MAINTENANCE = "maintenance"
    STOPPED = "stopped"


class FindingSeverity(str, Enum):
    """Bug bounty finding severity"""
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"


class SubmissionStatus(str, Enum):
    """Vulnerability submission status"""
    PENDING = "pending"
    TRIAGED = "triaged"
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    DUPLICATE = "duplicate"


@dataclass
class SystemMetrics:
    """System-level metrics"""
    timestamp: datetime = field(default_factory=datetime.utcnow)
    cpu_usage_percent: float = 0.0
    cpu_count: int = 0
    memory_usage_percent: float = 0.0
    memory_total_gb: float = 0.0
    memory_available_gb: float = 0.0
    disk_usage_percent: float = 0.0
    disk_total_gb: float = 0.0
    disk_free_gb: float = 0.0
    network_bytes_sent: int = 0
    network_bytes_recv: int = 0
    python_processes: int = 0
    total_processes: int = 0


@dataclass
class AgentMetrics:
    """Individual agent metrics"""
    agent_id: str
    agent_name: str
    status: AgentStatus
    uptime_seconds: float = 0.0
    tasks_completed: int = 0
    tasks_failed: int = 0
    findings_discovered: int = 0
    cpu_usage_percent: float = 0.0
    memory_usage_mb: float = 0.0
    last_activity: Optional[datetime] = None
    error_count: int = 0


@dataclass
class BountyMetrics:
    """Bug bounty metrics"""
    total_findings: int = 0
    findings_by_severity: Dict[str, int] = field(default_factory=lambda: {
        "critical": 0, "high": 0, "medium": 0, "low": 0, "info": 0
    })
    submissions_pending: int = 0
    submissions_triaged: int = 0
    submissions_accepted: int = 0
    submissions_rejected: int = 0
    submissions_duplicate: int = 0
    total_revenue: float = 0.0
    revenue_by_month: Dict[str, float] = field(default_factory=dict)
    revenue_by_target: Dict[str, float] = field(default_factory=dict)
    revenue_by_agent: Dict[str, float] = field(default_factory=dict)
    acceptance_rate: float = 0.0
    avg_time_to_discovery_hours: float = 0.0


@dataclass
class PerformanceMetrics:
    """Performance analytics"""
    agent_execution_times: Dict[str, List[float]] = field(default_factory=dict)
    success_rate_by_vector: Dict[str, float] = field(default_factory=dict)
    resource_utilization: Dict[str, float] = field(default_factory=dict)
    api_rate_limit_usage: Dict[str, float] = field(default_factory=dict)
    cache_hit_rate: float = 0.0
    database_query_rate: float = 0.0


@dataclass
class Alert:
    """Alert definition"""
    id: str
    severity: AlertSeverity
    component: str
    message: str
    timestamp: datetime = field(default_factory=datetime.utcnow)
    metadata: Dict[str, Any] = field(default_factory=dict)
    acknowledged: bool = False
    resolved: bool = False


@dataclass
class HealthReport:
    """Comprehensive health report"""
    overall_status: str
    timestamp: datetime
    system_metrics: SystemMetrics
    agent_metrics: Dict[str, AgentMetrics]
    bounty_metrics: BountyMetrics
    performance_metrics: PerformanceMetrics
    active_alerts: List[Alert]


@dataclass
class Event:
    """System event"""
    event_type: str
    component: str
    message: str
    timestamp: datetime = field(default_factory=datetime.utcnow)
    metadata: Dict[str, Any] = field(default_factory=dict)


class TimePeriod(str, Enum):
    """Time period for reports"""
    HOUR = "hour"
    DAY = "day"
    WEEK = "week"
    MONTH = "month"
    YEAR = "year"


class MetricsCollector:
    """Collect system, agent, and bounty metrics"""
    
    def __init__(self, redis_client: Optional[redis.Redis] = None):
        self.redis_client = redis_client
        self._agent_processes: Dict[str, psutil.Process] = {}
        self._last_network_io = psutil.net_io_counters()
        self._metrics_history: deque = deque(maxlen=1000)
    
    async def collect_system_metrics(self) -> SystemMetrics:
        """Collect system-level metrics"""
        cpu_percent = psutil.cpu_percent(interval=0.1)
        memory = psutil.virtual_memory()
        disk = psutil.disk_usage("/")
        net_io = psutil.net_io_counters()
        
        python_procs = sum(1 for p in psutil.process_iter(['name']) 
                          if 'python' in p.info['name'].lower())
        
        metrics = SystemMetrics(
            cpu_usage_percent=cpu_percent,
            cpu_count=psutil.cpu_count(),
            memory_usage_percent=memory.percent,
            memory_total_gb=memory.total / (1024**3),
            memory_available_gb=memory.available / (1024**3),
            disk_usage_percent=disk.percent,
            disk_total_gb=disk.total / (1024**3),
            disk_free_gb=disk.free / (1024**3),
            network_bytes_sent=net_io.bytes_sent - self._last_network_io.bytes_sent,
            network_bytes_recv=net_io.bytes_recv - self._last_network_io.bytes_recv,
            python_processes=python_procs,
            total_processes=len(psutil.pids())
        )
        
        self._last_network_io = net_io
        return metrics
    
    async def collect_agent_metrics(self, agent_ids: List[str]) -> Dict[str, AgentMetrics]:
        """Collect metrics for all active agents"""
        metrics = {}
        
        for agent_id in agent_ids:
            if self.redis_client:
                agent_data = await self.redis_client.hgetall(f"agent:{agent_id}")
                if agent_data:
                    metrics[agent_id] = AgentMetrics(
                        agent_id=agent_id,
                        agent_name=agent_data.get(b'name', b'unknown').decode(),
                        status=AgentStatus(agent_data.get(b'status', b'stopped').decode()),
                        uptime_seconds=float(agent_data.get(b'uptime', 0)),
                        tasks_completed=int(agent_data.get(b'tasks_completed', 0)),
                        tasks_failed=int(agent_data.get(b'tasks_failed', 0)),
                        findings_discovered=int(agent_data.get(b'findings', 0)),
                        cpu_usage_percent=float(agent_data.get(b'cpu_usage', 0)),
                        memory_usage_mb=float(agent_data.get(b'memory_mb', 0)),
                        error_count=int(agent_data.get(b'errors', 0))
                    )
        
        return metrics
    
    async def collect_bounty_metrics(self) -> BountyMetrics:
        """Collect bug bounty metrics"""
        if not self.redis_client:
            return BountyMetrics()
        
        findings = await self.redis_client.hgetall("bounty:findings")
        submissions = await self.redis_client.hgetall("bounty:submissions")
        revenue = await self.redis_client.hgetall("bounty:revenue")
        
        findings_by_severity = {
            "critical": int(findings.get(b'critical', 0)),
            "high": int(findings.get(b'high', 0)),
            "medium": int(findings.get(b'medium', 0)),
            "low": int(findings.get(b'low', 0)),
            "info": int(findings.get(b'info', 0))
        }
        
        total_findings = sum(findings_by_severity.values())
        
        pending = int(submissions.get(b'pending', 0))
        triaged = int(submissions.get(b'triaged', 0))
        accepted = int(submissions.get(b'accepted', 0))
        rejected = int(submissions.get(b'rejected', 0))
        duplicate = int(submissions.get(b'duplicate', 0))
        
        total_submissions = accepted + rejected + duplicate
        acceptance_rate = (accepted / total_submissions * 100) if total_submissions > 0 else 0.0
        
        return BountyMetrics(
            total_findings=total_findings,
            findings_by_severity=findings_by_severity,
            submissions_pending=pending,
            submissions_triaged=triaged,
            submissions_accepted=accepted,
            submissions_rejected=rejected,
            submissions_duplicate=duplicate,
            total_revenue=float(revenue.get(b'total', 0)),
            acceptance_rate=acceptance_rate
        )


class AlertManager:
    """Manage alerts and notifications"""
    
    def __init__(
        self,
        redis_client: Optional[redis.Redis] = None,
        cpu_threshold: float = 85.0,
        memory_threshold: float = 85.0,
        disk_threshold: float = 90.0
    ):
        self.redis_client = redis_client
        self.cpu_threshold = cpu_threshold
        self.memory_threshold = memory_threshold
        self.disk_threshold = disk_threshold
        self._active_alerts: Dict[str, Alert] = {}
        self._alert_history: deque = deque(maxlen=1000)
    
    async def check_thresholds(
        self,
        system_metrics: SystemMetrics,
        agent_metrics: Dict[str, AgentMetrics]
    ) -> List[Alert]:
        """Check metrics against thresholds and generate alerts"""
        alerts = []
        
        # System resource alerts
        if system_metrics.cpu_usage_percent >= self.cpu_threshold:
            alerts.append(Alert(
                id=f"cpu_{int(time.time())}",
                severity=AlertSeverity.CRITICAL if system_metrics.cpu_usage_percent >= 95 else AlertSeverity.WARNING,
                component="system",
                message=f"High CPU usage: {system_metrics.cpu_usage_percent:.1f}%",
                metadata={"cpu_percent": system_metrics.cpu_usage_percent}
            ))
        
        if system_metrics.memory_usage_percent >= self.memory_threshold:
            alerts.append(Alert(
                id=f"memory_{int(time.time())}",
                severity=AlertSeverity.CRITICAL if system_metrics.memory_usage_percent >= 95 else AlertSeverity.WARNING,
                component="system",
                message=f"High memory usage: {system_metrics.memory_usage_percent:.1f}%",
                metadata={"memory_percent": system_metrics.memory_usage_percent}
            ))
        
        if system_metrics.disk_usage_percent >= self.disk_threshold:
            alerts.append(Alert(
                id=f"disk_{int(time.time())}",
                severity=AlertSeverity.CRITICAL if system_metrics.disk_usage_percent >= 95 else AlertSeverity.ERROR,
                component="system",
                message=f"Low disk space: {system_metrics.disk_usage_percent:.1f}% used",
                metadata={"disk_percent": system_metrics.disk_usage_percent}
            ))
        
        # Agent health alerts
        for agent_id, metrics in agent_metrics.items():
            if metrics.status == AgentStatus.CRASHED:
                alerts.append(Alert(
                    id=f"agent_crash_{agent_id}_{int(time.time())}",
                    severity=AlertSeverity.ERROR,
                    component=f"agent:{agent_id}",
                    message=f"Agent {metrics.agent_name} has crashed",
                    metadata={"agent_id": agent_id, "error_count": metrics.error_count}
                ))
            
            if metrics.error_count >= 10:
                alerts.append(Alert(
                    id=f"agent_errors_{agent_id}_{int(time.time())}",
                    severity=AlertSeverity.WARNING,
                    component=f"agent:{agent_id}",
                    message=f"Agent {metrics.agent_name} has {metrics.error_count} errors",
                    metadata={"agent_id": agent_id, "error_count": metrics.error_count}
                ))
        
        # Store alerts
        for alert in alerts:
            self._active_alerts[alert.id] = alert
            self._alert_history.append(alert)
            
            if self.redis_client:
                await self.redis_client.lpush(
                    "alerts:active",
                    json.dumps(asdict(alert), default=str)
                )
        
        return alerts
    
    async def send_notification(self, alert: Alert) -> None:
        """Send alert notification"""
        if self.redis_client:
            await self.redis_client.publish(
                "alerts:notifications",
                json.dumps(asdict(alert), default=str)
            )
    
    async def escalate_alert(self, alert: Alert) -> None:
        """Escalate critical alert"""
        if alert.severity == AlertSeverity.CRITICAL:
            # Log critical alert
            print(f"[CRITICAL ALERT] {alert.component}: {alert.message}")
            
            # Publish to escalation channel
            if self.redis_client:
                await self.redis_client.publish(
                    "alerts:escalated",
                    json.dumps(asdict(alert), default=str)
                )
    
    def acknowledge_alert(self, alert_id: str) -> bool:
        """Acknowledge an alert"""
        if alert_id in self._active_alerts:
            self._active_alerts[alert_id].acknowledged = True
            return True
        return False
    
    def resolve_alert(self, alert_id: str) -> bool:
        """Resolve an alert"""
        if alert_id in self._active_alerts:
            self._active_alerts[alert_id].resolved = True
            del self._active_alerts[alert_id]
            return True
        return False


class PrometheusExporter:
    """Export metrics to Prometheus"""
    
    def __init__(self, registry: Optional[CollectorRegistry] = None):
        self.registry = registry or CollectorRegistry()
        
        # System metrics
        self.cpu_usage = Gauge(
            "glasseye_cpu_usage_percent",
            "CPU usage percentage",
            registry=self.registry
        )
        self.memory_usage = Gauge(
            "glasseye_memory_usage_percent",
            "Memory usage percentage",
            registry=self.registry
        )
        self.disk_usage = Gauge(
            "glasseye_disk_usage_percent",
            "Disk usage percentage",
            registry=self.registry
        )
        
        # Agent metrics
        self.active_agents = Gauge(
            "glasseye_active_agents_total",
            "Number of active agents",
            ["status"],
            registry=self.registry
        )
        self.agent_tasks_completed = Counter(
            "glasseye_agent_tasks_completed_total",
            "Total tasks completed by agent",
            ["agent_id", "agent_name"],
            registry=self.registry
        )
        self.agent_findings = Counter(
            "glasseye_agent_findings_total",
            "Total findings discovered by agent",
            ["agent_id", "severity"],
            registry=self.registry
        )
        
        # Bounty metrics
        self.total_findings = Gauge(
            "glasseye_bounty_findings_total",
            "Total bug bounty findings",
            ["severity"],
            registry=self.registry
        )
        self.submissions = Gauge(
            "glasseye_bounty_submissions_total",
            "Total submissions",
            ["status"],
            registry=self.registry
        )
        self.revenue = Gauge(
            "glasseye_bounty_revenue_usd",
            "Total revenue in USD",
            registry=self.registry
        )
        
        # Performance metrics
        self.task_duration = Histogram(
            "glasseye_task_duration_seconds",
            "Task execution duration",
            ["agent_id"],
            registry=self.registry
        )
        self.api_requests = Counter(
            "glasseye_api_requests_total",
            "Total API requests",
            ["endpoint", "status"],
            registry=self.registry
        )
    
    def update_metrics(
        self,
        system_metrics: SystemMetrics,
        agent_metrics: Dict[str, AgentMetrics],
        bounty_metrics: BountyMetrics
    ) -> None:
        """Update Prometheus metrics"""
        # Update system metrics
        self.cpu_usage.set(system_metrics.cpu_usage_percent)
        self.memory_usage.set(system_metrics.memory_usage_percent)
        self.disk_usage.set(system_metrics.disk_usage_percent)
        
        # Update agent metrics
        status_counts = defaultdict(int)
        for metrics in agent_metrics.values():
            status_counts[metrics.status.value] += 1
        
        for status, count in status_counts.items():
            self.active_agents.labels(status=status).set(count)
        
        # Update bounty metrics
        for severity, count in bounty_metrics.findings_by_severity.items():
            self.total_findings.labels(severity=severity).set(count)
        
        self.submissions.labels(status="pending").set(bounty_metrics.submissions_pending)
        self.submissions.labels(status="accepted").set(bounty_metrics.submissions_accepted)
        self.submissions.labels(status="rejected").set(bounty_metrics.submissions_rejected)
        
        self.revenue.set(bounty_metrics.total_revenue)


class MonitoringSystem:
    """Main monitoring system orchestrator"""
    
    def __init__(
        self,
        redis_url: str = "redis://localhost:6379",
        collection_interval: int = 10,
        alert_check_interval: int = 30
    ):
        self.redis_url = redis_url
        self.collection_interval = collection_interval
        self.alert_check_interval = alert_check_interval
        
        self.redis_client: Optional[redis.Redis] = None
        self.metrics_collector: Optional[MetricsCollector] = None
        self.alert_manager: Optional[AlertManager] = None
        self.prometheus_exporter: Optional[PrometheusExporter] = None
        
        self._running = False
        self._collection_task: Optional[asyncio.Task] = None
        self._alert_task: Optional[asyncio.Task] = None
        
        self._latest_metrics: Optional[HealthReport] = None
        self._event_log: deque = deque(maxlen=10000)
    
    async def initialize(self) -> None:
        """Initialize monitoring system"""
        self.redis_client = await redis.from_url(self.redis_url)
        self.metrics_collector = MetricsCollector(self.redis_client)
        self.alert_manager = AlertManager(self.redis_client)
        self.prometheus_exporter = PrometheusExporter()
    
    async def start(self) -> None:
        """Start monitoring system"""
        if self._running:
            return
        
        await self.initialize()
        self._running = True
        
        self._collection_task = asyncio.create_task(self._collection_loop())
        self._alert_task = asyncio.create_task(self._alert_loop())
        
        print("[Monitoring] System started")
    
    async def stop(self) -> None:
        """Stop monitoring system"""
        self._running = False
        
        if self._collection_task:
            self._collection_task.cancel()
        if self._alert_task:
            self._alert_task.cancel()
        
        if self.redis_client:
            await self.redis_client.close()
        
        print("[Monitoring] System stopped")
    
    async def _collection_loop(self) -> None:
        """Main metrics collection loop"""
        while self._running:
            try:
                await self._collect_all_metrics()
                await asyncio.sleep(self.collection_interval)
            except asyncio.CancelledError:
                break
            except Exception as e:
                print(f"[Monitoring] Collection error: {e}")
                await asyncio.sleep(self.collection_interval)
    
    async def _alert_loop(self) -> None:
        """Alert checking loop"""
        while self._running:
            try:
                if self._latest_metrics:
                    alerts = await self.alert_manager.check_thresholds(
                        self._latest_metrics.system_metrics,
                        self._latest_metrics.agent_metrics
                    )
                    
                    for alert in alerts:
                        await self.alert_manager.send_notification(alert)
                        if alert.severity == AlertSeverity.CRITICAL:
                            await self.alert_manager.escalate_alert(alert)
                
                await asyncio.sleep(self.alert_check_interval)
            except asyncio.CancelledError:
                break
            except Exception as e:
                print(f"[Monitoring] Alert error: {e}")
                await asyncio.sleep(self.alert_check_interval)
    
    async def _collect_all_metrics(self) -> None:
        """Collect all metrics"""
        system_metrics = await self.metrics_collector.collect_system_metrics()
        
        # Get active agent IDs from Redis
        agent_ids = []
        if self.redis_client:
            keys = await self.redis_client.keys("agent:*")
            agent_ids = [k.decode().split(':')[1] for k in keys]
        
        agent_metrics = await self.metrics_collector.collect_agent_metrics(agent_ids)
        bounty_metrics = await self.metrics_collector.collect_bounty_metrics()
        
        # Update Prometheus
        self.prometheus_exporter.update_metrics(system_metrics, agent_metrics, bounty_metrics)
        
        # Create health report
        self._latest_metrics = HealthReport(
            overall_status="healthy",
            timestamp=datetime.utcnow(),
            system_metrics=system_metrics,
            agent_metrics=agent_metrics,
            bounty_metrics=bounty_metrics,
            performance_metrics=PerformanceMetrics(),
            active_alerts=list(self.alert_manager._active_alerts.values())
        )
        
        # Store in Redis
        if self.redis_client:
            await self.redis_client.set(
                "monitoring:latest",
                json.dumps(asdict(self._latest_metrics), default=str),
                ex=300
            )
    
    async def collect_metrics(self) -> HealthReport:
        """Collect current metrics"""
        if self._latest_metrics:
            return self._latest_metrics
        
        await self._collect_all_metrics()
        return self._latest_metrics
    
    async def record_event(self, event: Event) -> None:
        """Record a system event"""
        self._event_log.append(event)
        
        if self.redis_client:
            await self.redis_client.lpush(
                "events:log",
                json.dumps(asdict(event), default=str)
            )
            await self.redis_client.ltrim("events:log", 0, 9999)
    
    async def trigger_alert(self, alert: Alert) -> None:
        """Manually trigger an alert"""
        self.alert_manager._active_alerts[alert.id] = alert
        await self.alert_manager.send_notification(alert)
        
        if alert.severity == AlertSeverity.CRITICAL:
            await self.alert_manager.escalate_alert(alert)
    
    def get_system_health(self) -> Optional[HealthReport]:
        """Get current system health"""
        return self._latest_metrics
    
    def get_agent_stats(self) -> Dict[str, AgentMetrics]:
        """Get agent statistics"""
        if self._latest_metrics:
            return self._latest_metrics.agent_metrics
        return {}
    
    async def get_revenue_report(self, period: TimePeriod) -> Dict[str, Any]:
        """Get revenue report for period"""
        if not self._latest_metrics:
            return {}
        
        bounty_metrics = self._latest_metrics.bounty_metrics
        
        return {
            "period": period.value,
            "total_revenue": bounty_metrics.total_revenue,
            "revenue_by_target": bounty_metrics.revenue_by_target,
            "revenue_by_agent": bounty_metrics.revenue_by_agent,
            "acceptance_rate": bounty_metrics.acceptance_rate,
            "total_findings": bounty_metrics.total_findings,
            "findings_by_severity": bounty_metrics.findings_by_severity
        }
