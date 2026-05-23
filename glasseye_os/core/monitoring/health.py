"""System health monitoring"""

import asyncio
import psutil
import time
from typing import Dict, Any, Optional
from datetime import datetime
from enum import Enum
from dataclasses import dataclass, field

from glasseye_os.core.logging import get_logger


logger = get_logger(__name__)


class HealthStatus(str, Enum):
    """Health status enumeration"""
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"
    CRITICAL = "critical"


@dataclass
class HealthCheck:
    """Health check result"""
    component: str
    status: HealthStatus
    message: str
    timestamp: datetime = field(default_factory=datetime.utcnow)
    metrics: Dict[str, Any] = field(default_factory=dict)
    latency_ms: Optional[float] = None


class HealthMonitor:
    """System health monitoring"""
    
    def __init__(
        self,
        cpu_threshold: float = 90.0,
        memory_threshold: float = 90.0,
        disk_threshold: float = 95.0,
        check_interval: int = 30,
    ):
        self.cpu_threshold = cpu_threshold
        self.memory_threshold = memory_threshold
        self.disk_threshold = disk_threshold
        self.check_interval = check_interval
        self._running = False
        self._health_checks: Dict[str, HealthCheck] = {}
        self._monitor_task: Optional[asyncio.Task] = None
    
    async def start(self) -> None:
        """Start health monitoring"""
        if self._running:
            logger.warning("Health monitor already running")
            return
        
        self._running = True
        self._monitor_task = asyncio.create_task(self._monitor_loop())
        logger.info("Health monitor started", interval=self.check_interval)
    
    async def stop(self) -> None:
        """Stop health monitoring"""
        self._running = False
        if self._monitor_task:
            self._monitor_task.cancel()
            try:
                await self._monitor_task
            except asyncio.CancelledError:
                pass
        logger.info("Health monitor stopped")
    
    async def _monitor_loop(self) -> None:
        """Main monitoring loop"""
        while self._running:
            try:
                await self.check_system_health()
                await asyncio.sleep(self.check_interval)
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error("Health monitor error", error=str(e), exc_info=True)
                await asyncio.sleep(self.check_interval)
    
    async def check_system_health(self) -> Dict[str, HealthCheck]:
        """Perform system health checks"""
        checks = {}
        
        checks["cpu"] = await self._check_cpu()
        checks["memory"] = await self._check_memory()
        checks["disk"] = await self._check_disk()
        checks["process"] = await self._check_process()
        
        self._health_checks = checks
        
        for name, check in checks.items():
            if check.status in [HealthStatus.UNHEALTHY, HealthStatus.CRITICAL]:
                logger.warning(
                    "Health check warning",
                    component=name,
                    status=check.status.value,
                    message=check.message,
                    metrics=check.metrics,
                )
        
        return checks
    
    async def _check_cpu(self) -> HealthCheck:
        """Check CPU usage"""
        start = time.time()
        cpu_percent = psutil.cpu_percent(interval=1)
        latency = (time.time() - start) * 1000
        
        if cpu_percent >= self.cpu_threshold:
            status = HealthStatus.CRITICAL
            message = f"CPU usage critical: {cpu_percent}%"
        elif cpu_percent >= self.cpu_threshold * 0.8:
            status = HealthStatus.DEGRADED
            message = f"CPU usage high: {cpu_percent}%"
        else:
            status = HealthStatus.HEALTHY
            message = f"CPU usage normal: {cpu_percent}%"
        
        return HealthCheck(
            component="cpu",
            status=status,
            message=message,
            metrics={
                "usage_percent": cpu_percent,
                "count": psutil.cpu_count(),
            },
            latency_ms=latency,
        )
    
    async def _check_memory(self) -> HealthCheck:
        """Check memory usage"""
        start = time.time()
        memory = psutil.virtual_memory()
        latency = (time.time() - start) * 1000
        
        usage_percent = memory.percent
        
        if usage_percent >= self.memory_threshold:
            status = HealthStatus.CRITICAL
            message = f"Memory usage critical: {usage_percent}%"
        elif usage_percent >= self.memory_threshold * 0.8:
            status = HealthStatus.DEGRADED
            message = f"Memory usage high: {usage_percent}%"
        else:
            status = HealthStatus.HEALTHY
            message = f"Memory usage normal: {usage_percent}%"
        
        return HealthCheck(
            component="memory",
            status=status,
            message=message,
            metrics={
                "usage_percent": usage_percent,
                "total_gb": memory.total / (1024**3),
                "available_gb": memory.available / (1024**3),
            },
            latency_ms=latency,
        )
    
    async def _check_disk(self) -> HealthCheck:
        """Check disk usage"""
        start = time.time()
        disk = psutil.disk_usage("/")
        latency = (time.time() - start) * 1000
        
        usage_percent = disk.percent
        
        if usage_percent >= self.disk_threshold:
            status = HealthStatus.CRITICAL
            message = f"Disk usage critical: {usage_percent}%"
        elif usage_percent >= self.disk_threshold * 0.8:
            status = HealthStatus.DEGRADED
            message = f"Disk usage high: {usage_percent}%"
        else:
            status = HealthStatus.HEALTHY
            message = f"Disk usage normal: {usage_percent}%"
        
        return HealthCheck(
            component="disk",
            status=status,
            message=message,
            metrics={
                "usage_percent": usage_percent,
                "total_gb": disk.total / (1024**3),
                "free_gb": disk.free / (1024**3),
            },
            latency_ms=latency,
        )
    
    async def _check_process(self) -> HealthCheck:
        """Check process health"""
        start = time.time()
        process = psutil.Process()
        latency = (time.time() - start) * 1000
        
        mem_info = process.memory_info()
        cpu_percent = process.cpu_percent()
        
        try:
            process.status()
            status = HealthStatus.HEALTHY
            message = "Process healthy"
        except Exception as e:
            status = HealthStatus.UNHEALTHY
            message = f"Process check failed: {e}"
        
        return HealthCheck(
            component="process",
            status=status,
            message=message,
            metrics={
                "pid": process.pid,
                "cpu_percent": cpu_percent,
                "memory_mb": mem_info.rss / (1024**2),
                "num_threads": process.num_threads(),
            },
            latency_ms=latency,
        )
    
    def get_overall_status(self) -> HealthStatus:
        """Get overall system health status"""
        if not self._health_checks:
            return HealthStatus.UNHEALTHY
        
        statuses = [check.status for check in self._health_checks.values()]
        
        if HealthStatus.CRITICAL in statuses:
            return HealthStatus.CRITICAL
        elif HealthStatus.UNHEALTHY in statuses:
            return HealthStatus.UNHEALTHY
        elif HealthStatus.DEGRADED in statuses:
            return HealthStatus.DEGRADED
        else:
            return HealthStatus.HEALTHY
    
    def get_health_report(self) -> Dict[str, Any]:
        """Get comprehensive health report"""
        return {
            "overall_status": self.get_overall_status().value,
            "timestamp": datetime.utcnow().isoformat(),
            "checks": {
                name: {
                    "status": check.status.value,
                    "message": check.message,
                    "metrics": check.metrics,
                    "latency_ms": check.latency_ms,
                }
                for name, check in self._health_checks.items()
            },
        }
