"""
Comprehensive tests for Glasseye Security Sandbox

Tests cover sandbox creation, resource limits, network policies,
breach detection, and container escape prevention.

Author: Glasseye Security Team
License: MIT
"""

import pytest
import time
import os
from unittest.mock import Mock, MagicMock, patch
from pathlib import Path

# Import sandbox components
import sys
sys.path.insert(0, '/home/x/GlassseyeOS/core')

from security_sandbox import (
    SecuritySandbox,
    Sandbox,
    SandboxConfig,
    SandboxPolicy,
    SandboxMonitor,
    NetworkPolicy,
    FilesystemPolicy,
    ResourceLimits,
    IsolationLevel,
    SandboxState,
    AnomalyType,
    Task,
    Result,
    Anomaly,
    BreachAlert,
    SandboxMetrics
)


@pytest.fixture
def mock_docker_client():
    """Mock Docker client for testing"""
    client = Mock()
    container = Mock()
    container.id = "test-container-id"
    container.status = "running"
    container.stats.return_value = {
        'cpu_stats': {
            'cpu_usage': {'total_usage': 1000000},
            'system_cpu_usage': 10000000,
            'online_cpus': 2
        },
        'precpu_stats': {
            'cpu_usage': {'total_usage': 900000},
            'system_cpu_usage': 9500000
        },
        'memory_stats': {
            'usage': 512 * 1024 * 1024  # 512 MB
        },
        'networks': {
            'eth0': {
                'rx_bytes': 1024 * 1024,
                'tx_bytes': 2 * 1024 * 1024
            }
        },
        'pids_stats': {
            'current': 10
        }
    }
    container.exec_run.return_value = Mock(
        exit_code=0,
        output=(b"test output", b"")
    )
    
    client.containers.create.return_value = container
    client.containers.get.return_value = container
    
    return client


@pytest.fixture
def default_config():
    """Default sandbox configuration"""
    return SandboxConfig(
        name="test-sandbox",
        isolation_level=IsolationLevel.STANDARD
    )


@pytest.fixture
def maximum_security_config():
    """Maximum security sandbox configuration"""
    return SandboxConfig(
        name="maxsec-sandbox",
        isolation_level=IsolationLevel.MAXIMUM,
        enable_seccomp=True,
        enable_apparmor=True,
        enable_monitoring=True,
        code_signing_required=True
    )


class TestSandboxPolicy:
    """Test SandboxPolicy class"""
    
    def test_policy_initialization(self, default_config):
        """Test policy initialization"""
        policy = SandboxPolicy(default_config)
        assert policy.config == default_config
        assert isinstance(policy.network_policy, NetworkPolicy)
        assert isinstance(policy.filesystem_policy, FilesystemPolicy)
        assert isinstance(policy.resource_limits, ResourceLimits)
    
    def test_network_rules_definition(self, default_config):
        """Test network rules definition"""
        policy = SandboxPolicy(default_config)
        network_policy = policy.define_network_rules()
        assert isinstance(network_policy, NetworkPolicy)
        assert network_policy.requests_per_minute == 60
        assert network_policy.bandwidth_mbps == 10.0
    
    def test_filesystem_rules_definition(self, default_config):
        """Test filesystem rules definition"""
        policy = SandboxPolicy(default_config)
        fs_policy = policy.define_filesystem_rules()
        assert isinstance(fs_policy, FilesystemPolicy)
        assert "/etc" in fs_policy.read_only_paths
        assert "/tmp" in fs_policy.writable_paths
    
    def test_resource_limits_definition(self, default_config):
        """Test resource limits definition"""
        policy = SandboxPolicy(default_config)
        limits = policy.define_resource_limits()
        assert isinstance(limits, ResourceLimits)
        assert limits.cpu_quota == 1.0
        assert limits.memory_limit_mb == 2048
    
    def test_validate_allowed_binary(self, default_config):
        """Test binary validation - allowed"""
        policy = SandboxPolicy(default_config)
        assert policy.validate_execution(Path("/usr/bin/python3")) is True
        assert policy.validate_execution(Path("/usr/bin/bash")) is True
    
    def test_validate_disallowed_binary(self, default_config):
        """Test binary validation - disallowed"""
        policy = SandboxPolicy(default_config)
        assert policy.validate_execution(Path("/usr/bin/malware")) is False
    
    def test_validate_network_allowed_destination(self, default_config):
        """Test network destination validation - allowed"""
        config = SandboxConfig(
            name="test",
            network_policy=NetworkPolicy(
                allowed_destinations=["github.com", "api.github.com"]
            )
        )
        policy = SandboxPolicy(config)
        assert policy.validate_network_destination("github.com", 443) is True
    
    def test_validate_network_blocked_internal(self, default_config):
        """Test network destination validation - blocked internal network"""
        policy = SandboxPolicy(default_config)
        assert policy.validate_network_destination("192.168.1.1", 80) is False
        assert policy.validate_network_destination("10.0.0.1", 80) is False
        assert policy.validate_network_destination("172.16.0.1", 80) is False
    
    def test_validate_network_blocked_metadata(self, default_config):
        """Test network destination validation - blocked cloud metadata"""
        policy = SandboxPolicy(default_config)
        assert policy.validate_network_destination("169.254.169.254", 80) is False
    
    def test_ip_in_network_check(self, default_config):
        """Test IP network membership check"""
        policy = SandboxPolicy(default_config)
        assert policy._ip_in_network("192.168.1.1", "192.168.0.0/16") is True
        assert policy._ip_in_network("10.0.0.1", "192.168.0.0/16") is False
        assert policy._ip_in_network("8.8.8.8", "8.8.8.0/24") is True


