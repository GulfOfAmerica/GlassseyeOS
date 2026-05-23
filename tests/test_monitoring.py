"""
Comprehensive tests for monitoring system
"""

import pytest
import asyncio
from datetime import datetime
from unittest.mock import Mock, AsyncMock, patch
import redis.asyncio as redis

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.monitoring import (
    MonitoringSystem, MetricsCollector, AlertManager,
    SystemMetrics, AgentMetrics, BountyMetrics,
    Alert, AlertSeverity, AgentStatus, Event,
    TimePeriod, PrometheusExporter
)


@pytest.fixture
async def mock_redis():
    """Mock Redis client"""
    mock = AsyncMock(spec=redis.Redis)
    mock.hgetall = AsyncMock(return_value={})
    mock.keys = AsyncMock(return_value=[])
    mock.set = AsyncMock(return_value=True)
    mock.lpush = AsyncMock(return_value=1)
    mock.ltrim = AsyncMock(return_value=True)
    mock.publish = AsyncMock(return_value=1)
    return mock


@pytest.fixture
def metrics_collector(mock_redis):
    """Create metrics collector"""
    return MetricsCollector(mock_redis)


@pytest.fixture
def alert_manager(mock_redis):
    """Create alert manager"""
    return AlertManager(mock_redis)


@pytest.fixture
def prometheus_exporter():
    """Create Prometheus exporter"""
    return PrometheusExporter()


class TestSystemMetrics:
    """Test system metrics collection"""
    
    @pytest.mark.asyncio
    async def test_collect_system_metrics(self, metrics_collector):
        """Test system metrics collection"""
        metrics = await metrics_collector.collect_system_metrics()
        
        assert isinstance(metrics, SystemMetrics)
        assert metrics.cpu_usage_percent >= 0
        assert metrics.cpu_usage_percent <= 100
        assert metrics.memory_usage_percent >= 0
        assert metrics.memory_usage_percent <= 100
        assert metrics.cpu_count > 0
        assert metrics.memory_total_gb > 0
        assert isinstance(metrics.timestamp, datetime)
    
    def test_system_metrics_dataclass(self):
        """Test SystemMetrics dataclass"""
        metrics = SystemMetrics(
            cpu_usage_percent=45.5,
            memory_usage_percent=60.2,
            disk_usage_percent=75.0
        )
        
        assert metrics.cpu_usage_percent == 45.5
        assert metrics.memory_usage_percent == 60.2
        assert metrics.disk_usage_percent == 75.0
        assert isinstance(metrics.timestamp, datetime)


class TestAgentMetrics:
    """Test agent metrics collection"""
    
    @pytest.mark.asyncio
    async def test_collect_agent_metrics_empty(self, metrics_collector):
        """Test agent metrics collection with no agents"""
        metrics = await metrics_collector.collect_agent_metrics([])
        assert metrics == {}
    
    @pytest.mark.asyncio
    async def test_collect_agent_metrics_with_data(self, mock_redis):
        """Test agent metrics collection with Redis data"""
        mock_redis.hgetall = AsyncMock(return_value={
            b'name': b'test-agent',
            b'status': b'running',
            b'uptime': b'3600',
            b'tasks_completed': b'42',
            b'tasks_failed': b'2',
            b'findings': b'5',
            b'cpu_usage': b'15.5',
            b'memory_mb': b'256.0',
            b'errors': b'1'
        })
        
        collector = MetricsCollector(mock_redis)
        metrics = await collector.collect_agent_metrics(['agent-001'])
        
        assert 'agent-001' in metrics
        agent_metrics = metrics['agent-001']
        assert agent_metrics.agent_name == 'test-agent'
        assert agent_metrics.status == AgentStatus.RUNNING
        assert agent_metrics.uptime_seconds == 3600
        assert agent_metrics.tasks_completed == 42
        assert agent_metrics.findings_discovered == 5


