"""Unit tests for health monitoring"""

import pytest
import asyncio
from glasseye_os.core.monitoring.health import (
    HealthMonitor,
    HealthStatus,
    HealthCheck,
)


@pytest.mark.asyncio
async def test_health_monitor_initialization():
    """Test health monitor initialization"""
    monitor = HealthMonitor(
        cpu_threshold=80.0,
        memory_threshold=80.0,
        disk_threshold=90.0,
    )
    
    assert monitor.cpu_threshold == 80.0
    assert monitor.memory_threshold == 80.0
    assert monitor.disk_threshold == 90.0
    assert not monitor._running


@pytest.mark.asyncio
async def test_health_monitor_start_stop():
    """Test starting and stopping health monitor"""
    monitor = HealthMonitor(check_interval=1)
    
    await monitor.start()
    assert monitor._running
    
    await asyncio.sleep(0.5)
    
    await monitor.stop()
    assert not monitor._running


@pytest.mark.asyncio
async def test_health_check_cpu():
    """Test CPU health check"""
    monitor = HealthMonitor(cpu_threshold=90.0)
    
    check = await monitor._check_cpu()
    
    assert check.component == "cpu"
    assert isinstance(check.status, HealthStatus)
    assert "usage_percent" in check.metrics
    assert check.latency_ms is not None


@pytest.mark.asyncio
async def test_health_check_memory():
    """Test memory health check"""
    monitor = HealthMonitor(memory_threshold=90.0)
    
    check = await monitor._check_memory()
    
    assert check.component == "memory"
    assert isinstance(check.status, HealthStatus)
    assert "usage_percent" in check.metrics
    assert "total_gb" in check.metrics


@pytest.mark.asyncio
async def test_health_check_disk():
    """Test disk health check"""
    monitor = HealthMonitor(disk_threshold=95.0)
    
    check = await monitor._check_disk()
    
    assert check.component == "disk"
    assert isinstance(check.status, HealthStatus)
    assert "usage_percent" in check.metrics


@pytest.mark.asyncio
async def test_system_health_check():
    """Test complete system health check"""
    monitor = HealthMonitor()
    
    checks = await monitor.check_system_health()
    
    assert "cpu" in checks
    assert "memory" in checks
    assert "disk" in checks
    assert "process" in checks


@pytest.mark.asyncio
async def test_overall_health_status():
    """Test overall health status calculation"""
    monitor = HealthMonitor()
    
    await monitor.check_system_health()
    
    status = monitor.get_overall_status()
    assert isinstance(status, HealthStatus)


@pytest.mark.asyncio
async def test_health_report():
    """Test health report generation"""
    monitor = HealthMonitor()
    
    await monitor.check_system_health()
    
    report = monitor.get_health_report()
    
    assert "overall_status" in report
    assert "timestamp" in report
    assert "checks" in report
    assert isinstance(report["checks"], dict)