class TestSandboxMonitor:
    """Test SandboxMonitor class"""
    
    def test_monitor_initialization(self):
        """Test monitor initialization"""
        monitor = SandboxMonitor("test-sandbox-id")
        assert monitor.sandbox_id == "test-sandbox-id"
        assert monitor.monitoring_active is False
        assert len(monitor.anomalies) == 0
    
    def test_start_stop_monitoring(self):
        """Test starting and stopping monitoring"""
        monitor = SandboxMonitor("test-sandbox-id")
        monitor.start_monitoring()
        assert monitor.monitoring_active is True
        time.sleep(0.1)  # Let thread start
        monitor.stop_monitoring()
        assert monitor.monitoring_active is False
    
    def test_detect_cpu_exhaustion_anomaly(self):
        """Test CPU exhaustion detection"""
        monitor = SandboxMonitor("test-sandbox-id")
        metrics = SandboxMetrics(
            cpu_usage_percent=96.0,
            memory_usage_mb=512,
            disk_usage_mb=100,
            network_in_mbps=1.0,
            network_out_mbps=2.0,
            process_count=10,
            syscall_count=100,
            anomaly_count=0
        )
        
        anomalies = monitor.detect_anomalies(metrics)
        assert len(anomalies) > 0
        cpu_anomalies = [a for a in anomalies if a.anomaly_type == AnomalyType.RESOURCE_EXHAUSTION]
        assert len(cpu_anomalies) > 0
        assert cpu_anomalies[0].severity == "high"
    
    def test_detect_memory_exhaustion_anomaly(self):
        """Test memory exhaustion detection"""
        monitor = SandboxMonitor("test-sandbox-id")
        metrics = SandboxMetrics(
            cpu_usage_percent=50.0,
            memory_usage_mb=1950,  # 95%+ of 2GB
            disk_usage_mb=100,
            network_in_mbps=1.0,
            network_out_mbps=2.0,
            process_count=10,
            syscall_count=100,
            anomaly_count=0
        )
        
        anomalies = monitor.detect_anomalies(metrics)
        memory_anomalies = [a for a in anomalies if "memory" in a.description.lower()]
        assert len(memory_anomalies) > 0
        assert memory_anomalies[0].severity == "high"
    
    def test_detect_network_exfiltration_anomaly(self):
        """Test network exfiltration detection"""
        monitor = SandboxMonitor("test-sandbox-id")
        metrics = SandboxMetrics(
            cpu_usage_percent=50.0,
            memory_usage_mb=512,
            disk_usage_mb=100,
            network_in_mbps=1.0,
            network_out_mbps=60.0,  # Suspiciously high
            process_count=10,
            syscall_count=100,
            anomaly_count=0
        )
        
        anomalies = monitor.detect_anomalies(metrics)
        exfil_anomalies = [a for a in anomalies if a.anomaly_type == AnomalyType.NETWORK_EXFILTRATION]
        assert len(exfil_anomalies) > 0
        assert exfil_anomalies[0].severity == "critical"
    
    def test_trace_syscalls(self):
        """Test syscall tracing"""
        monitor = SandboxMonitor("test-sandbox-id")
        syscalls = monitor.trace_syscalls(12345)
        assert isinstance(syscalls, list)
    
    def test_monitor_network(self):
        """Test network monitoring"""
        monitor = SandboxMonitor("test-sandbox-id")
        activity = monitor.monitor_network("test-sandbox-id")
        assert isinstance(activity, list)
    
    def test_audit_filesystem(self):
        """Test filesystem auditing"""
        monitor = SandboxMonitor("test-sandbox-id")
        activity = monitor.audit_filesystem("test-sandbox-id")
        assert isinstance(activity, list)


