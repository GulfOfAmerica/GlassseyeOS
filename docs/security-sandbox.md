# Glasseye AI OS Security Sandbox

## Overview

The **Glasseye Security Sandbox** is a multi-layer isolation system designed to execute potentially dangerous agent operations in a secure, monitored environment. It provides comprehensive protection against container escape, privilege escalation, data exfiltration, and resource exhaustion attacks.

## Table of Contents

- [Architecture](#architecture)
- [Threat Model](#threat-model)
- [Security Features](#security-features)
- [Configuration](#configuration)
- [Usage Guide](#usage-guide)
- [Monitoring & Forensics](#monitoring--forensics)
- [Breach Detection & Response](#breach-detection--response)
- [Best Practices](#best-practices)
- [Troubleshooting](#troubleshooting)
- [Compliance](#compliance)

---

## Architecture

### Multi-Layer Defense

The security sandbox implements defense-in-depth with multiple isolation layers:

```
┌─────────────────────────────────────────────────┐
│              Host System (Kali Linux)           │
│  ┌───────────────────────────────────────────┐  │
│  │        Docker Container Isolation         │  │
│  │  ┌─────────────────────────────────────┐  │  │
│  │  │   Seccomp Syscall Filtering         │  │  │
│  │  │  ┌───────────────────────────────┐  │  │  │
│  │  │  │  AppArmor Profile Enforcement │  │  │  │
│  │  │  │  ┌─────────────────────────┐  │  │  │  │
│  │  │  │  │  Network Namespace      │  │  │  │  │
│  │  │  │  │  ┌───────────────────┐  │  │  │  │  │
│  │  │  │  │  │  Agent Process    │  │  │  │  │  │
│  │  │  │  │  │  (Non-root User)  │  │  │  │  │  │
│  │  │  │  │  └───────────────────┘  │  │  │  │  │
│  │  │  │  └─────────────────────────┘  │  │  │  │
│  │  │  └───────────────────────────────┘  │  │  │
│  │  └─────────────────────────────────────┘  │  │
│  └───────────────────────────────────────────┘  │
└─────────────────────────────────────────────────┘
```

### Components

1. **SecuritySandbox** - Main sandbox manager
2. **Sandbox** - Individual sandbox instance
3. **SandboxPolicy** - Security policy enforcement
4. **SandboxMonitor** - Real-time monitoring and anomaly detection
5. **Docker Layer** - Container isolation
6. **Seccomp Profile** - Syscall filtering
7. **Network Policies** - Traffic control and filtering

---

## Threat Model

### Threats Mitigated

| Threat | Mitigation | Layer |
|--------|-----------|-------|
| **Container Escape** | Read-only root, capability dropping, seccomp | Docker + Seccomp |
| **Privilege Escalation** | Non-root user, no-new-privileges, AppArmor | User + Security Options |
| **Data Exfiltration** | Network policy enforcement, bandwidth limits | Network Layer |
| **Resource Exhaustion** | CPU/memory/disk quotas, process limits | Resource Management |
| **SSRF Attacks** | Block internal networks, cloud metadata endpoints | Network Policy |
| **Lateral Movement** | Network isolation, process isolation | Network + Container |
| **DNS Tunneling** | DNS query rate limiting, pattern detection | Monitoring |
| **Code Injection** | Binary whitelist, code signing (optional) | Execution Policy |

### Assumed Attacker Capabilities

- Attacker has code execution inside sandbox
- Attacker may attempt to exploit kernel vulnerabilities
- Attacker may try to access cloud metadata services
- Attacker may attempt DNS tunneling for C2
- Attacker may try privilege escalation techniques

### Out of Scope

- Physical attacks
- Kernel zero-days (mitigated but not prevented)
- Side-channel attacks (timing, spectre/meltdown)
- Social engineering attacks on operators

---

## Security Features

### 1. Multi-Layer Isolation

#### Docker Container Isolation
- Read-only root filesystem
- Writable tmpfs mounts with noexec/nosuid
- Private IPC namespace
- Isolated network namespace

#### Process Security
- Non-root user execution (UID 1000)
- Capability dropping (CAP_DROP ALL)
- Process count limits (100 max)
- No new privileges flag

#### Seccomp Profile
- Syscall whitelist (safe syscalls only)
- Blocked dangerous syscalls:
  - `ptrace` - Prevents process debugging
  - `mount`, `umount` - Prevents filesystem manipulation
  - `reboot` - Prevents system disruption
  - `setns`, `unshare` - Prevents namespace escape
  - `init_module`, `finit_module` - Prevents kernel module loading

#### AppArmor Profile
- Mandatory Access Control (MAC)
- Filesystem access restrictions
- Network access control
- Capability restrictions

### 2. Resource Limits

```python
ResourceLimits(
    cpu_quota=1.0,              # 1 CPU core max
    memory_limit_mb=2048,       # 2 GB RAM max
    disk_quota_mb=1000,         # 1 GB disk max
    max_processes=100,          # 100 processes max
    max_file_descriptors=1024,  # 1024 FDs max
    network_bandwidth_mbps=10.0,# 10 Mbps max
    execution_timeout_seconds=3600  # 1 hour max
)
```

### 3. Network Security

#### Outbound Firewall Rules
```yaml
# Whitelist approved destinations
allowed_destinations:
  - github.com
  - api.github.com
  - hackerone.com

# Block internal networks
internal_networks:
  - 10.0.0.0/8
  - 172.16.0.0/12
  - 192.168.0.0/16

# Block cloud metadata
cloud_metadata:
  - 169.254.169.254
```

#### Rate Limiting
- 60 requests per minute per destination
- 10 Mbps bandwidth limit
- 50 concurrent connections max
- 100 DNS queries per minute max

#### DNS Filtering
- Allowed DNS servers only (8.8.8.8, 1.1.1.1)
- DNS tunneling detection
- Query rate limiting
- High-entropy domain detection

### 4. Execution Policies

#### Binary Whitelist
```python
allowed_binaries = [
    "/usr/bin/python3",
    "/usr/bin/bash",
    "/usr/bin/sh"
]
```

#### Code Signing (Optional)
- GPG/PGP signature verification
- Trusted key management
- Signature validation before execution

### 5. Monitoring & Forensics

#### System Call Tracing
- Track all syscalls (via eBPF or strace)
- Detect suspicious patterns
- Audit trail generation

#### Network Traffic Logging
- Source/destination IP tracking
- Protocol and port logging
- Bandwidth usage monitoring
- Packet capture (optional)

#### File Access Auditing
- Read/write/execute tracking
- Path access logging
- Size and timestamp tracking

#### Anomaly Detection
- CPU/memory/network thresholds
- Behavioral analysis
- Pattern matching for known attacks
- Machine learning-based detection (future)

---

## Configuration

### Basic Configuration

```python
from security_sandbox import SecuritySandbox, SandboxConfig, IsolationLevel

# Create basic sandbox
config = SandboxConfig(
    name="my-sandbox",
    isolation_level=IsolationLevel.STANDARD
)

manager = SecuritySandbox()
sandbox = manager.create_sandbox(config)
```

### Maximum Security Configuration

```python
from security_sandbox import create_maximum_security_sandbox

# Create maximum security sandbox
sandbox = create_maximum_security_sandbox("maxsec")
```

### Custom Network Policy

```python
from security_sandbox import NetworkPolicy, SandboxConfig

network_policy = NetworkPolicy(
    allowed_destinations=["github.com", "api.github.com"],
    requests_per_minute=30,
    bandwidth_mbps=5.0
)

config = SandboxConfig(
    name="restricted",
    network_policy=network_policy
)
```

### Custom Resource Limits

```python
from security_sandbox import ResourceLimits, SandboxConfig

limits = ResourceLimits(
    cpu_quota=0.5,           # 0.5 CPU cores
    memory_limit_mb=1024,    # 1 GB RAM
    max_processes=50         # 50 processes max
)

config = SandboxConfig(
    name="lightweight",
    resource_limits=limits
)
```

---

## Usage Guide

### Creating a Sandbox

```python
from security_sandbox import SecuritySandbox, SandboxConfig

# Initialize manager
manager = SecuritySandbox()

# Create configuration
config = SandboxConfig(
    name="vuln-test",
    enable_monitoring=True,
    enable_seccomp=True,
    enable_apparmor=True
)

# Create sandbox
sandbox = manager.create_sandbox(config)
print(f"Sandbox created: {sandbox.sandbox_id}")
```

### Executing Tasks

```python
from security_sandbox import Task

# Define task
task = Task(
    task_id="exploit-test-1",
    command="/usr/bin/python3",
    args=["-c", "print('Testing exploit')"],
    working_dir="/workspace",
    timeout_seconds=300
)

# Execute in sandbox
result = manager.execute_in_sandbox(sandbox, task)

if result.success:
    print(f"Output: {result.stdout}")
else:
    print(f"Error: {result.stderr}")
```

### Monitoring Sandbox

```python
# Get current metrics
metrics = manager.monitor_sandbox(sandbox)

print(f"CPU Usage: {metrics.cpu_usage_percent}%")
print(f"Memory Usage: {metrics.memory_usage_mb} MB")
print(f"Network Out: {metrics.network_out_mbps} Mbps")
print(f"Processes: {metrics.process_count}")
```

### Detecting Breaches

```python
# Check for security breaches
breach = manager.detect_breach(sandbox)

if breach:
    print(f"BREACH DETECTED: {breach.description}")
    print(f"Severity: {breach.severity}")
    print(f"Evidence: {breach.evidence}")
    print(f"Mitigation: {breach.mitigation_actions}")
```

### Destroying Sandbox

```python
# Cleanup sandbox
manager.destroy_sandbox(sandbox)
print("Sandbox destroyed")
```

### Complete Example

```python
#!/usr/bin/env python3
from security_sandbox import SecuritySandbox, SandboxConfig, Task

def run_security_test():
    # Create sandbox manager
    manager = SecuritySandbox()
    
    # Configure sandbox
    config = SandboxConfig(
        name="security-test",
        enable_monitoring=True
    )
    
    try:
        # Create sandbox
        sandbox = manager.create_sandbox(config)
        print(f"Sandbox {sandbox.sandbox_id} created")
        
        # Execute test
        task = Task(
            task_id="test-1",
            command="/usr/bin/bash",
            args=["-c", "echo 'Hello from sandbox'"]
        )
        
        result = manager.execute_in_sandbox(sandbox, task)
        print(f"Result: {result.stdout}")
        
        # Monitor
        metrics = manager.monitor_sandbox(sandbox)
        print(f"CPU: {metrics.cpu_usage_percent}%")
        
        # Check for breach
        breach = manager.detect_breach(sandbox)
        if breach:
            print(f"BREACH: {breach.description}")
        
    finally:
        # Always cleanup
        manager.destroy_sandbox(sandbox)
        print("Cleanup complete")

if __name__ == "__main__":
    run_security_test()
```

---

## Monitoring & Forensics

### Real-Time Monitoring

The `SandboxMonitor` provides real-time visibility:

```python
# Start monitoring
sandbox.monitor.start_monitoring()

# View syscalls
syscalls = sandbox.monitor.trace_syscalls(pid)
for syscall in syscalls:
    print(f"{syscall.syscall_name}: {syscall.args}")

# View network activity
network = sandbox.monitor.monitor_network(sandbox.sandbox_id)
for conn in network:
    print(f"{conn.source_ip}:{conn.dest_port} -> {conn.dest_ip}")

# View file activity
files = sandbox.monitor.audit_filesystem(sandbox.sandbox_id)
for file_op in files:
    print(f"{file_op.operation}: {file_op.path}")
```

### Forensic Analysis

After a security incident:

```python
# Review metrics history
for metric in sandbox.metrics_history:
    print(f"Time: {metric.timestamp}")
    print(f"  CPU: {metric.cpu_usage_percent}%")
    print(f"  Network Out: {metric.network_out_mbps} Mbps")

# Review anomalies
for anomaly in sandbox.monitor.anomalies:
    print(f"Anomaly: {anomaly.anomaly_type.value}")
    print(f"  Severity: {anomaly.severity}")
    print(f"  Description: {anomaly.description}")
    print(f"  Details: {anomaly.details}")
```

---

## Breach Detection & Response

### Anomaly Types

1. **Privilege Escalation** - Suspicious process execution (sudo, su, etc.)
2. **Container Escape** - Attempts to escape container (nsenter, mount, etc.)
3. **Network Exfiltration** - Abnormally high outbound traffic
4. **Resource Exhaustion** - CPU/memory/disk limits exceeded
5. **DNS Tunneling** - High DNS query rates or suspicious patterns
6. **Suspicious Process** - Unexpected binary execution

### Automatic Mitigation

When a breach is detected, the system automatically:

1. **Critical Breaches** → Immediate termination
2. **High Severity** → Pause for investigation
3. **Medium Severity** → Alert and monitor
4. **Low Severity** → Log only

```python
def _mitigate_breach(self, sandbox: Sandbox, breach: BreachAlert):
    if breach.severity == "critical":
        # Terminate immediately
        self.destroy_sandbox(sandbox)
    else:
        # Pause for investigation
        sandbox.container.pause()
        sandbox.state = SandboxState.PAUSED
```

### Breach Response Procedure

1. **Detection** - Anomaly detected by monitoring system
2. **Alert** - BreachAlert created and logged
3. **Mitigation** - Automatic response based on severity
4. **Forensics** - Collect logs, metrics, and evidence
5. **Analysis** - Review attack vector and vulnerabilities
6. **Remediation** - Update policies and configurations
7. **Documentation** - Record incident in breach history

---

## Best Practices

### Development

1. **Test in sandbox first** - Always test potentially dangerous code in sandbox
2. **Use minimum privileges** - Request only necessary capabilities
3. **Whitelist binaries** - Explicitly allow only required executables
4. **Enable monitoring** - Always enable monitoring for production
5. **Set resource limits** - Prevent resource exhaustion attacks

### Operations

1. **Regular updates** - Keep seccomp/AppArmor profiles updated
2. **Monitor breach history** - Review `breach_history` regularly
3. **Audit logs** - Enable and review security logs
4. **Network policies** - Keep whitelist current
5. **Rotate secrets** - If code signing is used, rotate keys

### Security

1. **Defense in depth** - Use multiple security layers
2. **Least privilege** - Drop all capabilities by default
3. **Network isolation** - Block internal networks by default
4. **Rate limiting** - Prevent DoS and tunneling attacks
5. **Forensics** - Enable packet capture for high-risk operations

---

## Troubleshooting

### Sandbox Creation Fails

**Symptom**: `create_sandbox()` raises exception

**Causes**:
- Docker daemon not running
- Insufficient permissions
- Image not built
- Resource constraints

**Solution**:
```bash
# Check Docker status
sudo systemctl status docker

# Build sandbox image
cd /home/x/GlassseyeOS
docker build -f docker/secure-sandbox.dockerfile -t glasseye-sandbox:latest .

# Check resources
docker system df
```

### Task Execution Fails

**Symptom**: `execute_in_sandbox()` returns failure

**Causes**:
- Binary not in whitelist
- Resource limits exceeded
- Network policy blocked
- Timeout exceeded

**Solution**:
```python
# Check binary whitelist
print(config.allowed_binaries)

# Increase timeout
task.timeout_seconds = 3600

# Check logs
print(result.stderr)
```

### High False Positive Rate

**Symptom**: Too many anomaly alerts

**Causes**:
- Thresholds too strict
- Normal behavior misclassified

**Solution**:
```python
# Adjust thresholds in monitor
# Increase network threshold
if metrics.network_out_mbps > 100:  # Was 50

# Tune DNS query limits
if dns_requests > 200:  # Was 100
```

### Container Escape Detected (False Positive)

**Symptom**: Escape detection on legitimate operation

**Causes**:
- Legitimate tools flagged (debuggers, etc.)

**Solution**:
```python
# Review escape indicators
escape_indicators = [
    # Remove false positives
    # "/proc/self/exe",  # May be legitimate
]
```

---

## Compliance

### Security Standards

The Glasseye Security Sandbox is designed to align with:

- **CIS Docker Benchmark** - Container hardening guidelines
- **NIST SP 800-190** - Application container security guide
- **PCI DSS** - Network segmentation and access control
- **OWASP** - Secure coding and container security

### Audit Trail

All security events are logged for compliance:

```python
# Review audit logs
for event in audit_log:
    print(f"{event.timestamp}: {event.event_type}")
    print(f"  User: {event.user}")
    print(f"  Action: {event.action}")
    print(f"  Result: {event.result}")
```

### Data Protection

- **Encryption at rest** - Use encrypted volumes for sensitive data
- **Encryption in transit** - TLS for all network communication
- **Data isolation** - Sandbox data isolated from host
- **Secure deletion** - Data wiped on sandbox destruction

---

## API Reference

See [`security_sandbox.py`](../core/security_sandbox.py) for complete API documentation.

### Key Classes

- `SecuritySandbox` - Main sandbox manager
- `Sandbox` - Individual sandbox instance
- `SandboxConfig` - Configuration object
- `SandboxPolicy` - Policy enforcement
- `SandboxMonitor` - Monitoring and anomaly detection
- `Task` - Task definition
- `Result` - Execution result

### Key Functions

- `create_sandbox(config)` - Create new sandbox
- `execute_in_sandbox(sandbox, task)` - Execute task
- `monitor_sandbox(sandbox)` - Get metrics
- `detect_breach(sandbox)` - Check for breach
- `destroy_sandbox(sandbox)` - Cleanup sandbox

---

## Contributing

Contributions welcome! Please follow security best practices:

1. **Security review** - All PRs reviewed for security implications
2. **Test coverage** - Maintain >80% test coverage
3. **Documentation** - Update docs for all changes
4. **Threat modeling** - Consider attack vectors

---

## License

MIT License - See [LICENSE](../LICENSE)

---

## Support

For security issues, contact: security@glasseye.ai

For general questions: support@glasseye.ai

---

**Built with 🔒 by the Glasseye Security Team**
