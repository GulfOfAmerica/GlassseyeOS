#!/usr/bin/env python3
"""
Glasseye Security Sandbox - Example Usage

This example demonstrates how to use the security sandbox to safely execute
potentially dangerous code in an isolated environment.

Author: Glasseye Security Team
"""

import sys
import time
sys.path.insert(0, '/home/x/GlassseyeOS/core')

from security_sandbox import (
    SecuritySandbox,
    SandboxConfig,
    NetworkPolicy,
    ResourceLimits,
    IsolationLevel,
    Task,
    create_default_sandbox,
    create_maximum_security_sandbox
)


def example_basic_usage():
    """Example 1: Basic sandbox usage"""
    print("=" * 60)
    print("Example 1: Basic Sandbox Usage")
    print("=" * 60)
    
    # Create sandbox manager
    manager = SecuritySandbox()
    
    # Create basic sandbox
    config = SandboxConfig(
        name="basic-example",
        enable_monitoring=True
    )
    
    sandbox = manager.create_sandbox(config)
    print(f"✓ Created sandbox: {sandbox.sandbox_id}")
    
    # Execute simple task
    task = Task(
        task_id="hello-world",
        command="/usr/bin/python3",
        args=["-c", "print('Hello from secure sandbox!')"]
    )
    
    result = manager.execute_in_sandbox(sandbox, task)
    print(f"✓ Task executed: {result.success}")
    print(f"  Output: {result.stdout.strip()}")
    print(f"  Execution time: {result.execution_time_seconds:.2f}s")
    
    # Monitor sandbox
    metrics = manager.monitor_sandbox(sandbox)
    print(f"✓ Metrics collected:")
    print(f"  CPU: {metrics.cpu_usage_percent:.1f}%")
    print(f"  Memory: {metrics.memory_usage_mb:.1f} MB")
    print(f"  Processes: {metrics.process_count}")
    
    # Cleanup
    manager.destroy_sandbox(sandbox)
    print(f"✓ Sandbox destroyed\n")


def example_network_restricted():
    """Example 2: Network-restricted sandbox"""
    print("=" * 60)
    print("Example 2: Network-Restricted Sandbox")
    print("=" * 60)
    
    manager = SecuritySandbox()
    
    # Create sandbox with strict network policy
    network_policy = NetworkPolicy(
        allowed_destinations=["github.com"],
        requests_per_minute=30,
        bandwidth_mbps=5.0
    )
    
    config = SandboxConfig(
        name="network-restricted",
        network_policy=network_policy,
        enable_monitoring=True
    )
    
    sandbox = manager.create_sandbox(config)
    print(f"✓ Created network-restricted sandbox: {sandbox.sandbox_id}")
    
    # Test network access (would fail to internal networks)
    print(f"✓ Network policy applied:")
    print(f"  Allowed: {network_policy.allowed_destinations}")
    print(f"  Rate limit: {network_policy.requests_per_minute} req/min")
    print(f"  Bandwidth: {network_policy.bandwidth_mbps} Mbps")
    
    # Test internal network blocking
    policy = sandbox.policy
    is_allowed = policy.validate_network_destination("192.168.1.1", 80)
    print(f"  Internal network blocked: {not is_allowed}")
    
    is_allowed = policy.validate_network_destination("169.254.169.254", 80)
    print(f"  Cloud metadata blocked: {not is_allowed}")
    
    manager.destroy_sandbox(sandbox)
    print(f"✓ Sandbox destroyed\n")


def example_resource_limited():
    """Example 3: Resource-limited sandbox"""
    print("=" * 60)
    print("Example 3: Resource-Limited Sandbox")
    print("=" * 60)
    
    manager = SecuritySandbox()
    
    # Create sandbox with strict resource limits
    limits = ResourceLimits(
        cpu_quota=0.5,              # 0.5 CPU cores
        memory_limit_mb=512,        # 512 MB RAM
        max_processes=25,           # 25 processes max
        execution_timeout_seconds=300
    )
    
    config = SandboxConfig(
        name="resource-limited",
        resource_limits=limits,
        enable_monitoring=True
    )
    
    sandbox = manager.create_sandbox(config)
    print(f"✓ Created resource-limited sandbox: {sandbox.sandbox_id}")
    print(f"  CPU limit: {limits.cpu_quota} cores")
    print(f"  Memory limit: {limits.memory_limit_mb} MB")
    print(f"  Process limit: {limits.max_processes}")
    
    # Execute resource-intensive task
    task = Task(
        task_id="resource-test",
        command="/usr/bin/python3",
        args=["-c", "import time; time.sleep(2); print('Task completed')"]
    )
    
    result = manager.execute_in_sandbox(sandbox, task)
    print(f"✓ Task completed: {result.success}")
    
    manager.destroy_sandbox(sandbox)
    print(f"✓ Sandbox destroyed\n")