class TestSandbox:
    """Test Sandbox class"""
    
    def test_sandbox_initialization(self, default_config, mock_docker_client):
        """Test sandbox initialization"""
        container = mock_docker_client.containers.create()
        sandbox = Sandbox("test-sandbox-id", default_config, container)
        
        assert sandbox.sandbox_id == "test-sandbox-id"
        assert sandbox.config == default_config
        assert sandbox.state == SandboxState.CREATING
        assert isinstance(sandbox.policy, SandboxPolicy)
    
    def test_sandbox_get_metrics(self, default_config, mock_docker_client):
        """Test getting sandbox metrics"""
        container = mock_docker_client.containers.create()
        sandbox = Sandbox("test-sandbox-id", default_config, container)
        
        metrics = sandbox.get_metrics()
        assert isinstance(metrics, SandboxMetrics)
        assert metrics.memory_usage_mb > 0
        assert metrics.process_count >= 0


class TestSecuritySandbox:
    """Test SecuritySandbox class"""
    
    @patch('security_sandbox.docker')
    def test_sandbox_manager_initialization(self, mock_docker):
        """Test sandbox manager initialization"""
        mock_client = Mock()
        mock_docker.from_env.return_value = mock_client
        
        manager = SecuritySandbox()
        assert manager.docker_client == mock_client
        assert len(manager.sandboxes) == 0
        assert len(manager.breach_history) == 0
    
    @patch('security_sandbox.docker')
    def test_create_sandbox(self, mock_docker, default_config, mock_docker_client):
        """Test sandbox creation"""
        mock_docker.from_env.return_value = mock_docker_client
        
        manager = SecuritySandbox(mock_docker_client)
        sandbox = manager.create_sandbox(default_config)
        
        assert isinstance(sandbox, Sandbox)
        assert sandbox.state == SandboxState.RUNNING
        assert sandbox.sandbox_id in manager.sandboxes
        mock_docker_client.containers.create.assert_called_once()
    
    @patch('security_sandbox.docker')
    def test_execute_in_sandbox(self, mock_docker, default_config, mock_docker_client):
        """Test task execution in sandbox"""
        mock_docker.from_env.return_value = mock_docker_client
        
        manager = SecuritySandbox(mock_docker_client)
        sandbox = manager.create_sandbox(default_config)
        
        task = Task(
            task_id="test-task-1",
            command="/usr/bin/python3",
            args=["-c", "print('hello')"],
            timeout_seconds=60
        )
        
        result = manager.execute_in_sandbox(sandbox, task)
        
        assert isinstance(result, Result)
        assert result.task_id == "test-task-1"
        assert result.success is True
        assert result.exit_code == 0
    
    @patch('security_sandbox.docker')
    def test_execute_disallowed_binary(self, mock_docker, default_config, mock_docker_client):
        """Test execution of disallowed binary"""
        mock_docker.from_env.return_value = mock_docker_client
        
        manager = SecuritySandbox(mock_docker_client)
        sandbox = manager.create_sandbox(default_config)
        
        task = Task(
            task_id="test-task-2",
            command="/usr/bin/malware",
            args=[],
            timeout_seconds=60
        )
        
        result = manager.execute_in_sandbox(sandbox, task)
        
        assert result.success is False
        assert "not allowed" in result.stderr.lower()
    
    @patch('security_sandbox.docker')
    def test_monitor_sandbox(self, mock_docker, default_config, mock_docker_client):
        """Test sandbox monitoring"""
        mock_docker.from_env.return_value = mock_docker_client
        
        manager = SecuritySandbox(mock_docker_client)
        sandbox = manager.create_sandbox(default_config)
        
        metrics = manager.monitor_sandbox(sandbox)
        assert isinstance(metrics, SandboxMetrics)
    
    @patch('security_sandbox.docker')
    def test_destroy_sandbox(self, mock_docker, default_config, mock_docker_client):
        """Test sandbox destruction"""
        mock_docker.from_env.return_value = mock_docker_client
        
        manager = SecuritySandbox(mock_docker_client)
        sandbox = manager.create_sandbox(default_config)
        sandbox_id = sandbox.sandbox_id
        
        manager.destroy_sandbox(sandbox)
        
        assert sandbox.state == SandboxState.DESTROYED
        assert sandbox_id not in manager.sandboxes
        sandbox.container.stop.assert_called_once()
        sandbox.container.remove.assert_called_once()
    
    @patch('security_sandbox.docker')
    def test_detect_breach_critical_anomaly(self, mock_docker, default_config, mock_docker_client):
        """Test breach detection with critical anomaly"""
        mock_docker.from_env.return_value = mock_docker_client
        
        # Create config with monitoring enabled
        config = SandboxConfig(
            name="test-sandbox",
            enable_monitoring=True
        )
        
        manager = SecuritySandbox(mock_docker_client)
        sandbox = manager.create_sandbox(config)
        
        # Inject critical anomaly
        critical_anomaly = Anomaly(
            timestamp=time.time(),
            anomaly_type=AnomalyType.NETWORK_EXFILTRATION,
            severity="critical",
            description="Critical network exfiltration detected",
            details={"network_out_mbps": 100},
            recommended_action="Block network immediately"
        )
        sandbox.monitor.anomalies.append(critical_anomaly)
        
        # Mock metrics to trigger detection
        with patch.object(sandbox, 'get_metrics') as mock_metrics:
            mock_metrics.return_value = SandboxMetrics(
                cpu_usage_percent=50,
                memory_usage_mb=512,
                disk_usage_mb=100,
                network_in_mbps=1,
                network_out_mbps=100,  # Trigger exfiltration
                process_count=10,
                syscall_count=100,
                anomaly_count=1
            )
            
            breach = manager.detect_breach(sandbox)
        
        assert breach is not None
        assert isinstance(breach, BreachAlert)
        assert breach.severity == "critical"
        assert sandbox.state == SandboxState.BREACHED
    
    @patch('security_sandbox.docker')
    def test_list_sandboxes(self, mock_docker, default_config, mock_docker_client):
        """Test listing sandboxes"""
        mock_docker.from_env.return_value = mock_docker_client
        
        manager = SecuritySandbox(mock_docker_client)
        
        # Create multiple sandboxes
        sandbox1 = manager.create_sandbox(SandboxConfig(name="sandbox1"))
        sandbox2 = manager.create_sandbox(SandboxConfig(name="sandbox2"))
        
        sandboxes = manager.list_sandboxes()
        assert len(sandboxes) == 2
        assert sandbox1 in sandboxes
        assert sandbox2 in sandboxes
    
    @patch('security_sandbox.docker')
    def test_get_sandbox_by_id(self, mock_docker, default_config, mock_docker_client):
        """Test getting sandbox by ID"""
        mock_docker.from_env.return_value = mock_docker_client
        
        manager = SecuritySandbox(mock_docker_client)
        sandbox = manager.create_sandbox(default_config)
        
        retrieved = manager.get_sandbox(sandbox.sandbox_id)
        assert retrieved == sandbox
    
    def test_build_container_config(self, default_config):
        """Test building container configuration"""
        manager = SecuritySandbox()
        config = manager._build_container_config(default_config)
        
        assert config["image"] == "glasseye-sandbox:latest"
        assert config["read_only"] is True
        assert "no-new-privileges:true" in config["security_opt"]
        assert config["cap_drop"] == ["ALL"]
        assert config["mem_limit"] == "2048m"
    
    def test_build_container_config_maximum_security(self, maximum_security_config):
        """Test building container config with maximum security"""
        manager = SecuritySandbox()
        config = manager._build_container_config(maximum_security_config)
        
        assert config["read_only"] is True
        assert "apparmor=docker-default" in config["security_opt"]
        assert config["pids_limit"] == 100


