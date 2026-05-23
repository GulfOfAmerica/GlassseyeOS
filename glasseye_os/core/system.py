"""Main Glasseye OS system"""

import asyncio
from typing import Optional
from pathlib import Path

from glasseye_os.core.config import GlasseyeConfig
from glasseye_os.core.logging import setup_logging, get_logger
from glasseye_os.core.monitoring.health import HealthMonitor
from glasseye_os.core.monitoring.metrics import MetricsCollector
from glasseye_os.core.orchestration.tasks import TaskOrchestrator
from glasseye_os.core.agents.lifecycle import AgentRegistry
from glasseye_os.core.resources import ResourceManager
from glasseye_os.core.messaging import MessageBus
from glasseye_os.core.sandbox import SandboxManager
from glasseye_os.core.plugins import PluginManager
from glasseye_os.core.self_update import SelfUpdateManager, UpdateChannel


logger = get_logger(__name__)


class GlasseyeOS:
    """Main Glasseye OS system"""
    
    def __init__(self, config: Optional[GlasseyeConfig] = None):
        self.config = config or GlasseyeConfig.from_env()
        
        setup_logging(
            log_level=self.config.logging.level,
            log_file=str(self.config.base_dir / self.config.logging.log_file),
            json_format=self.config.logging.json_format,
        )
        
        self.health_monitor = HealthMonitor(
            cpu_threshold=self.config.monitoring.alert_threshold_cpu,
            memory_threshold=self.config.monitoring.alert_threshold_memory,
            check_interval=self.config.monitoring.health_check_interval,
        )
        
        self.metrics = MetricsCollector() if self.config.monitoring.metrics_enabled else None
        
        self.orchestrator = TaskOrchestrator(
            max_concurrent_tasks=self.config.resources.max_concurrent_tasks,
            default_timeout=self.config.tasks.task_timeout,
            max_retries=self.config.tasks.retry_max_attempts,
        )
        
        self.agent_registry = AgentRegistry(
            max_agents=self.config.resources.max_agents,
        )
        
        self.resource_manager = ResourceManager(
            cpu_limit=self.config.resources.max_cpu_percent,
            memory_limit=self.config.resources.max_memory_percent,
            disk_limit=self.config.resources.max_disk_percent,
        )
        
        self.message_bus = MessageBus(
            redis_host=self.config.redis.host,
            redis_port=self.config.redis.port,
            redis_db=self.config.redis.db,
            redis_password=self.config.redis.password,
        )
        
        self.sandbox_manager = SandboxManager(
            max_sandboxes=self.config.resources.max_agents,
        ) if self.config.security.sandbox_enabled else None
        
        plugin_dirs = [self.config.base_dir / "plugins"]
        self.plugin_manager = PluginManager(plugin_dirs=plugin_dirs)
        
        self.update_manager = SelfUpdateManager(
            base_dir=self.config.base_dir,
            github_repo="glasseye/glasseye-os",
            update_channel=UpdateChannel.STABLE,
            backup_retention=5,
            check_interval=3600,
        )
        
        self._running = False
    
    async def start(self) -> None:
        """Start Glasseye OS"""
        if self._running:
            logger.warning("Glasseye OS already running")
            return
        
        logger.info("Starting Glasseye OS", version="0.1.0")
        
        try:
            await self.health_monitor.start()
            await self.orchestrator.start()
            await self.agent_registry.start()
            await self.message_bus.start()
            
            asyncio.create_task(self.update_manager.auto_update_loop())
            logger.info("Self-update system started")
            
            self._running = True
            
            logger.info("Glasseye OS started successfully")
            
        except Exception as e:
            logger.error("Failed to start Glasseye OS", error=str(e), exc_info=True)
            await self.stop()
            raise
    
    async def stop(self) -> None:
        """Stop Glasseye OS"""
        if not self._running:
            return
        
        logger.info("Stopping Glasseye OS")
        
        self._running = False
        
        await self.agent_registry.stop()
        await self.orchestrator.stop()
        await self.health_monitor.stop()
        await self.message_bus.stop()
        
        if self.sandbox_manager:
            await self.sandbox_manager.cleanup_all()
        
        logger.info("Glasseye OS stopped")
    
    async def run_forever(self) -> None:
        """Run Glasseye OS indefinitely"""
        await self.start()
        
        try:
            while self._running:
                await asyncio.sleep(1)
        except KeyboardInterrupt:
            logger.info("Received shutdown signal")
        finally:
            await self.stop()
    
    def get_status(self) -> dict:
        """Get system status"""
        return {
            "running": self._running,
            "health": self.health_monitor.get_health_report(),
            "orchestrator": self.orchestrator.get_statistics(),
            "agents": self.agent_registry.get_statistics(),
            "resources": self.resource_manager.get_statistics(),
            "message_bus": self.message_bus.get_statistics(),
        }
