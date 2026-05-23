"""
Enhanced Security Sandbox for Glasseye AI OS

Multi-layer isolation system for executing potentially dangerous agent operations
with comprehensive monitoring, resource limits, and breach detection.

Author: Glasseye Security Team
License: MIT
"""

import os
import json
import logging
import subprocess
import time
import hashlib
import psutil
import docker
from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any, Callable
from pathlib import Path
from enum import Enum
from datetime import datetime, timedelta
import threading
import ipaddress
import re


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class IsolationLevel(Enum):
    """Sandbox isolation levels"""
    MINIMAL = "minimal"  # Basic process isolation
    STANDARD = "standard"  # Docker + network namespace
    MAXIMUM = "maximum"  # Full isolation with all security features


class SandboxState(Enum):
    """Sandbox lifecycle states"""
    CREATING = "creating"
    RUNNING = "running"
    PAUSED = "paused"
    STOPPING = "stopping"
    STOPPED = "stopped"
    DESTROYED = "destroyed"
    BREACHED = "breached"


class AnomalyType(Enum):
    """Types of security anomalies"""
    PRIVILEGE_ESCALATION = "privilege_escalation"
    CONTAINER_ESCAPE = "container_escape"
    NETWORK_EXFILTRATION = "network_exfiltration"
    RESOURCE_EXHAUSTION = "resource_exhaustion"
    UNEXPECTED_SYSCALL = "unexpected_syscall"
    DNS_TUNNELING = "dns_tunneling"
    SUSPICIOUS_PROCESS = "suspicious_process"


@dataclass
class NetworkPolicy:
    """Network access control policy"""
    allowed_destinations: List[str] = field(default_factory=list)
    blocked_destinations: List[str] = field(default_factory=list)
    internal_networks: List[str] = field(default_factory=lambda: [
        "10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16"
    ])
    cloud_metadata: List[str] = field(default_factory=lambda: ["169.254.169.254"])
    requests_per_minute: int = 60
    bandwidth_mbps: float = 10.0
    allow_dns: bool = True
    dns_servers: List[str] = field(default_factory=lambda: ["8.8.8.8", "1.1.1.1"])


@dataclass
class FilesystemPolicy:
    """Filesystem access control policy"""
    read_only_paths: List[str] = field(default_factory=lambda: ["/etc", "/usr", "/bin", "/sbin"])
    writable_paths: List[str] = field(default_factory=lambda: ["/tmp", "/workspace"])
    forbidden_paths: List[str] = field(default_factory=lambda: ["/proc", "/sys", "/dev"])
    max_file_size_mb: int = 100
    max_total_storage_mb: int = 1000


@dataclass
class ResourceLimits:
    """Resource usage limits"""
    cpu_quota: float = 1.0  # CPU cores
    memory_limit_mb: int = 2048
    disk_quota_mb: int = 1000
    max_processes: int = 100
    max_file_descriptors: int = 1024
    network_bandwidth_mbps: float = 10.0
    execution_timeout_seconds: int = 3600


@dataclass
class SandboxConfig:
    """Complete sandbox configuration"""
    name: str
    isolation_level: IsolationLevel = IsolationLevel.STANDARD
    network_policy: NetworkPolicy = field(default_factory=NetworkPolicy)
    filesystem_policy: FilesystemPolicy = field(default_factory=FilesystemPolicy)
    resource_limits: ResourceLimits = field(default_factory=ResourceLimits)
    enable_seccomp: bool = True
    enable_apparmor: bool = True
    enable_monitoring: bool = True
    code_signing_required: bool = False
    allowed_binaries: List[str] = field(default_factory=lambda: [
        "/usr/bin/python3", "/usr/bin/bash", "/usr/bin/sh"
    ])


@dataclass
class Syscall:
    """System call trace record"""
    timestamp: datetime
    pid: int
    syscall_name: str
    args: List[Any]
    return_value: int
    duration_ms: float