class TestResourceLimits:
    """Test resource limit enforcement"""
    
    @patch('security_sandbox.docker')
    def test_cpu_limit_enforcement(self, mock_docker, mock_docker_client):
        """Test CPU limit enforcement"""
        mock_docker.from_env.return_value = mock_docker_client
        
        config = SandboxConfig(
            name="test",
            resource_limits=ResourceLimits(cpu_quota=0.5)
        )
        
        manager = SecuritySandbox(mock_docker_client)
        manager.create_sandbox(config)
        
        # Check that container was created with correct CPU quota
        call_args = mock_docker_client.containers.create.call_args[1]
        assert call_args["cpu_quota"] == 50000  # 0.5 * 100000
    
    @patch('security_sandbox.docker')
    def test_memory_limit_enforcement(self, mock_docker, mock_docker_client):
        """Test memory limit enforcement"""
        mock_docker.from_env.return_value = mock_docker_client
        
        config = SandboxConfig(
            name="test",
            resource_limits=ResourceLimits(memory_limit_mb=1024)
        )
        
        manager = SecuritySandbox(mock_docker_client)
        manager.create_sandbox(config)
        
        call_args = mock_docker_client.containers.create.call_args[1]
        assert call_args["mem_limit"] == "1024m"
    
    @patch('security_sandbox.docker')
    def test_process_limit_enforcement(self, mock_docker, mock_docker_client):
        """Test process count limit enforcement"""
        mock_docker.from_env.return_value = mock_docker_client
        
        config = SandboxConfig(
            name="test",
            resource_limits=ResourceLimits(max_processes=50)
        )
        
        manager = SecuritySandbox(mock_docker_client)
        manager.create_sandbox(config)
        
        call_args = mock_docker_client.containers.create.call_args[1]
        assert call_args["pids_limit"] == 50


