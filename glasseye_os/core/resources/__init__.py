"""Resource allocation and management"""

import asyncio
from typing import Dict, Any, Optional
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum

from glasseye_os.core.logging import get_logger


logger = get_logger(__name__)


class ResourceType(str, Enum):
    """Resource types"""
    CPU = "cpu"
    MEMORY = "memory"
    DISK = "disk"
    NETWORK = "network"
    GPU = "gpu"


@dataclass
class ResourceQuota:
    """Resource quota definition"""
    resource_type: ResourceType
    limit: float
    used: float = 0.0
    reserved: float = 0.0
    unit: str = ""
    
    def available(self) -> float:
        """Get available resources"""
        return max(0, self.limit - self.used - self.reserved)
    
    def utilization(self) -> float:
        """Get utilization percentage"""
        if self.limit == 0:
            return 0.0
        return ((self.used + self.reserved) / self.limit) * 100


@dataclass
class ResourceAllocation:
    """Resource allocation record"""
    id: str
    agent_id: str
    resource_type: ResourceType
    amount: float
    allocated_at: datetime = field(default_factory=datetime.utcnow)
    released_at: Optional[datetime] = None


class ResourceManager:
    """Manage resource allocation and quotas"""
    
    def __init__(
        self,
        cpu_limit: float = 80.0,
        memory_limit: float = 80.0,
        disk_limit: float = 90.0,
    ):
        self.quotas: Dict[ResourceType, ResourceQuota] = {
            ResourceType.CPU: ResourceQuota(
                resource_type=ResourceType.CPU,
                limit=cpu_limit,
                unit="percent"
            ),
            ResourceType.MEMORY: ResourceQuota(
                resource_type=ResourceType.MEMORY,
                limit=memory_limit,
                unit="percent"
            ),
            ResourceType.DISK: ResourceQuota(
                resource_type=ResourceType.DISK,
                limit=disk_limit,
                unit="percent"
            ),
        }
        
        self._allocations: Dict[str, ResourceAllocation] = {}
        self._agent_allocations: Dict[str, list[str]] = {}
        self._lock = asyncio.Lock()
    
    async def allocate(
        self,
        agent_id: str,
        resource_type: ResourceType,
        amount: float,
        allocation_id: Optional[str] = None,
    ) -> Optional[str]:
        """Allocate resources to an agent"""
        async with self._lock:
            quota = self.quotas.get(resource_type)
            if not quota:
                logger.error("Unknown resource type", resource_type=resource_type.value)
                return None
            
            if quota.available() < amount:
                logger.warning(
                    "Insufficient resources",
                    resource_type=resource_type.value,
                    requested=amount,
                    available=quota.available(),
                )
                return None
            
            alloc_id = allocation_id or f"{agent_id}:{resource_type.value}:{datetime.utcnow().timestamp()}"
            
            allocation = ResourceAllocation(
                id=alloc_id,
                agent_id=agent_id,
                resource_type=resource_type,
                amount=amount,
            )
            
            self._allocations[alloc_id] = allocation
            
            if agent_id not in self._agent_allocations:
                self._agent_allocations[agent_id] = []
            self._agent_allocations[agent_id].append(alloc_id)
            
            quota.used += amount
            
            logger.info(
                "Resource allocated",
                allocation_id=alloc_id,
                agent_id=agent_id,
                resource_type=resource_type.value,
                amount=amount,
                remaining=quota.available(),
            )
            
            return alloc_id
    
    async def release(self, allocation_id: str) -> bool:
        """Release allocated resources"""
        async with self._lock:
            allocation = self._allocations.get(allocation_id)
            if not allocation:
                logger.warning("Allocation not found", allocation_id=allocation_id)
                return False
            
            quota = self.quotas[allocation.resource_type]
            quota.used -= allocation.amount
            allocation.released_at = datetime.utcnow()
            
            if allocation.agent_id in self._agent_allocations:
                self._agent_allocations[allocation.agent_id].remove(allocation_id)
            
            del self._allocations[allocation_id]
            
            logger.info(
                "Resource released",
                allocation_id=allocation_id,
                agent_id=allocation.agent_id,
                resource_type=allocation.resource_type.value,
                amount=allocation.amount,
            )
            
            return True
    
    async def release_agent_resources(self, agent_id: str) -> int:
        """Release all resources allocated to an agent"""
        allocation_ids = self._agent_allocations.get(agent_id, []).copy()
        released = 0
        
        for alloc_id in allocation_ids:
            if await self.release(alloc_id):
                released += 1
        
        return released
    
    def get_quota(self, resource_type: ResourceType) -> Optional[ResourceQuota]:
        """Get resource quota"""
        return self.quotas.get(resource_type)
    
    def get_agent_allocations(self, agent_id: str) -> list[ResourceAllocation]:
        """Get all allocations for an agent"""
        alloc_ids = self._agent_allocations.get(agent_id, [])
        return [self._allocations[aid] for aid in alloc_ids if aid in self._allocations]
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get resource statistics"""
        return {
            "quotas": {
                rt.value: {
                    "limit": quota.limit,
                    "used": quota.used,
                    "reserved": quota.reserved,
                    "available": quota.available(),
                    "utilization_percent": quota.utilization(),
                    "unit": quota.unit,
                }
                for rt, quota in self.quotas.items()
            },
            "total_allocations": len(self._allocations),
            "agents_with_allocations": len(self._agent_allocations),
        }


class RateLimiter:
    """Rate limiting for agent actions"""
    
    def __init__(self, max_requests: int, time_window: int):
        self.max_requests = max_requests
        self.time_window = time_window
        self._requests: Dict[str, list[datetime]] = {}
        self._lock = asyncio.Lock()
    
    async def check_limit(self, agent_id: str) -> bool:
        """Check if agent is within rate limit"""
        async with self._lock:
            now = datetime.utcnow()
            
            if agent_id not in self._requests:
                self._requests[agent_id] = []
            
            cutoff = now.timestamp() - self.time_window
            self._requests[agent_id] = [
                req for req in self._requests[agent_id]
                if req.timestamp() > cutoff
            ]
            
            if len(self._requests[agent_id]) >= self.max_requests:
                logger.warning(
                    "Rate limit exceeded",
                    agent_id=agent_id,
                    requests=len(self._requests[agent_id]),
                    limit=self.max_requests,
                )
                return False
            
            self._requests[agent_id].append(now)
            return True
    
    async def reset(self, agent_id: str) -> None:
        """Reset rate limit for an agent"""
        async with self._lock:
            if agent_id in self._requests:
                del self._requests[agent_id]