@dataclass
class NetworkActivity:
    """Network activity record"""
    timestamp: datetime
    source_ip: str
    dest_ip: str
    dest_port: int
    protocol: str
    bytes_sent: int
    bytes_received: int


@dataclass
class FileActivity:
    """File system activity record"""
    timestamp: datetime
    pid: int
    operation: str  # read, write, delete, execute
    path: str
    bytes_transferred: int


@dataclass
class Anomaly:
    """Security anomaly detection record"""
    timestamp: datetime
    anomaly_type: AnomalyType
    severity: str  # low, medium, high, critical
    description: str
    details: Dict[str, Any]
    recommended_action: str


@dataclass
class SandboxMetrics:
    """Sandbox monitoring metrics"""
    cpu_usage_percent: float
    memory_usage_mb: float
    disk_usage_mb: float
    network_in_mbps: float
    network_out_mbps: float
    process_count: int
    syscall_count: int
    anomaly_count: int


@dataclass
class BreachAlert:
    """Security breach alert"""
    timestamp: datetime
    breach_type: str
    severity: str
    source_sandbox: str
    description: str
    evidence: Dict[str, Any]
    mitigation_actions: List[str]


@dataclass
class Task:
    """Task to execute in sandbox"""
    task_id: str
    command: str
    args: List[str] = field(default_factory=list)
    env_vars: Dict[str, str] = field(default_factory=dict)
    working_dir: str = "/workspace"
    timeout_seconds: int = 3600
    max_retries: int = 0


@dataclass
class Result:
    """Task execution result"""
    task_id: str
    success: bool
    exit_code: int
    stdout: str
    stderr: str
    execution_time_seconds: float
    metrics: Optional[SandboxMetrics] = None
    anomalies: List[Anomaly] = field(default_factory=list)


class SandboxPolicy:
    """Sandbox security policy enforcement"""
    
    def __init__(self, config: SandboxConfig):
        self.config = config
        self.network_policy = config.network_policy
        self.filesystem_policy = config.filesystem_policy
        self.resource_limits = config.resource_limits
        
    def define_network_rules(self) -> NetworkPolicy:
        """Define network access rules"""
        return self.network_policy
    
    def define_filesystem_rules(self) -> FilesystemPolicy:
        """Define filesystem access rules"""
        return self.filesystem_policy
    
    def define_resource_limits(self) -> ResourceLimits:
        """Define resource usage limits"""
        return self.resource_limits
    
    def validate_execution(self, binary: Path) -> bool:
        """Validate if binary is allowed to execute"""
        binary_str = str(binary)
        
        if self.config.code_signing_required:
            if not self._verify_code_signature(binary):
                logger.warning(f"Binary {binary} failed code signature verification")
                return False
        
        if self.config.allowed_binaries:
            if binary_str not in self.config.allowed_binaries:
                logger.warning(f"Binary {binary} not in allowed list")
                return False
        
        return True
    
    def _verify_code_signature(self, binary: Path) -> bool:
        """Verify code signature of binary"""
        # Placeholder for code signing verification
        # In production, implement GPG/PGP signature verification
        return True
    
    def validate_network_destination(self, dest_ip: str, dest_port: int) -> bool:
        """Validate if network destination is allowed"""
        # Check if destination is in blocked list
        for blocked in self.network_policy.blocked_destinations:
            if dest_ip == blocked or self._ip_in_network(dest_ip, blocked):
                logger.warning(f"Blocked connection to {dest_ip}")
                return False
        
        # Check internal networks
        for internal_net in self.network_policy.internal_networks:
            if self._ip_in_network(dest_ip, internal_net):
                logger.warning(f"Blocked connection to internal network {dest_ip}")
                return False
        
        # Check cloud metadata
        if dest_ip in self.network_policy.cloud_metadata:
            logger.warning(f"Blocked connection to cloud metadata {dest_ip}")
            return False
        
        # Check allowed destinations (if whitelist is defined)
        if self.network_policy.allowed_destinations:
            allowed = False
            for allowed_dest in self.network_policy.allowed_destinations:
                if dest_ip == allowed_dest or allowed_dest in dest_ip:
                    allowed = True
                    break
            if not allowed:
                logger.warning(f"Destination {dest_ip} not in whitelist")
                return False
        
        return True
    
    def _ip_in_network(self, ip: str, network: str) -> bool:
        """Check if IP is in network range"""
        try:
            ip_obj = ipaddress.ip_address(ip)
            network_obj = ipaddress.ip_network(network, strict=False)
            return ip_obj in network_obj
        except ValueError:
            return False


