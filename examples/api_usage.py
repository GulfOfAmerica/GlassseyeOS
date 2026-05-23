"""Example usage of Glasseye API and SDK"""

import time
from glasseye import GlasseyeClient


def main():
    """Main example"""
    
    # Initialize client with API key
    client = GlasseyeClient(
        api_key="gls_your_api_key_here",  # Replace with actual API key
        base_url="http://localhost:8000"
    )
    
    print("🔍 Glasseye API SDK Example\n")
    
    # Start a new scan
    print("Starting new scan...")
    scan = client.start_scan(
        target="https://example.com",
        vectors=["sql_injection", "xss", "idor"],
        priority=8
    )
    print(f"✓ Scan started: {scan.id}")
    
    # Wait and get findings
    time.sleep(3)
    findings = client.get_scan_findings(scan.id)
    print(f"✓ Found {len(findings)} findings")
    
    for finding in findings:
        print(f"  - {finding.severity.value}: {finding.title}")
    
    # Create agent
    print("\nCreating agent...")
    agent = client.create_agent(
        name="Security Scanner",
        agent_type="scanner",
        capabilities=["sql_injection", "xss"]
    )
    print(f"✓ Agent created: {agent.name}")
    
    # Get metrics
    print("\nGetting metrics...")
    metrics = client.get_system_metrics()
    print(f"✓ CPU: {metrics.cpu_percent}%")
    print(f"✓ Memory: {metrics.memory_percent}%")
    print(f"✓ Active scans: {metrics.active_scans}")
    
    print("\n✨ Example completed!")


if __name__ == "__main__":
    main()
