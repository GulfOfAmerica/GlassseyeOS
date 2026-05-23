"""Plugin architecture for dynamic loading"""

import importlib
import importlib.util
import inspect
from typing import Dict, Any, Optional, Type, List
from pathlib import Path
from dataclasses import dataclass, field
from datetime import datetime

from glasseye_os.core.logging import get_logger


logger = get_logger(__name__)


@dataclass
class PluginMetadata:
    """Plugin metadata"""
    name: str
    version: str
    description: str
    author: str
    dependencies: List[str] = field(default_factory=list)
    capabilities: List[str] = field(default_factory=list)
    config_schema: Dict[str, Any] = field(default_factory=dict)


class Plugin:
    """Base plugin class"""
    
    metadata: PluginMetadata
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        self.config = config or {}
        self._initialized = False
    
    async def initialize(self) -> None:
        """Initialize plugin"""
        self._initialized = True
        logger.info("Plugin initialized", name=self.metadata.name)
    
    async def shutdown(self) -> None:
        """Shutdown plugin"""
        self._initialized = False
        logger.info("Plugin shutdown", name=self.metadata.name)
    
    def is_initialized(self) -> bool:
        """Check if plugin is initialized"""
        return self._initialized


@dataclass
class LoadedPlugin:
    """Loaded plugin information"""
    plugin_class: Type[Plugin]
    instance: Optional[Plugin]
    metadata: PluginMetadata
    loaded_at: datetime = field(default_factory=datetime.utcnow)
    enabled: bool = True


class PluginManager:
    """Manage plugins"""
    
    def __init__(self, plugin_dirs: Optional[List[Path]] = None):
        self.plugin_dirs = plugin_dirs or []
        self._plugins: Dict[str, LoadedPlugin] = {}
        self._plugin_instances: Dict[str, Plugin] = {}
    
    def discover_plugins(self) -> List[str]:
        """Discover available plugins"""
        discovered = []
        
        for plugin_dir in self.plugin_dirs:
            if not plugin_dir.exists():
                continue
            
            for plugin_file in plugin_dir.glob("*.py"):
                if plugin_file.name.startswith("_"):
                    continue
                
                plugin_name = plugin_file.stem
                discovered.append(plugin_name)
                
                logger.info(
                    "Plugin discovered",
                    name=plugin_name,
                    path=str(plugin_file),
                )
        
        return discovered
    
    def load_plugin(self, plugin_name: str, plugin_path: Optional[Path] = None) -> bool:
        """Load a plugin"""
        if plugin_name in self._plugins:
            logger.warning("Plugin already loaded", name=plugin_name)
            return True
        
        try:
            if plugin_path:
                spec = importlib.util.spec_from_file_location(plugin_name, plugin_path)
                if not spec or not spec.loader:
                    raise ImportError(f"Cannot load plugin from {plugin_path}")
                module = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(module)
            else:
                module = importlib.import_module(f"plugins.{plugin_name}")
            
            plugin_classes = [
                obj for name, obj in inspect.getmembers(module)
                if inspect.isclass(obj) and issubclass(obj, Plugin) and obj != Plugin
            ]
            
            if not plugin_classes:
                raise ValueError(f"No plugin class found in {plugin_name}")
            
            plugin_class = plugin_classes[0]
            
            if not hasattr(plugin_class, "metadata"):
                raise ValueError(f"Plugin {plugin_name} missing metadata")
            
            loaded_plugin = LoadedPlugin(
                plugin_class=plugin_class,
                instance=None,
                metadata=plugin_class.metadata,
            )
            
            self._plugins[plugin_name] = loaded_plugin
            
            logger.info(
                "Plugin loaded",
                name=plugin_name,
                version=loaded_plugin.metadata.version,
            )
            
            return True
            
        except Exception as e:
            logger.error(
                "Failed to load plugin",
                name=plugin_name,
                error=str(e),
                exc_info=True,
            )
            return False
    
    async def enable_plugin(
        self,
        plugin_name: str,
        config: Optional[Dict[str, Any]] = None,
    ) -> bool:
        """Enable a plugin"""
        loaded_plugin = self._plugins.get(plugin_name)
        if not loaded_plugin:
            logger.error("Plugin not found", name=plugin_name)
            return False
        
        try:
            instance = loaded_plugin.plugin_class(config)
            await instance.initialize()
            
            loaded_plugin.instance = instance
            loaded_plugin.enabled = True
            self._plugin_instances[plugin_name] = instance
            
            logger.info("Plugin enabled", name=plugin_name)
            return True
            
        except Exception as e:
            logger.error(
                "Failed to enable plugin",
                name=plugin_name,
                error=str(e),
                exc_info=True,
            )
            return False
    
    async def disable_plugin(self, plugin_name: str) -> bool:
        """Disable a plugin"""
        loaded_plugin = self._plugins.get(plugin_name)
        if not loaded_plugin or not loaded_plugin.instance:
            return False
        
        try:
            await loaded_plugin.instance.shutdown()
            loaded_plugin.instance = None
            loaded_plugin.enabled = False
            
            if plugin_name in self._plugin_instances:
                del self._plugin_instances[plugin_name]
            
            logger.info("Plugin disabled", name=plugin_name)
            return True
            
        except Exception as e:
            logger.error(
                "Failed to disable plugin",
                name=plugin_name,
                error=str(e),
                exc_info=True,
            )
            return False
    
    def get_plugin(self, plugin_name: str) -> Optional[Plugin]:
        """Get plugin instance"""
        return self._plugin_instances.get(plugin_name)
    
    def list_plugins(self) -> List[Dict[str, Any]]:
        """List all loaded plugins"""
        return [
            {
                "name": name,
                "version": loaded.metadata.version,
                "description": loaded.metadata.description,
                "enabled": loaded.enabled,
                "loaded_at": loaded.loaded_at.isoformat(),
            }
            for name, loaded in self._plugins.items()
        ]
    
    async def reload_plugin(self, plugin_name: str) -> bool:
        """Reload a plugin"""
        if plugin_name in self._plugins:
            await self.disable_plugin(plugin_name)
            del self._plugins[plugin_name]
        
        return self.load_plugin(plugin_name)
