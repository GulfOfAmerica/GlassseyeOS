"""Security sandbox for isolated execution"""

import asyncio
import docker
from typing import Dict, Any, Optional, List
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from glasseye_os.core.logging import get_logger, AuditLogger


logger = get_logger(__name__)
audit = AuditLogger()


@dataclass
class SandboxConfig:
    """Sandbox configuration"""
    image: str = "python:3.11-slim"
    network_mode: str = "none"
    memory_limit: str = "512m"
    cpu_quota: int = 50000
    read_only: bool = True
    tmpfs: Dict[str, str] = None
    volumes: Dict[str, Dict[str, str]] = None
    environment: Dict[str, str] = None
    
    def __post_init__(self) -> None:
        if self.tmpfs is None:
            self.tmpfs = {"/tmp": "size=100m"}
        if self.volumes is None:
            self.volumes = {}
        if self.environment is None:
            self.environment = {}


class Sandbox:
    """Docker-based security sandbox"""
    
    def __init__(
        self,
        agent_id: str,
        config: Optional[SandboxConfig] = None,
    ):
        self.agent_id = agent_id
        self.config = config or SandboxConfig()
        self._client: Optional[docker.DockerClient] = None
        self._container: Optional[Any] = None
        self.container_id: Optional[str] = None
    
    async def initialize(self) -> None:
        """Initialize Docker client"""
        try:
            self._client = docker.from_env()
            logger.info("Docker client initialized", agent_id=self.agent_id)
        except Exception as e:
            logger.error(
                "Failed to initialize Docker",
                agent_id=self.agent_id,
                error=str(e),
            )
            raise
    
    async def create_container(self) -> str:
        """Create sandbox container"""
        if not self._client:
            await self.initialize()
        
        try:
            self._container = self._client.containers.create(
                image=self.config.image,
                detach=True,
                network_mode=self.config.network_mode,
                mem_limit=self.config.memory_limit,
                cpu_quota=self.config.cpu_quota,
                read_only=self.config.read_only,
                tmpfs=self.config.tmpfs,
                volumes=self.config.volumes,
                environment=self.config.environment,
                labels={
                    "glasseye.agent_id": self.agent_id,
                    "glasseye.created_at": datetime.utcnow().isoformat(),
                },
            )
            
            self.container_id = self._container.id
            
            audit.log_security_event(
                severity="info",
                event_category="sandbox_created",
                description="Sandbox container created",
                source=self.agent_id,
                metadata={"container_id": self.container_id},
            )
            
            logger.info(
                "Sandbox container created",
                agent_id=self.agent_id,
                container_id=self.container_id,
            )
            
            return self.container_id
            
        except Exception as e:
            logger.error(
                "Failed to create container",
                agent_id=self.agent_id,
                error=str(e),
            )
            raise
    
    async def start(self) -> None:
        """Start sandbox container"""
        if not self._container:
            await self.create_container()
        
        try:
            self._container.start()
            
            logger.info(
                "Sandbox started",
                agent_id=self.agent_id,
                container_id=self.container_id,
            )
            
        except Exception as e:
            logger.error(
                "Failed to start sandbox",
                agent_id=self.agent_id,
                error=str(e),
            )
            raise
    
    async def execute(
        self,
        command: List[str],
        timeout: int = 300,
    ) -> Dict[str, Any]:
        """Execute command in sandbox"""
        if not self._container:
            raise RuntimeError("Container not created")
        
        try:
            exec_result = self._container.exec_run(
                command,
                demux=True,
            )
            
            stdout = exec_result.output[0].decode() if exec_result.output[0] else ""
            stderr = exec_result.output[1].decode() if exec_result.output[1] else ""
            
            audit.log_agent_action(
                agent_id=self.agent_id,
                action="sandbox_execute",
                target=" ".join(command),
                result="success" if exec_result.exit_code == 0 else "failed",
                metadata={
                    "exit_code": exec_result.exit_code,
                    "command": command,
                },
            )
            
            return {
                "exit_code": exec_result.exit_code,
                "stdout": stdout,
                "stderr": stderr,
            }
            
        except Exception as e:
            logger.error(
                "Sandbox execution error",
                agent_id=self.agent_id,
                command=command,
                error=str(e),
            )
            raise
    
    async def stop(self) -> None:
        """Stop sandbox container"""
        if self._container:
            try:
                self._container.stop(timeout=10)
                logger.info(
                    "Sandbox stopped",
                    agent_id=self.agent_id,
                    container_id=self.container_id,
                )
            except Exception as e:
                logger.error(
                    "Failed to stop sandbox",
                    agent_id=self.agent_id,
                    error=str(e),
                )
    
    async def destroy(self) -> None:
        """Destroy sandbox container"""
        await self.stop()
        
        if self._container:
            try:
                self._container.remove(force=True)
                
                audit.log_security_event(
                    severity="info",
                    event_category="sandbox_destroyed",
                    description="Sandbox container destroyed",
                    source=self.agent_id,
                    metadata={"container_id": self.container_id},
                )
                
                logger.info(
                    "Sandbox destroyed",
                    agent_id=self.agent_id,
                    container_id=self.container_id,
                )
                
            except Exception as e:
                logger.error(
                    "Failed to destroy sandbox",
                    agent_id=self.agent_id,
                    error=str(e),
                )
    
    def get_stats(self) -> Optional[Dict[str, Any]]:
        """Get container statistics"""
        if not self._container:
            return None
        
        try:
            stats = self._container.stats(stream=False)
            return stats
        except Exception as e:
            logger.error(
                "Failed to get sandbox stats",
                agent_id=self.agent_id,
                error=str(e),
            )
            return None


class SandboxManager:
    """Manage multiple sandboxes"""
    
    def __init__(self, max_sandboxes: int = 10):
        self.max_sandboxes = max_sandboxes
        self._sandboxes: Dict[str, Sandbox] = {}
    
    async def create_sandbox(
        self,
        agent_id: str,
        config: Optional[SandboxConfig] = None,
    ) -> Sandbox:
        """Create a new sandbox"""
        if len(self._sandboxes) >= self.max_sandboxes:
            raise RuntimeError(f"Maximum sandboxes ({self.max_sandboxes}) reached")
        
        sandbox = Sandbox(agent_id, config)
        await sandbox.initialize()
        await sandbox.create_container()
        
        self._sandboxes[agent_id] = sandbox
        
        return sandbox
    
    async def destroy_sandbox(self, agent_id: str) -> None:
        """Destroy a sandbox"""
        sandbox = self._sandboxes.get(agent_id)
        if sandbox:
            await sandbox.destroy()
            del self._sandboxes[agent_id]
    
    def get_sandbox(self, agent_id: str) -> Optional[Sandbox]:
        """Get sandbox by agent ID"""
        return self._sandboxes.get(agent_id)
    
    async def cleanup_all(self) -> None:
        """Destroy all sandboxes"""
        for agent_id in list(self._sandboxes.keys()):
            await self.destroy_sandbox(agent_id)