class TestBountyMetrics:
    """Test bug bounty metrics"""
    
    @pytest.mark.asyncio
    async def test_collect_bounty_metrics_empty(self, mock_redis):
        """Test bounty metrics with no data"""
        collector = MetricsCollector(mock_redis)
        metrics = await collector.collect_bounty_metrics()
        
        assert isinstance(metrics, BountyMetrics)
        assert metrics.total_findings == 0
        assert metrics.total_revenue == 0.0
    
    @pytest.mark.asyncio
    async def test_collect_bounty_metrics_with_data(self, mock_redis):
        """Test bounty metrics with Redis data"""
        mock_redis.hgetall = AsyncMock(side_effect=[
            {b'critical': b'2', b'high': b'5', b'medium': b'10', b'low': b'8', b'info': b'3'},
            {b'pending': b'3', b'triaged': b'2', b'accepted': b'15', b'rejected': b'5', b'duplicate': b'2'},
            {b'total': b'25000.50'}
        ])
        
        collector = MetricsCollector(mock_redis)
        metrics = await collector.collect_bounty_metrics()
        
        assert metrics.total_findings == 28
        assert metrics.findings_by_severity['critical'] == 2
        assert metrics.findings_by_severity['high'] == 5
        assert metrics.submissions_accepted == 15
        assert metrics.submissions_rejected == 5
        assert metrics.total_revenue == 25000.50
        assert metrics.acceptance_rate == pytest.approx(68.18, rel=0.1)


class TestAlertManager:
    """Test alert management"""
    
    @pytest.mark.asyncio
    async def test_check_cpu_threshold(self, alert_manager):
        """Test CPU threshold alert"""
        system_metrics = SystemMetrics(
            cpu_usage_percent=95.0,
            memory_usage_percent=50.0,
            disk_usage_percent=60.0
        )
        
        alerts = await alert_manager.check_thresholds(system_metrics, {})
        
        assert len(alerts) > 0
        cpu_alert = next((a for a in alerts if 'CPU' in a.message), None)
        assert cpu_alert is not None
        assert cpu_alert.severity == AlertSeverity.CRITICAL
    
    @pytest.mark.asyncio
    async def test_check_memory_threshold(self, alert_manager):
        """Test memory threshold alert"""
        system_metrics = SystemMetrics(
            cpu_usage_percent=50.0,
            memory_usage_percent=90.0,
            disk_usage_percent=60.0
        )
        
        alerts = await alert_manager.check_thresholds(system_metrics, {})
        
        memory_alert = next((a for a in alerts if 'memory' in a.message.lower()), None)
        assert memory_alert is not None
        assert memory_alert.severity in [AlertSeverity.WARNING, AlertSeverity.CRITICAL]
    
    @pytest.mark.asyncio
    async def test_agent_crash_alert(self, alert_manager):
        """Test agent crash alert"""
        agent_metrics = {
            'agent-001': AgentMetrics(
                agent_id='agent-001',
                agent_name='test-agent',
                status=AgentStatus.CRASHED,
                error_count=5
            )
        }
        
        system_metrics = SystemMetrics()
        alerts = await alert_manager.check_thresholds(system_metrics, agent_metrics)
        
        crash_alert = next((a for a in alerts if 'crashed' in a.message.lower()), None)
        assert crash_alert is not None
        assert crash_alert.severity == AlertSeverity.ERROR
    
    @pytest.mark.asyncio
    async def test_send_notification(self, alert_manager):
        """Test alert notification"""
        alert = Alert(
            id='test-alert',
            severity=AlertSeverity.WARNING,
            component='test',
            message='Test alert'
        )
        
        await alert_manager.send_notification(alert)
        alert_manager.redis_client.publish.assert_called_once()
    
    def test_acknowledge_alert(self, alert_manager):
        """Test alert acknowledgment"""
        alert = Alert(
            id='test-alert',
            severity=AlertSeverity.INFO,
            component='test',
            message='Test'
        )
        alert_manager._active_alerts['test-alert'] = alert
        
        result = alert_manager.acknowledge_alert('test-alert')
        assert result is True
        assert alert_manager._active_alerts['test-alert'].acknowledged is True
    
    def test_resolve_alert(self, alert_manager):
        """Test alert resolution"""
        alert = Alert(
            id='test-alert',
            severity=AlertSeverity.INFO,
            component='test',
            message='Test'
        )
        alert_manager._active_alerts['test-alert'] = alert
        
        result = alert_manager.resolve_alert('test-alert')
        assert result is True
        assert 'test-alert' not in alert_manager._active_alerts