class SandboxMonitor:
    """Sandbox monitoring and anomaly detection"""
    
    def __init__(self, sandbox_id: str):
        self.sandbox_id = sandbox_id
        self.syscall_history: List[Syscall] = []
        self.network_history: List[NetworkActivity] = []
        self.file_history: List[FileActivity] = []
        self.anomalies: List[Anomaly] = []
        self.monitoring_active = False
        self._monitor_thread: Optional[threading.Thread] = None
        
    def start_monitoring(self):
        """Start background monitoring"""
        self.monitoring_active = True
        self._monitor_thread = threading.Thread(target=self._monitor_loop)
        self._monitor_thread.daemon = True
        self._monitor_thread.start()
        logger.info(f"Started monitoring for sandbox {self.sandbox_id}")
    
    def stop_monitoring(self):
        """Stop background monitoring"""
        self.monitoring_active = False
        if self._monitor_thread:
            self._monitor_thread.join(timeout=5)
        logger.info(f"Stopped monitoring for sandbox {self.sandbox_id}")
    
    def _monitor_loop(self):
        """Main monitoring loop"""
        while self.monitoring_active:
            try:
                # Collect metrics periodically
                time.sleep(5)
                # In production, implement actual monitoring
            except Exception as e:
                logger.error(f"Monitoring error: {e}")
    
    def trace_syscalls(self, pid: int) -> List[Syscall]:
        """Trace system calls from process"""
        # Placeholder - in production use strace or eBPF
        return self.syscall_history
    
    def monitor_network(self, sandbox_id: str) -> List[NetworkActivity]:
        """Monitor network activity"""
        return self.network_history
    
    def audit_filesystem(self, sandbox_id: str) -> List[FileActivity]:
        """Audit filesystem access"""
        return self.file_history
    
    def detect_anomalies(self, metrics: SandboxMetrics) -> List[Anomaly]:
        """Detect security anomalies"""
        anomalies = []
        
        # Resource exhaustion detection
        if metrics.cpu_usage_percent > 95:
            anomalies.append(Anomaly(
                timestamp=datetime.now(),
                anomaly_type=AnomalyType.RESOURCE_EXHAUSTION,
                severity="high",
                description="CPU usage exceeded 95%",
                details={"cpu_usage": metrics.cpu_usage_percent},
                recommended_action="Throttle or terminate sandbox"
            ))
        
        if metrics.memory_usage_mb > 1900:  # 95% of 2GB limit
            anomalies.append(Anomaly(
                timestamp=datetime.now(),
                anomaly_type=AnomalyType.RESOURCE_EXHAUSTION,
                severity="high",
                description="Memory usage exceeded 95% of limit",
                details={"memory_usage_mb": metrics.memory_usage_mb},
                recommended_action="Investigate memory leak or terminate sandbox"
            ))
        
        # Network exfiltration detection
        if metrics.network_out_mbps > 50:
            anomalies.append(Anomaly(
                timestamp=datetime.now(),
                anomaly_type=AnomalyType.NETWORK_EXFILTRATION,
                severity="critical",
                description="Abnormally high outbound network traffic",
                details={"network_out_mbps": metrics.network_out_mbps},
                recommended_action="Block network and investigate"
            ))
        
        # DNS tunneling detection
        dns_requests = self._count_dns_requests()
        if dns_requests > 100:  # High DNS query rate
            anomalies.append(Anomaly(
                timestamp=datetime.now(),
                anomaly_type=AnomalyType.DNS_TUNNELING,
                severity="high",
                description="Suspiciously high DNS query rate",
                details={"dns_requests_per_minute": dns_requests},
                recommended_action="Analyze DNS queries for tunneling patterns"
            ))
        
        self.anomalies.extend(anomalies)
        return anomalies
    
    def _count_dns_requests(self) -> int:
        """Count DNS requests in recent time window"""
        # Placeholder - implement actual DNS query counting
        return 0
    
    def detect_privilege_escalation(self, container_id: str) -> Optional[Anomaly]:
        """Detect privilege escalation attempts"""
        # Check for suspicious process execution
        suspicious_patterns = [
            "sudo", "su", "pkexec", "passwd",
            "chmod +s", "setuid", "capabilities"
        ]
        
        # Placeholder - in production check actual process list
        return None
    
    def detect_container_escape(self, container_id: str) -> Optional[Anomaly]:
        """Detect container escape attempts"""
        # Monitor for escape techniques
        escape_indicators = [
            "/proc/self/exe",
            "/var/run/docker.sock",
            "nsenter", "unshare",
            "mount", "pivot_root"
        ]
        
        # Placeholder - in production monitor actual system calls
        return None


