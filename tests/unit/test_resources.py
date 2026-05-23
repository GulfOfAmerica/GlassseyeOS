"""Unit tests for resource management"""

import pytest
import asyncio
from glasseye_os.core.resources import (
    ResourceManager,
    ResourceType,
    RateLimiter,
)


@pytest.mark.asyncio
async def test_resource_manager_initialization():
    """Test resource manager initialization"""
    manager = ResourceManager(
        cpu_limit=80.0,
        memory_limit=80.0,
        disk_limit=90.0,
    )
    
    assert manager.quotas[ResourceType.CPU].limit == 80.0
    assert manager.quotas[ResourceType.MEMORY].limit == 80.0
    assert manager.quotas[ResourceType.DISK].limit == 90.0


@pytest.mark.asyncio
async def test_allocate_resources():
    """Test resource allocation"""
    manager = ResourceManager(cpu_limit=100.0)
    
    alloc_id = await manager.allocate(
        agent_id="agent-1",
        resource_type=ResourceType.CPU,
        amount=10.0,
    )
    
    assert alloc_id is not None
    assert alloc_id in manager._allocations
    
    quota = manager.get_quota(ResourceType.CPU)
    assert quota.used == 10.0
    assert quota.available() == 90.0


@pytest.mark.asyncio
async def test_release_resources():
    """Test resource release"""
    manager = ResourceManager(cpu_limit=100.0)
    
    alloc_id = await manager.allocate(
        agent_id="agent-1",
        resource_type=ResourceType.CPU,
        amount=10.0,
    )
    
    released = await manager.release(alloc_id)
    
    assert released is True
    assert alloc_id not in manager._allocations
    
    quota = manager.get_quota(ResourceType.CPU)
    assert quota.used == 0.0


@pytest.mark.asyncio
async def test_insufficient_resources():
    """Test allocation when insufficient resources"""
    manager = ResourceManager(cpu_limit=10.0)
    
    await manager.allocate(
        agent_id="agent-1",
        resource_type=ResourceType.CPU,
        amount=8.0,
    )
    
    alloc_id = await manager.allocate(
        agent_id="agent-2",
        resource_type=ResourceType.CPU,
        amount=5.0,
    )
    
    assert alloc_id is None


@pytest.mark.asyncio
async def test_release_agent_resources():
    """Test releasing all agent resources"""
    manager = ResourceManager(cpu_limit=100.0)
    
    await manager.allocate("agent-1", ResourceType.CPU, 10.0)
    await manager.allocate("agent-1", ResourceType.MEMORY, 20.0)
    await manager.allocate("agent-2", ResourceType.CPU, 15.0)
    
    released = await manager.release_agent_resources("agent-1")
    
    assert released == 2
    assert len(manager.get_agent_allocations("agent-1")) == 0


@pytest.mark.asyncio
async def test_quota_utilization():
    """Test quota utilization calculation"""
    manager = ResourceManager(cpu_limit=100.0)
    
    await manager.allocate("agent-1", ResourceType.CPU, 25.0)
    
    quota = manager.get_quota(ResourceType.CPU)
    assert quota.utilization() == 25.0


@pytest.mark.asyncio
async def test_rate_limiter():
    """Test rate limiter"""
    limiter = RateLimiter(max_requests=3, time_window=1)
    
    assert await limiter.check_limit("agent-1") is True
    assert await limiter.check_limit("agent-1") is True
    assert await limiter.check_limit("agent-1") is True
    assert await limiter.check_limit("agent-1") is False


@pytest.mark.asyncio
async def test_rate_limiter_reset():
    """Test rate limiter reset"""
    limiter = RateLimiter(max_requests=2, time_window=1)
    
    await limiter.check_limit("agent-1")
    await limiter.check_limit("agent-1")
    
    await limiter.reset("agent-1")
    
    assert await limiter.check_limit("agent-1") is True


@pytest.mark.asyncio
async def test_resource_statistics():
    """Test resource statistics"""
    manager = ResourceManager(cpu_limit=100.0)
    
    await manager.allocate("agent-1", ResourceType.CPU, 25.0)
    await manager.allocate("agent-2", ResourceType.MEMORY, 30.0)
    
    stats = manager.get_statistics()
    
    assert "quotas" in stats
    assert "total_allocations" in stats
    assert stats["total_allocations"] == 2