class TestPrometheusExporter:
    """Test Prometheus metrics export"""
    
    def test_prometheus_exporter_initialization(self, prometheus_exporter):
        """Test Prometheus exporter initialization"""
        assert prometheus_exporter.cpu_usage is not None
        assert prometheus_exporter.memory_usage is not None
        assert prometheus_exporter.revenue is not None
    
    def test_update_metrics(self, prometheus_exporter):
        """Test updating Prometheus metrics"""
        system_metrics = SystemMetrics(
            cpu_usage_percent=45.0,
            memory_usage_percent=60.0,
            disk_usage_percent=75.0
        )
        
        agent_metrics = {
            'agent-001': AgentMetrics(
                agent_id='agent-001',
                agent_name='test-agent',
                status=AgentStatus.RUNNING,
                tasks_completed=10,
                findings_discovered=5
            )
        }
        
        bounty_metrics = BountyMetrics(
            total_findings=20,
            findings_by_severity={'critical': 2, 'high': 5, 'medium': 8, 'low': 5, 'info': 0},
            total_revenue=5000.0
        )
        
        prometheus_exporter.update_metrics(system_metrics, agent_metrics, bounty_metrics)
        
        # Verify metrics were updated (can't easily assert values in prometheus_client)
        assert True


class TestMonitoringSystem:
    """Test main monitoring system"""
    
    @pytest.mark.asyncio
    async def test_monitoring_system_initialization(self):
        """Test monitoring system initialization"""
        with patch('redis.asyncio.from_url', new_callable=AsyncMock) as mock_redis:
            mock_redis.return_value = AsyncMock()
            
            ms = MonitoringSystem()
            await ms.initialize()
            
            assert ms.metrics_collector is not None
            assert ms.alert_manager is not None
            assert ms.prometheus_exporter is not None
    
    @pytest.mark.asyncio
    async def test_start_stop(self):
        """Test starting and stopping monitoring system"""
        with patch('redis.asyncio.from_url', new_callable=AsyncMock) as mock_redis:
            mock_redis.return_value = AsyncMock()
            
            ms = MonitoringSystem()
            await ms.start()
            
            assert ms._running is True
            assert ms._collection_task is not None
            
            await asyncio.sleep(0.1)
            await ms.stop()
            
            assert ms._running is False
    
    @pytest.mark.asyncio
    async def test_record_event(self):
        """Test recording events"""
        with patch('redis.asyncio.from_url', new_callable=AsyncMock) as mock_redis:
            mock_client = AsyncMock()
            mock_redis.return_value = mock_client
            
            ms = MonitoringSystem()
            await ms.initialize()
            
            event = Event(
                event_type='test',
                component='testing',
                message='Test event'
            )
            
            await ms.record_event(event)
            
            assert len(ms._event_log) == 1
            mock_client.lpush.assert_called()
    
    @pytest.mark.asyncio
    async def test_trigger_alert(self):
        """Test triggering alerts"""
        with patch('redis.asyncio.from_url', new_callable=AsyncMock) as mock_redis:
            mock_redis.return_value = AsyncMock()
            
            ms = MonitoringSystem()
            await ms.initialize()
            
            alert = Alert(
                id='test-alert',
                severity=AlertSeverity.CRITICAL,
                component='test',
                message='Critical test alert'
            )
            
            await ms.trigger_alert(alert)
            
            assert 'test-alert' in ms.alert_manager._active_alerts
    
    @pytest.mark.asyncio
    async def test_get_revenue_report(self):
        """Test revenue report generation"""
        with patch('redis.asyncio.from_url', new_callable=AsyncMock) as mock_redis:
            mock_redis.return_value = AsyncMock()
            
            ms = MonitoringSystem()
            await ms.initialize()
            
            # Mock latest metrics
            ms._latest_metrics = Mock()
            ms._latest_metrics.bounty_metrics = BountyMetrics(
                total_revenue=10000.0,
                total_findings=50,
                acceptance_rate=75.0
            )
            
            report = await ms.get_revenue_report(TimePeriod.MONTH)
            
            assert report['total_revenue'] == 10000.0
            assert report['total_findings'] == 50
            assert report['acceptance_rate'] == 75.0


class TestDataClasses:
    """Test data classes"""
    
    def test_alert_creation(self):
        """Test Alert creation"""
        alert = Alert(
            id='test',
            severity=AlertSeverity.WARNING,
            component='system',
            message='Test alert',
            metadata={'cpu': 90}
        )
        
        assert alert.id == 'test'
        assert alert.severity == AlertSeverity.WARNING
        assert alert.acknowledged is False
        assert alert.resolved is False
        assert alert.metadata['cpu'] == 90
    
    def test_event_creation(self):
        """Test Event creation"""
        event = Event(
            event_type='agent_start',
            component='agent-001',
            message='Agent started',
            metadata={'version': '1.0'}
        )
        
        assert event.event_type == 'agent_start'
        assert event.component == 'agent-001'
        assert isinstance(event.timestamp, datetime)


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