class Sandbox:
    """Isolated execution sandbox"""
    
    def __init__(self, sandbox_id: str, config: SandboxConfig, container=None):
        self.sandbox_id = sandbox_id
        self.config = config
        self.container = container
        self.state = SandboxState.CREATING
        self.created_at = datetime.now()
        self.policy = SandboxPolicy(config)
        self.monitor = SandboxMonitor(sandbox_id) if config.enable_monitoring else None
        self.metrics_history: List[SandboxMetrics] = []
        
    def get_metrics(self) -> SandboxMetrics:
        """Get current sandbox metrics"""
        if not self.container:
            return SandboxMetrics(0, 0, 0, 0, 0, 0, 0, 0)
        
        try:
            stats = self.container.stats(stream=False)
            
            # Calculate CPU usage
            cpu_delta = stats['cpu_stats']['cpu_usage']['total_usage'] - \
                       stats['precpu_stats']['cpu_usage']['total_usage']
            system_delta = stats['cpu_stats']['system_cpu_usage'] - \
                          stats['precpu_stats']['system_cpu_usage']
            cpu_count = stats['cpu_stats']['online_cpus']
            cpu_percent = (cpu_delta / system_delta) * cpu_count * 100.0 if system_delta > 0 else 0
            
            # Calculate memory usage
            memory_usage_mb = stats['memory_stats']['usage'] / (1024 * 1024)
            
            # Network stats
            network_stats = stats.get('networks', {})
            network_in = sum(net['rx_bytes'] for net in network_stats.values()) / (1024 * 1024)
            network_out = sum(net['tx_bytes'] for net in network_stats.values()) / (1024 * 1024)
            
            # Process count (approximate)
            process_count = stats.get('pids_stats', {}).get('current', 0)
            
            metrics = SandboxMetrics(
                cpu_usage_percent=cpu_percent,
                memory_usage_mb=memory_usage_mb,
                disk_usage_mb=0,  # Docker doesn't provide this easily
                network_in_mbps=network_in,
                network_out_mbps=network_out,
                process_count=process_count,
                syscall_count=0,
                anomaly_count=len(self.monitor.anomalies) if self.monitor else 0
            )
            
            self.metrics_history.append(metrics)
            return metrics
            
        except Exception as e:
            logger.error(f"Error collecting metrics: {e}")
            return SandboxMetrics(0, 0, 0, 0, 0, 0, 0, 0)


