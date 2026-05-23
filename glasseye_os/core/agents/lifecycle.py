"""Agent lifecycle management"""

import asyncio
import uuid
from typing import Dict, Any, Optional, List, Set
from datetime import datetime
from enum import Enum
from dataclasses import dataclass, field

from glasseye_os.core.logging import get_logger


logger = get_logger(__name__)


class AgentStatus(str, Enum):
    """Agent status"""
    INITIALIZING = "initializing"
    IDLE = "idle"
    RUNNING = "running"
    PAUSED = "paused"
    STOPPING = "stopping"
    STOPPED = "stopped"
    FAILED = "failed"


@dataclass
class AgentCapability:
    """Agent capability definition"""
    name: str
    version: str
    description: str
    parameters: Dict[str, Any] = field(default_factory=dict)


@dataclass
class AgentMetadata:
    """Agent metadata"""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""
    version: str = "0.1.0"
    agent_type: str = ""
    capabilities: List[AgentCapability] = field(default_factory=list)
    
    status: AgentStatus = AgentStatus.INITIALIZING
    created_at: datetime = field(default_factory=datetime.utcnow)
    started_at: Optional[datetime] = None
    stopped_at: Optional[datetime] = None
    
    health_check_interval: int = 30
    last_health_check: Optional[datetime] = None
    health_status: str = "unknown"
    
    tags: Dict[str, str] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)


class Agent:
    """Base agent class"""
    
    def __init__(self, agent_id: Optional[str] = None, name: str = ""):
        self.metadata = AgentMetadata(
            id=agent_id or str(uuid.uuid4()),
            name=name or self.__class__.__name__,
        )
        self._running = False
        self._task: Optional[asyncio.Task] = None
    
    async def start(self) -> None:
        """Start the agent"""
        if self._running:
            logger.warning("Agent already running", agent_id=self.metadata.id)
            return
        
        self._running = True
        self.metadata.status = AgentStatus.RUNNING
        self.metadata.started_at = datetime.utcnow()
        
        self._task = asyncio.create_task(self._run())
        
        logger.info("Agent started", agent_id=self.metadata.id, name=self.metadata.name)
    
    async def stop(self) -> None:
        """Stop the agent"""
        self._running = False
        self.metadata.status = AgentStatus.STOPPING
        
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        
        self.metadata.status = AgentStatus.STOPPED
        self.metadata.stopped_at = datetime.utcnow()
        
        logger.info("Agent stopped", agent_id=self.metadata.id)
    
    async def _run(self) -> None:
        """Main agent loop - override in subclasses"""
        while self._running:
            try:
                await self.execute()
                await asyncio.sleep(1)
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(
                    "Agent execution error",
                    agent_id=self.metadata.id,
                    error=str(e),
                    exc_info=True,
                )
                await asyncio.sleep(5)
    
    async def execute(self) -> None:
        """Execute agent logic - override in subclasses"""
        pass
    
    async def health_check(self) -> bool:
        """Perform health check"""
        self.metadata.last_health_check = datetime.utcnow()
        return self._running and self.metadata.status == AgentStatus.RUNNING
    
    def get_capabilities(self) -> List[AgentCapability]:
        """Get agent capabilities"""
        return self.metadata.capabilities


class AgentRegistry:
    """Registry for managing agents"""
    
    def __init__(self, max_agents: int = 10):
        self.max_agents = max_agents
        self._agents: Dict[str, Agent] = {}
        self._agent_types: Dict[str, Set[str]] = {}
        self._running = False
        self._health_check_task: Optional[asyncio.Task] = None
    
    async def start(self) -> None:
        """Start the registry"""
        if self._running:
            return
        
        self._running = True
        self._health_check_task = asyncio.create_task(self._health_check_loop())
        logger.info("Agent registry started")
    
    async def stop(self) -> None:
        """Stop the registry and all agents"""
        self._running = False
        
        if self._health_check_task:
            self._health_check_task.cancel()
        
        for agent_id in list(self._agents.keys()):
            await self.stop_agent(agent_id)
        
        logger.info("Agent registry stopped")
    
    async def register_agent(self, agent: Agent) -> str:
        """Register and start an agent"""
        if len(self._agents) >= self.max_agents:
            raise RuntimeError(f"Maximum number of agents ({self.max_agents}) reached")
        
        agent_id = agent.metadata.id
        self._agents[agent_id] = agent
        
        agent_type = agent.metadata.agent_type or agent.__class__.__name__
        if agent_type not in self._agent_types:
            self._agent_types[agent_type] = set()
        self._agent_types[agent_type].add(agent_id)
        
        await agent.start()
        
        logger.info(
            "Agent registered",
            agent_id=agent_id,
            name=agent.metadata.name,
            type=agent_type,
        )
        
        return agent_id
    
    async def unregister_agent(self, agent_id: str) -> None:
        """Unregister and stop an agent"""
        agent = self._agents.get(agent_id)
        if not agent:
            logger.warning("Agent not found", agent_id=agent_id)
            return
        
        await agent.stop()
        
        agent_type = agent.metadata.agent_type or agent.__class__.__name__
        if agent_type in self._agent_types:
            self._agent_types[agent_type].discard(agent_id)
        
        del self._agents[agent_id]
        
        logger.info("Agent unregistered", agent_id=agent_id)
    
    async def stop_agent(self, agent_id: str) -> None:
        """Stop an agent"""
        agent = self._agents.get(agent_id)
        if agent:
            await agent.stop()
    
    async def start_agent(self, agent_id: str) -> None:
        """Start a stopped agent"""
        agent = self._agents.get(agent_id)
        if agent:
            await agent.start()
    
    def get_agent(self, agent_id: str) -> Optional[Agent]:
        """Get agent by ID"""
        return self._agents.get(agent_id)
    
    def get_agents_by_type(self, agent_type: str) -> List[Agent]:
        """Get all agents of a specific type"""
        agent_ids = self._agent_types.get(agent_type, set())
        return [self._agents[aid] for aid in agent_ids if aid in self._agents]
    
    def get_all_agents(self) -> List[Agent]:
        """Get all registered agents"""
        return list(self._agents.values())
    
    async def _health_check_loop(self) -> None:
        """Periodic health checks for all agents"""
        while self._running:
            try:
                for agent_id, agent in list(self._agents.items()):
                    try:
                        healthy = await agent.health_check()
                        if not healthy:
                            logger.warning(
                                "Agent unhealthy",
                                agent_id=agent_id,
                                status=agent.metadata.status.value,
                            )
                    except Exception as e:
                        logger.error(
                            "Agent health check failed",
                            agent_id=agent_id,
                            error=str(e),
                        )
                
                await asyncio.sleep(30)
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error("Health check loop error", error=str(e))
                await asyncio.sleep(30)
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get registry statistics"""
        agents_by_status = {}
        for agent in self._agents.values():
            status = agent.metadata.status.value
            agents_by_status[status] = agents_by_status.get(status, 0) + 1
        
        return {
            "total_agents": len(self._agents),
            "max_agents": self.max_agents,
            "agents_by_type": {
                agent_type: len(agent_ids)
                for agent_type, agent_ids in self._agent_types.items()
            },
            "agents_by_status": agents_by_status,
        }
