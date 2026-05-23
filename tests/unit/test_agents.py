"""Unit tests for agent lifecycle"""

import pytest
import asyncio
from glasseye_os.core.agents.lifecycle import (
    Agent,
    AgentRegistry,
    AgentStatus,
    AgentCapability,
)


class DummyAgent(Agent):
    """Dummy agent for testing"""
    
    async def execute(self):
        await asyncio.sleep(0.1)


@pytest.mark.asyncio
async def test_agent_initialization():
    """Test agent initialization"""
    agent = DummyAgent(name="test-agent")
    
    assert agent.metadata.name == "test-agent"
    assert agent.metadata.status == AgentStatus.INITIALIZING
    assert not agent._running


@pytest.mark.asyncio
async def test_agent_start_stop():
    """Test agent start and stop"""
    agent = DummyAgent()
    
    await agent.start()
    assert agent._running
    assert agent.metadata.status == AgentStatus.RUNNING
    
    await agent.stop()
    assert not agent._running
    assert agent.metadata.status == AgentStatus.STOPPED


@pytest.mark.asyncio
async def test_agent_health_check():
    """Test agent health check"""
    agent = DummyAgent()
    await agent.start()
    
    healthy = await agent.health_check()
    assert healthy is True
    assert agent.metadata.last_health_check is not None
    
    await agent.stop()


@pytest.mark.asyncio
async def test_registry_initialization():
    """Test registry initialization"""
    registry = AgentRegistry(max_agents=5)
    
    assert registry.max_agents == 5
    assert len(registry._agents) == 0


@pytest.mark.asyncio
async def test_registry_register_agent():
    """Test agent registration"""
    registry = AgentRegistry()
    await registry.start()
    
    agent = DummyAgent(name="test-agent")
    agent_id = await registry.register_agent(agent)
    
    assert agent_id is not None
    assert agent_id in registry._agents
    assert agent._running
    
    await registry.stop()


@pytest.mark.asyncio
async def test_registry_unregister_agent():
    """Test agent unregistration"""
    registry = AgentRegistry()
    await registry.start()
    
    agent = DummyAgent()
    agent_id = await registry.register_agent(agent)
    
    await registry.unregister_agent(agent_id)
    
    assert agent_id not in registry._agents
    assert not agent._running
    
    await registry.stop()


@pytest.mark.asyncio
async def test_registry_max_agents():
    """Test maximum agent limit"""
    registry = AgentRegistry(max_agents=2)
    await registry.start()
    
    await registry.register_agent(DummyAgent())
    await registry.register_agent(DummyAgent())
    
    with pytest.raises(RuntimeError):
        await registry.register_agent(DummyAgent())
    
    await registry.stop()


@pytest.mark.asyncio
async def test_registry_get_agent():
    """Test getting agent by ID"""
    registry = AgentRegistry()
    await registry.start()
    
    agent = DummyAgent(name="test-agent")
    agent_id = await registry.register_agent(agent)
    
    retrieved = registry.get_agent(agent_id)
    assert retrieved is agent
    
    await registry.stop()


@pytest.mark.asyncio
async def test_registry_statistics():
    """Test registry statistics"""
    registry = AgentRegistry()
    await registry.start()
    
    await registry.register_agent(DummyAgent())
    await registry.register_agent(DummyAgent())
    
    stats = registry.get_statistics()
    
    assert stats["total_agents"] == 2
    assert "agents_by_status" in stats
    
    await registry.stop()
