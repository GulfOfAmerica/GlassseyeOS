"""Configuration management for Glasseye OS"""

import os
from pathlib import Path
from typing import Any, Dict, Optional
from pydantic import BaseModel, Field, validator
from dotenv import load_dotenv
import yaml


class RedisConfig(BaseModel):
    """Redis configuration"""
    host: str = Field(default="localhost")
    port: int = Field(default=6379)
    db: int = Field(default=0)
    password: Optional[str] = Field(default=None)
    max_connections: int = Field(default=50)


class PostgresConfig(BaseModel):
    """PostgreSQL configuration"""
    host: str = Field(default="localhost")
    port: int = Field(default=5432)
    database: str = Field(default="glasseye_os")
    user: str = Field(default="glasseye")
    password: str = Field(default="changeme")
    max_connections: int = Field(default=20)


class ResourceLimits(BaseModel):
    """Resource limitation configuration"""
    max_cpu_percent: float = Field(default=80.0, ge=0, le=100)
    max_memory_percent: float = Field(default=80.0, ge=0, le=100)
    max_disk_percent: float = Field(default=90.0, ge=0, le=100)
    max_agents: int = Field(default=10, ge=1)
    max_concurrent_tasks: int = Field(default=50, ge=1)


class SecurityConfig(BaseModel):
    """Security configuration"""
    sandbox_enabled: bool = Field(default=True)
    network_isolation: bool = Field(default=True)
    audit_log_enabled: bool = Field(default=True)
    allowed_networks: list[str] = Field(default_factory=lambda: ["127.0.0.1/8"])


class MonitoringConfig(BaseModel):
    """Monitoring configuration"""
    prometheus_port: int = Field(default=9090)
    metrics_enabled: bool = Field(default=True)
    health_check_interval: int = Field(default=30)
    alert_threshold_cpu: float = Field(default=90.0)
    alert_threshold_memory: float = Field(default=90.0)


class TaskConfig(BaseModel):
    """Task orchestration configuration"""
    queue_size: int = Field(default=1000)
    task_timeout: int = Field(default=3600)
    retry_max_attempts: int = Field(default=3)
    retry_backoff_factor: float = Field(default=2.0)
    priority_levels: int = Field(default=5)


class LoggingConfig(BaseModel):
    """Logging configuration"""
    level: str = Field(default="INFO")
    log_file: str = Field(default="data/logs/glasseye.log")
    json_format: bool = Field(default=True)
    rotation_size: str = Field(default="100MB")
    retention_days: int = Field(default=30)


class GlasseyeConfig(BaseModel):
    """Main Glasseye OS configuration"""
    redis: RedisConfig = Field(default_factory=RedisConfig)
    postgres: PostgresConfig = Field(default_factory=PostgresConfig)
    resources: ResourceLimits = Field(default_factory=ResourceLimits)
    security: SecurityConfig = Field(default_factory=SecurityConfig)
    monitoring: MonitoringConfig = Field(default_factory=MonitoringConfig)
    tasks: TaskConfig = Field(default_factory=TaskConfig)
    logging: LoggingConfig = Field(default_factory=LoggingConfig)
    
    base_dir: Path = Field(default_factory=lambda: Path("/home/x/GlassseyeOS"))
    
    @validator("base_dir", pre=True)
    def validate_base_dir(cls, v: Any) -> Path:
        """Validate base directory exists"""
        path = Path(v)
        if not path.exists():
            path.mkdir(parents=True, exist_ok=True)
        return path
    
    @classmethod
    def from_env(cls, env_file: Optional[Path] = None) -> "GlasseyeConfig":
        """Load configuration from environment variables"""
        if env_file and env_file.exists():
            load_dotenv(env_file)
        elif Path(".env").exists():
            load_dotenv(".env")
        
        return cls(
            redis=RedisConfig(
                host=os.getenv("REDIS_HOST", "localhost"),
                port=int(os.getenv("REDIS_PORT", "6379")),
                db=int(os.getenv("REDIS_DB", "0")),
                password=os.getenv("REDIS_PASSWORD"),
            ),
            postgres=PostgresConfig(
                host=os.getenv("POSTGRES_HOST", "localhost"),
                port=int(os.getenv("POSTGRES_PORT", "5432")),
                database=os.getenv("POSTGRES_DB", "glasseye_os"),
                user=os.getenv("POSTGRES_USER", "glasseye"),
                password=os.getenv("POSTGRES_PASSWORD", "changeme"),
            ),
            resources=ResourceLimits(
                max_cpu_percent=float(os.getenv("MAX_CPU_PERCENT", "80")),
                max_memory_percent=float(os.getenv("MAX_MEMORY_PERCENT", "80")),
                max_disk_percent=float(os.getenv("MAX_DISK_PERCENT", "90")),
                max_agents=int(os.getenv("MAX_AGENTS", "10")),
                max_concurrent_tasks=int(os.getenv("MAX_CONCURRENT_TASKS", "50")),
            ),
            security=SecurityConfig(
                sandbox_enabled=os.getenv("SANDBOX_ENABLED", "true").lower() == "true",
                network_isolation=os.getenv("NETWORK_ISOLATION", "true").lower() == "true",
                audit_log_enabled=os.getenv("AUDIT_LOG_ENABLED", "true").lower() == "true",
            ),
            monitoring=MonitoringConfig(
                prometheus_port=int(os.getenv("PROMETHEUS_PORT", "9090")),
                metrics_enabled=os.getenv("METRICS_ENABLED", "true").lower() == "true",
                health_check_interval=int(os.getenv("HEALTH_CHECK_INTERVAL", "30")),
            ),
            tasks=TaskConfig(
                queue_size=int(os.getenv("TASK_QUEUE_SIZE", "1000")),
                task_timeout=int(os.getenv("TASK_TIMEOUT", "3600")),
                retry_max_attempts=int(os.getenv("RETRY_MAX_ATTEMPTS", "3")),
                retry_backoff_factor=float(os.getenv("RETRY_BACKOFF_FACTOR", "2.0")),
            ),
            logging=LoggingConfig(
                level=os.getenv("LOG_LEVEL", "INFO"),
                log_file=os.getenv("LOG_FILE", "data/logs/glasseye.log"),
            ),
        )
    
    @classmethod
    def from_yaml(cls, yaml_file: Path) -> "GlasseyeConfig":
        """Load configuration from YAML file"""
        with open(yaml_file, "r") as f:
            data = yaml.safe_load(f)
        return cls(**data)
    
    def to_yaml(self, yaml_file: Path) -> None:
        """Save configuration to YAML file"""
        with open(yaml_file, "w") as f:
            yaml.dump(self.model_dump(), f, default_flow_style=False)