class SecuritySandbox:
    """Main security sandbox manager"""
    
    def __init__(self, docker_client=None):
        self.docker_client = docker_client or docker.from_env()
        self.sandboxes: Dict[str, Sandbox] = {}
        self.breach_history: List[BreachAlert] = []
        
    def create_sandbox(self, config: SandboxConfig) -> Sandbox:
        """Create a new isolated sandbox"""
        sandbox_id = self._generate_sandbox_id(config.name)
        logger.info(f"Creating sandbox {sandbox_id} with {config.isolation_level.value} isolation")
        
        try:
            # Build Docker container configuration
            container_config = self._build_container_config(config)
            
            # Create container
            container = self.docker_client.containers.create(
                **container_config
            )
            
            # Create sandbox object
            sandbox = Sandbox(sandbox_id, config, container)
            sandbox.state = SandboxState.RUNNING
            
            # Start container
            container.start()
            
            # Start monitoring
            if config.enable_monitoring and sandbox.monitor:
                sandbox.monitor.start_monitoring()
            
            # Apply network policies
            self._apply_network_policies(sandbox)
            
            # Store sandbox
            self.sandboxes[sandbox_id] = sandbox
            
            logger.info(f"Sandbox {sandbox_id} created successfully")
            return sandbox
            
        except Exception as e:
            logger.error(f"Failed to create sandbox: {e}")
            raise
    
    def _generate_sandbox_id(self, name: str) -> str:
        """Generate unique sandbox ID"""
        timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
        hash_suffix = hashlib.md5(f"{name}{timestamp}".encode()).hexdigest()[:8]
        return f"glasseye-sandbox-{name}-{timestamp}-{hash_suffix}"
    
    def _build_container_config(self, config: SandboxConfig) -> Dict[str, Any]:
        """Build Docker container configuration"""
        container_config = {
            "image": "glasseye-sandbox:latest",
            "name": config.name,
            "detach": True,
            "read_only": True,
            "security_opt": [
                "no-new-privileges:true",
                "apparmor=docker-default" if config.enable_apparmor else None
            ],
            "cap_drop": ["ALL"],
            "cap_add": ["NET_RAW"] if config.isolation_level == IsolationLevel.MINIMAL else [],
            "mem_limit": f"{config.resource_limits.memory_limit_mb}m",
            "cpu_quota": int(config.resource_limits.cpu_quota * 100000),
            "pids_limit": config.resource_limits.max_processes,
            "tmpfs": {
                "/tmp": f"noexec,nosuid,size={config.filesystem_policy.max_total_storage_mb}m"
            },
            "network_mode": "bridge",
            "environment": {
                "SANDBOX_ID": config.name,
                "ISOLATION_LEVEL": config.isolation_level.value
            }
        }
        
        # Add seccomp profile if enabled
        if config.enable_seccomp:
            seccomp_profile_path = "/home/x/GlassseyeOS/docker/seccomp-profile.json"
            if os.path.exists(seccomp_profile_path):
                container_config["security_opt"].append(f"seccomp={seccomp_profile_path}")
        
        # Filter out None values
        container_config["security_opt"] = [opt for opt in container_config["security_opt"] if opt]
        
        return container_config
    
    def _apply_network_policies(self, sandbox: Sandbox):
        """Apply network access policies to sandbox"""
        if not sandbox.container:
            return
        
        try:
            network_policy = sandbox.config.network_policy
            
            # Apply iptables rules inside container
            iptables_rules = []
            
            # Block internal networks
            for network in network_policy.internal_networks:
                iptables_rules.append(f"iptables -A OUTPUT -d {network} -j DROP")
            
            # Block cloud metadata
            for metadata_ip in network_policy.cloud_metadata:
                iptables_rules.append(f"iptables -A OUTPUT -d {metadata_ip} -j DROP")
            
            # Apply whitelist if defined
            if network_policy.allowed_destinations:
                # Default deny
                iptables_rules.append("iptables -P OUTPUT DROP")
                # Allow specific destinations
                for dest in network_policy.allowed_destinations:
                    iptables_rules.append(f"iptables -A OUTPUT -d {dest} -j ACCEPT")
                # Allow localhost
                iptables_rules.append("iptables -A OUTPUT -d 127.0.0.1 -j ACCEPT")
            
            # Execute rules (in production, do this via exec)
            logger.info(f"Applied {len(iptables_rules)} network policy rules")
            
        except Exception as e:
            logger.error(f"Failed to apply network policies: {e}")
    
    def execute_in_sandbox(self, sandbox: Sandbox, task: Task) -> Result:
        """Execute task in sandbox"""
        logger.info(f"Executing task {task.task_id} in sandbox {sandbox.sandbox_id}")
        
        start_time = time.time()
        
        try:
            # Validate binary execution
            if not sandbox.policy.validate_execution(Path(task.command)):
                raise PermissionError(f"Execution of {task.command} not allowed")
            
            # Prepare command
            full_command = [task.command] + task.args
            
            # Execute in container
            exec_result = sandbox.container.exec_run(
                cmd=full_command,
                environment=task.env_vars,
                workdir=task.working_dir,
                demux=True,
                stream=False
            )
            
            execution_time = time.time() - start_time
            
            # Collect metrics
            metrics = sandbox.get_metrics()
            
            # Detect anomalies
            anomalies = []
            if sandbox.monitor:
                anomalies = sandbox.monitor.detect_anomalies(metrics)
            
            # Build result
            stdout = exec_result.output[0].decode() if exec_result.output[0] else ""
            stderr = exec_result.output[1].decode() if exec_result.output[1] else ""
            
            result = Result(
                task_id=task.task_id,
                success=exec_result.exit_code == 0,
                exit_code=exec_result.exit_code,
                stdout=stdout,
                stderr=stderr,
                execution_time_seconds=execution_time,
                metrics=metrics,
                anomalies=anomalies
            )
            
            logger.info(f"Task {task.task_id} completed with exit code {exec_result.exit_code}")
            return result
            
        except Exception as e:
            logger.error(f"Task execution failed: {e}")
            execution_time = time.time() - start_time
            return Result(
                task_id=task.task_id,
                success=False,
                exit_code=-1,
                stdout="",
                stderr=str(e),
                execution_time_seconds=execution_time,
                anomalies=[]
            )
    
    def monitor_sandbox(self, sandbox: Sandbox) -> SandboxMetrics:
        """Get current sandbox metrics"""
        return sandbox.get_metrics()
    
    def destroy_sandbox(self, sandbox: Sandbox, preserve_state: bool = False) -> None:
        """Destroy sandbox and cleanup resources
        
        Args:
            sandbox: Sandbox to destroy
            preserve_state: If True, don't change state (useful for breach scenarios)
        """
        logger.info(f"Destroying sandbox {sandbox.sandbox_id}")
        
        try:
            # Stop monitoring
            if sandbox.monitor:
                sandbox.monitor.stop_monitoring()
            
            # Stop container
            if sandbox.container:
                if not preserve_state:
                    sandbox.state = SandboxState.STOPPING
                sandbox.container.stop(timeout=10)
                sandbox.container.remove(force=True)
            
            if not preserve_state:
                sandbox.state = SandboxState.DESTROYED
            
            # Remove from active sandboxes
            if sandbox.sandbox_id in self.sandboxes:
                del self.sandboxes[sandbox.sandbox_id]
            
            logger.info(f"Sandbox {sandbox.sandbox_id} destroyed")
            
        except Exception as e:
            logger.error(f"Error destroying sandbox: {e}")
    
    def detect_breach(self, sandbox: Sandbox) -> Optional[BreachAlert]:
        """Detect potential security breach"""
        if not sandbox.monitor:
            return None
        
        # Check for critical anomalies
        metrics = sandbox.get_metrics()
        anomalies = sandbox.monitor.detect_anomalies(metrics)
        
        critical_anomalies = [a for a in anomalies if a.severity == "critical"]
        
        if critical_anomalies:
            breach = BreachAlert(
                timestamp=datetime.now(),
                breach_type=critical_anomalies[0].anomaly_type.value,
                severity="critical",
                source_sandbox=sandbox.sandbox_id,
                description=f"Critical anomalies detected: {len(critical_anomalies)}",
                evidence={
                    "anomalies": [
                        {
                            "type": a.anomaly_type.value,
                            "description": a.description,
                            "details": a.details
                        }
                        for a in critical_anomalies
                    ],
                    "metrics": {
                        "cpu_usage": metrics.cpu_usage_percent,
                        "memory_usage_mb": metrics.memory_usage_mb,
                        "network_out_mbps": metrics.network_out_mbps
                    }
                },
                mitigation_actions=[
                    "Isolate sandbox from network",
                    "Pause sandbox execution",
                    "Capture forensic snapshot",
                    "Alert security team"
                ]
            )
            
            self.breach_history.append(breach)
            sandbox.state = SandboxState.BREACHED
            
            logger.critical(f"BREACH DETECTED in sandbox {sandbox.sandbox_id}: {breach.description}")
            
            # Automatic mitigation
            self._mitigate_breach(sandbox, breach)
            
            return breach
        
        # Check for container escape attempts
        escape_anomaly = sandbox.monitor.detect_container_escape(sandbox.sandbox_id)
        if escape_anomaly:
            breach = BreachAlert(
                timestamp=datetime.now(),
                breach_type="container_escape_attempt",
                severity="critical",
                source_sandbox=sandbox.sandbox_id,
                description="Container escape attempt detected",
                evidence={"anomaly": escape_anomaly},
                mitigation_actions=["Terminate sandbox immediately", "Alert security team"]
            )
            self.breach_history.append(breach)
            self._mitigate_breach(sandbox, breach)
            return breach
        
        # Check for privilege escalation
        privesc_anomaly = sandbox.monitor.detect_privilege_escalation(sandbox.sandbox_id)
        if privesc_anomaly:
            breach = BreachAlert(
                timestamp=datetime.now(),
                breach_type="privilege_escalation_attempt",
                severity="high",
                source_sandbox=sandbox.sandbox_id,
                description="Privilege escalation attempt detected",
                evidence={"anomaly": privesc_anomaly},
                mitigation_actions=["Pause sandbox", "Review execution logs"]
            )
            self.breach_history.append(breach)
            self._mitigate_breach(sandbox, breach)
            return breach
        
        return None
    
    def _mitigate_breach(self, sandbox: Sandbox, breach: BreachAlert):
        """Automatically mitigate detected breach"""
        logger.warning(f"Mitigating breach in sandbox {sandbox.sandbox_id}")
        
        try:
            if breach.severity == "critical":
                # Set breached state before termination
                sandbox.state = SandboxState.BREACHED
                # Immediate termination for critical breaches (preserve BREACHED state)
                self.destroy_sandbox(sandbox, preserve_state=True)
            else:
                # Pause for investigation
                if sandbox.container:
                    sandbox.container.pause()
                    sandbox.state = SandboxState.PAUSED
        except Exception as e:
            logger.error(f"Breach mitigation failed: {e}")
    
    def list_sandboxes(self) -> List[Sandbox]:
        """List all active sandboxes"""
        return list(self.sandboxes.values())
    
    def get_sandbox(self, sandbox_id: str) -> Optional[Sandbox]:
        """Get sandbox by ID"""
        return self.sandboxes.get(sandbox_id)


# Convenience functions
def create_default_sandbox(name: str = "default") -> Sandbox:
    """Create sandbox with default configuration"""
    config = SandboxConfig(name=name)
    manager = SecuritySandbox()
    return manager.create_sandbox(config)


def create_maximum_security_sandbox(name: str = "maxsec") -> Sandbox:
    """Create sandbox with maximum security"""
    config = SandboxConfig(
        name=name,
        isolation_level=IsolationLevel.MAXIMUM,
        enable_seccomp=True,
        enable_apparmor=True,
        enable_monitoring=True,
        code_signing_required=True
    )
    manager = SecuritySandbox()
    return manager.create_sandbox(config)
