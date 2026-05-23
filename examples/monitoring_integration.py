"""
Example integration of monitoring system with Glasseye AI OS

This demonstrates how to integrate the monitoring system with the existing
orchestrator and agent lifecycle.
"""

import asyncio
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.monitoring import (
    MonitoringSystem, Event, Alert, AlertSeverity,
    AgentStatus
)


class GlasseyeWithMonitoring:
    """Glasseye OS with integrated monitoring"""
    
    def __init__(self):
        self.monitoring = MonitoringSystem(
            redis_url="redis://localhost:6379",
            collection_interval=10,
            alert_check_interval=30
        )
        self.agents = {}
    
    async def start(self):
        """Start Glasseye OS with monitoring"""
        print("[Glasseye] Starting AI OS with monitoring...")
        
        # Start monitoring system
        await self.monitoring.start()
        
        # Record startup event
        await self.monitoring.record_event(Event(
            event_type='system_start',
            component='glasseye-os',
            message='Glasseye AI OS started successfully'
        ))
        
        print("[Glasseye] Monitoring system active")
    
    async def spawn_agent(self, agent_id: str, agent_name: str):
        """Spawn a new security agent"""
        print(f"[Glasseye] Spawning agent: {agent_name}")
        
        # Store agent info in Redis for monitoring
        if self.monitoring.redis_client:
            await self.monitoring.redis_client.hset(
                f"agent:{agent_id}",
                mapping={
                    'name': agent_name,
                    'status': AgentStatus.RUNNING.value,
                    'uptime': '0',
                    'tasks_completed': '0',
                    'tasks_failed': '0',
                    'findings': '0',
                    'cpu_usage': '0',
                    'memory_mb': '0',
                    'errors': '0'
                }
            )
        
        # Record event
        await self.monitoring.record_event(Event(
            event_type='agent_spawned',
            component=agent_id,
            message=f'Agent {agent_name} spawned',
            metadata={'agent_name': agent_name}
        ))
        
        self.agents[agent_id] = {'name': agent_name, 'status': 'running'}
    
    async def agent_discovered_finding(
        self,
        agent_id: str,
        severity: str,
        target: str,
        vulnerability_type: str
    ):
        """Record a vulnerability finding"""
        print(f"[Glasseye] Finding discovered: {severity} - {vulnerability_type}")
        
        # Update bounty metrics in Redis
        if self.monitoring.redis_client:
            await self.monitoring.redis_client.hincrby(
                'bounty:findings',
                severity.lower(),
                1
            )
            
            # Update agent's finding count
            await self.monitoring.redis_client.hincrby(
                f"agent:{agent_id}",
                'findings',
                1
            )
        
        # Record event
        await self.monitoring.record_event(Event(
            event_type='vulnerability_discovered',
            component=agent_id,
            message=f'{severity.upper()} {vulnerability_type} found in {target}',
            metadata={
                'severity': severity,
                'target': target,
                'vulnerability_type': vulnerability_type
            }
        ))
        
        # Trigger alert for critical findings
        if severity.lower() == 'critical':
            await self.monitoring.trigger_alert(Alert(
                id=f'critical_finding_{int(asyncio.get_event_loop().time())}',
                severity=AlertSeverity.CRITICAL,
                component=agent_id,
                message=f'CRITICAL vulnerability found: {vulnerability_type} in {target}',
                metadata={
                    'severity': severity,
                    'target': target,
                    'type': vulnerability_type
                }
            ))
    
    async def submit_to_hackerone(
        self,
        agent_id: str,
        finding_id: str,
        target: str
    ):
        """Submit finding to HackerOne"""
        print(f"[Glasseye] Submitting finding to HackerOne: {finding_id}")
        
        # Update submission metrics
        if self.monitoring.redis_client:
            await self.monitoring.redis_client.hincrby(
                'bounty:submissions',
                'pending',
                1
            )
        
        # Record event
        await self.monitoring.record_event(Event(
            event_type='submission_created',
            component=agent_id,
            message=f'Submitted finding {finding_id} to {target}',
            metadata={
                'finding_id': finding_id,
                'target': target,
                'status': 'pending'
            }
        ))
    
    async def handle_submission_response(
        self,
        finding_id: str,
        status: str,
        bounty_amount: float = 0.0
    ):
        """Handle HackerOne submission response"""
        print(f"[Glasseye] Submission {finding_id}: {status}")
        
        if self.monitoring.redis_client:
            # Update submission status
            await self.monitoring.redis_client.hincrby(
                'bounty:submissions',
                'pending',
                -1
            )
            await self.monitoring.redis_client.hincrby(
                'bounty:submissions',
                status.lower(),
                1
            )
            
            # Update revenue if accepted
            if status.lower() == 'accepted' and bounty_amount > 0:
                current = await self.monitoring.redis_client.hget(
                    'bounty:revenue',
                    'total'
                )
                total = float(current or 0) + bounty_amount
                await self.monitoring.redis_client.hset(
                    'bounty:revenue',
                    'total',
                    str(total)
                )
        
        # Record event
        await self.monitoring.record_event(Event(
            event_type='submission_updated',
            component='bounty-system',
            message=f'Submission {finding_id}: {status}' + 
                    (f' - ${bounty_amount}' if bounty_amount > 0 else ''),
            metadata={
                'finding_id': finding_id,
                'status': status,
                'bounty': bounty_amount
            }
        ))
        
        # Alert on high-value bounties
        if bounty_amount >= 1000:
            await self.monitoring.trigger_alert(Alert(
                id=f'high_bounty_{finding_id}',
                severity=AlertSeverity.INFO,
                component='revenue',
                message=f'High-value bounty received: ${bounty_amount}',
                metadata={
                    'finding_id': finding_id,
                    'amount': bounty_amount
                }
            ))
    
    async def get_dashboard_url(self) -> str:
        """Get dashboard URL"""
        return "http://localhost:5000"
    
    async def stop(self):
        """Stop Glasseye OS"""
        print("[Glasseye] Stopping AI OS...")
        
        await self.monitoring.record_event(Event(
            event_type='system_stop',
            component='glasseye-os',
            message='Glasseye AI OS shutting down'
        ))
        
        await self.monitoring.stop()
        print("[Glasseye] Shutdown complete")