def example_maximum_security():
    """Example 4: Maximum security sandbox"""
    print("=" * 60)
    print("Example 4: Maximum Security Sandbox")
    print("=" * 60)
    
    # Use convenience function
    sandbox = create_maximum_security_sandbox("maxsec-example")
    print(f"✓ Created maximum security sandbox: {sandbox.sandbox_id}")
    print(f"  Isolation level: {sandbox.config.isolation_level.value}")
    print(f"  Seccomp enabled: {sandbox.config.enable_seccomp}")
    print(f"  AppArmor enabled: {sandbox.config.enable_apparmor}")
    print(f"  Monitoring enabled: {sandbox.config.enable_monitoring}")
    print(f"  Code signing required: {sandbox.config.code_signing_required}")
    
    # Maximum security sandbox is ready for high-risk operations
    print(f"✓ Sandbox ready for high-risk operations\n")
    
    # Note: We don't destroy here as it was created standalone
    # In production, always cleanup


def example_breach_detection():
    """Example 5: Breach detection and response"""
    print("=" * 60)
    print("Example 5: Breach Detection and Response")
    print("=" * 60)
    
    manager = SecuritySandbox()
    
    config = SandboxConfig(
        name="breach-detection",
        enable_monitoring=True
    )
    
    sandbox = manager.create_sandbox(config)
    print(f"✓ Created sandbox with monitoring: {sandbox.sandbox_id}")
    
    # Simulate normal operation
    print(f"✓ Monitoring for security breaches...")
    
    breach = manager.detect_breach(sandbox)
    if breach:
        print(f"⚠ BREACH DETECTED:")
        print(f"  Type: {breach.breach_type}")
        print(f"  Severity: {breach.severity}")
        print(f"  Description: {breach.description}")
        print(f"  State: {sandbox.state.value}")
    else:
        print(f"✓ No breaches detected - sandbox operating normally")
        print(f"  State: {sandbox.state.value}")
    
    manager.destroy_sandbox(sandbox)
    print(f"✓ Sandbox destroyed\n")


def example_multiple_sandboxes():
    """Example 6: Managing multiple sandboxes"""
    print("=" * 60)
    print("Example 6: Managing Multiple Sandboxes")
    print("=" * 60)
    
    manager = SecuritySandbox()
    
    # Create multiple sandboxes
    sandboxes = []
    for i in range(3):
        config = SandboxConfig(
            name=f"sandbox-{i+1}",
            enable_monitoring=True
        )
        sandbox = manager.create_sandbox(config)
        sandboxes.append(sandbox)
        print(f"✓ Created {sandbox.sandbox_id}")
    
    # List all sandboxes
    all_sandboxes = manager.list_sandboxes()
    print(f"\n✓ Total active sandboxes: {len(all_sandboxes)}")
    
    # Get specific sandbox
    target_id = sandboxes[1].sandbox_id
    retrieved = manager.get_sandbox(target_id)
    print(f"✓ Retrieved sandbox: {retrieved.sandbox_id}")
    
    # Cleanup all
    for sandbox in sandboxes:
        manager.destroy_sandbox(sandbox)
    print(f"✓ All sandboxes destroyed\n")


def example_error_handling():
    """Example 7: Error handling"""
    print("=" * 60)
    print("Example 7: Error Handling")
    print("=" * 60)
    
    manager = SecuritySandbox()
    
    config = SandboxConfig(
        name="error-handling",
        enable_monitoring=True
    )
    
    sandbox = manager.create_sandbox(config)
    print(f"✓ Created sandbox: {sandbox.sandbox_id}")
    
    # Try to execute disallowed binary
    task = Task(
        task_id="forbidden-task",
        command="/usr/bin/malware",  # Not in allowed list
        args=[]
    )
    
    result = manager.execute_in_sandbox(sandbox, task)
    print(f"✓ Attempted to execute disallowed binary:")
    print(f"  Success: {result.success}")
    print(f"  Error: {result.stderr}")
    
    manager.destroy_sandbox(sandbox)
    print(f"✓ Sandbox destroyed\n")


def main():
    """Run all examples"""
    print("\n")
    print("╔" + "=" * 58 + "╗")
    print("║" + " " * 10 + "Glasseye Security Sandbox Examples" + " " * 13 + "║")
    print("╚" + "=" * 58 + "╝")
    print("\n")
    
    try:
        example_basic_usage()
        example_network_restricted()
        example_resource_limited()
        example_maximum_security()
        example_breach_detection()
        example_multiple_sandboxes()
        example_error_handling()
        
        print("=" * 60)
        print("✓ All examples completed successfully!")
        print("=" * 60)
        
    except Exception as e:
        print(f"\n❌ Error running examples: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
