"""Integration test for full system"""

import pytest
import asyncio
from glasseye_os import GlasseyeOS
from glasseye_os.core.config import GlasseyeConfig
from glasseye_os.core.agents.lifecycle import Agent
from glasseye_os.core.orchestration.tasks import TaskPriority


class TestAgent(Agent):
    """Test agent for integration testing"""
    
    async def execute(self):
        await asyncio.sleep(0.1)


async def sample_task(value: int) -> int:
    """Sample task for testing"""
    await asyncio.sleep(0.1)
    return value * 2


@pytest.mark.asyncio
async def test_full_system_integration():
    """Test complete system integration"""
    
    # Create config with test settings
    config = GlasseyeConfig()
    config.monitoring.health_check_interval = 5
    config.resources.max_agents = 5
    config.resources.max_concurrent_tasks = 10
    
    # Create OS instance
    os_instance = GlasseyeOS(config)
    
    try:
        # Start system
        await os_instance.start()
        assert os_instance._running
        
        # Register agent
        agent = TestAgent(name="test-agent")
        agent_id = await os_instance.agent_registry.register_agent(agent)
        assert agent_id is not None
        
        # Submit task
        task_id = os_instance.orchestrator.submit_task(
            sample_task,
            42,
            name="test-task",
            priority=TaskPriority.HIGH
        )
        assert task_id is not None
        
        # Wait for task completion
        await asyncio.sleep(3)
        
        # Check task result
        result = os_instance.orchestrator.get_task_result(task_id)
        assert result == 84
        
        # Check health
        health_report = os_instance.health_monitor.get_health_report()
        assert "overall_status" in health_report
        
        # Get statistics
        stats = os_instance.agent_registry.get_statistics()
        assert stats["total_agents"] >= 1
        
        # Check status
        status = os_instance.get_status()
        assert status["running"] is True
        assert "health" in status
        assert "orchestrator" in status
        assert "agents" in status
        
    finally:
        # Stop system
        await os_instance.stop()
        assert not os_instance._running


@pytest.mark.asyncio
async def test_resource_allocation_integration():
    """Test resource allocation integration"""
    from glasseye_os.core.resources import ResourceType
    
    config = GlasseyeConfig()
    os_instance = GlasseyeOS(config)
    
    try:
        await os_instance.start()
        
        # Allocate resources
        alloc_id = await os_instance.resource_manager.allocate(
            agent_id="test-agent",
            resource_type=ResourceType.CPU,
            amount=10.0
        )
        assert alloc_id is not None
        
        # Check statistics
        stats = os_instance.resource_manager.get_statistics()
        assert stats["total_allocations"] >= 1
        
        # Release resources
        released = await os_instance.resource_manager.release(alloc_id)
        assert released is True
        
    finally:
        await os_instance.stop()


@pytest.mark.asyncio
async def test_agent_lifecycle_integration():
    """Test agent lifecycle integration"""
    
    config = GlasseyeConfig()
    os_instance = GlasseyeOS(config)
    
    try:
        await os_instance.start()
        
        # Register multiple agents
        agents = []
        for i in range(3):
            agent = TestAgent(name=f"agent-{i}")
            agent_id = await os_instance.agent_registry.register_agent(agent)
            agents.append(agent_id)
        
        # Check all agents registered
        stats = os_instance.agent_registry.get_statistics()
        assert stats["total_agents"] >= 3
        
        # Unregister one agent
        await os_instance.agent_registry.unregister_agent(agents[0])
        
        stats = os_instance.agent_registry.get_statistics()
        assert stats["total_agents"] >= 2
        
    finally:
        await os_instance.stop()