class TestNetworkPolicyEnforcement:
    """Test network policy enforcement"""
    
    @patch('security_sandbox.docker')
    def test_block_internal_network(self, mock_docker, mock_docker_client):
        """Test blocking internal network access"""
        mock_docker.from_env.return_value = mock_docker_client
        
        config = SandboxConfig(name="test")
        manager = SecuritySandbox(mock_docker_client)
        sandbox = manager.create_sandbox(config)
        
        # Try to validate internal network destination
        is_allowed = sandbox.policy.validate_network_destination("192.168.1.1", 80)
        assert is_allowed is False
    
    @patch('security_sandbox.docker')
    def test_block_cloud_metadata(self, mock_docker, mock_docker_client):
        """Test blocking cloud metadata endpoint"""
        mock_docker.from_env.return_value = mock_docker_client
        
        config = SandboxConfig(name="test")
        manager = SecuritySandbox(mock_docker_client)
        sandbox = manager.create_sandbox(config)
        
        is_allowed = sandbox.policy.validate_network_destination("169.254.169.254", 80)
        assert is_allowed is False


class TestBreachDetection:
    """Test security breach detection"""
    
    @patch('security_sandbox.docker')
    def test_no_breach_on_normal_operation(self, mock_docker, default_config, mock_docker_client):
        """Test no breach detected on normal operation"""
        mock_docker.from_env.return_value = mock_docker_client
        
        config = SandboxConfig(name="test", enable_monitoring=True)
        manager = SecuritySandbox(mock_docker_client)
        sandbox = manager.create_sandbox(config)
        
        breach = manager.detect_breach(sandbox)
        assert breach is None
    
    @patch('security_sandbox.docker')
    def test_breach_mitigation(self, mock_docker, mock_docker_client):
        """Test automatic breach mitigation"""
        mock_docker.from_env.return_value = mock_docker_client
        
        config = SandboxConfig(name="test", enable_monitoring=True)
        manager = SecuritySandbox(mock_docker_client)
        sandbox = manager.create_sandbox(config)
        
        # Create critical breach
        breach = BreachAlert(
            timestamp=time.time(),
            breach_type="critical_test",
            severity="critical",
            source_sandbox=sandbox.sandbox_id,
            description="Test breach",
            evidence={},
            mitigation_actions=["Terminate"]
        )
        
        # Trigger mitigation
        manager._mitigate_breach(sandbox, breach)
        
        # Sandbox should be in BREACHED state for critical breach (preserve_state=True)
        assert sandbox.state == SandboxState.BREACHED


class TestConvenienceFunctions:
    """Test convenience functions"""
    
    @patch('security_sandbox.docker')
    def test_create_default_sandbox(self, mock_docker, mock_docker_client):
        """Test creating default sandbox"""
        mock_docker.from_env.return_value = mock_docker_client
        
        from security_sandbox import create_default_sandbox
        sandbox = create_default_sandbox("test")
        
        assert isinstance(sandbox, Sandbox)
        assert sandbox.config.isolation_level == IsolationLevel.STANDARD
    
    @patch('security_sandbox.docker')
    def test_create_maximum_security_sandbox(self, mock_docker, mock_docker_client):
        """Test creating maximum security sandbox"""
        mock_docker.from_env.return_value = mock_docker_client
        
        from security_sandbox import create_maximum_security_sandbox
        sandbox = create_maximum_security_sandbox("maxsec")
        
        assert isinstance(sandbox, Sandbox)
        assert sandbox.config.isolation_level == IsolationLevel.MAXIMUM
        assert sandbox.config.enable_seccomp is True
        assert sandbox.config.enable_apparmor is True
        assert sandbox.config.code_signing_required is True


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