async def main():
    """Example usage"""
    glasseye = GlasseyeWithMonitoring()
    
    try:
        # Start the system
        await glasseye.start()
        
        # Spawn some agents
        await glasseye.spawn_agent('sql-scanner-001', 'SQL Injection Scanner')
        await glasseye.spawn_agent('xss-hunter-001', 'XSS Hunter')
        await glasseye.spawn_agent('auth-bypass-001', 'Authentication Bypass Detector')
        
        # Simulate some findings
        await glasseye.agent_discovered_finding(
            'sql-scanner-001',
            'critical',
            'example.com',
            'SQL Injection'
        )
        
        await glasseye.agent_discovered_finding(
            'xss-hunter-001',
            'high',
            'example.com',
            'Stored XSS'
        )
        
        # Submit findings
        await glasseye.submit_to_hackerone(
            'sql-scanner-001',
            'finding-001',
            'Example HackerOne Program'
        )
        
        # Simulate responses
        await asyncio.sleep(2)
        await glasseye.handle_submission_response(
            'finding-001',
            'accepted',
            2500.00
        )
        
        # Print dashboard URL
        dashboard_url = await glasseye.get_dashboard_url()
        print(f"\n[Glasseye] Dashboard available at: {dashboard_url}")
        
        # Get health report
        health = glasseye.monitoring.get_system_health()
        if health:
            print(f"\n[Glasseye] System Health:")
            print(f"  CPU: {health.system_metrics.cpu_usage_percent:.1f}%")
            print(f"  Memory: {health.system_metrics.memory_usage_percent:.1f}%")
            print(f"  Active Agents: {len(health.agent_metrics)}")
            print(f"  Total Findings: {health.bounty_metrics.total_findings}")
            print(f"  Total Revenue: ${health.bounty_metrics.total_revenue:.2f}")
        
        # Run for a while
        print("\n[Glasseye] System running... Press Ctrl+C to stop")
        while True:
            await asyncio.sleep(1)
    
    except KeyboardInterrupt:
        print("\n[Glasseye] Shutting down...")
    finally:
        await glasseye.stop()


if __name__ == '__main__':
    asyncio.run(main())
