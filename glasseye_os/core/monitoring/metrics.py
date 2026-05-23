"""Prometheus metrics for monitoring"""

from prometheus_client import Counter, Gauge, Histogram, Summary, CollectorRegistry
from typing import Optional


class MetricsCollector:
    """Collect and expose Prometheus metrics"""
    
    def __init__(self, registry: Optional[CollectorRegistry] = None):
        self.registry = registry or CollectorRegistry()
        
        # System metrics
        self.cpu_usage = Gauge(
            "glasseye_cpu_usage_percent",
            "CPU usage percentage",
            registry=self.registry
        )
        self.memory_usage = Gauge(
            "glasseye_memory_usage_percent",
            "Memory usage percentage",
            registry=self.registry
        )
        self.disk_usage = Gauge(
            "glasseye_disk_usage_percent",
            "Disk usage percentage",
            registry=self.registry
        )
        
        # Agent metrics
        self.active_agents = Gauge(
            "glasseye_active_agents",
            "Number of active agents",
            registry=self.registry
        )
        self.agent_spawns = Counter(
            "glasseye_agent_spawns_total",
            "Total number of agent spawns",
            ["agent_type"],
            registry=self.registry
        )
        self.agent_failures = Counter(
            "glasseye_agent_failures_total",
            "Total number of agent failures",
            ["agent_type", "reason"],
            registry=self.registry
        )
        
        # Task metrics
        self.tasks_queued = Gauge(
            "glasseye_tasks_queued",
            "Number of queued tasks",
            registry=self.registry
        )
        self.tasks_running = Gauge(
            "glasseye_tasks_running",
            "Number of running tasks",
            registry=self.registry
        )
        self.tasks_completed = Counter(
            "glasseye_tasks_completed_total",
            "Total completed tasks",
            ["status"],
            registry=self.registry
        )
        self.task_duration = Histogram(
            "glasseye_task_duration_seconds",
            "Task execution duration",
            ["task_type"],
            registry=self.registry
        )
        
        # Resource metrics
        self.resource_allocations = Counter(
            "glasseye_resource_allocations_total",
            "Total resource allocations",
            ["resource_type"],
            registry=self.registry
        )
        self.quota_violations = Counter(
            "glasseye_quota_violations_total",
            "Total quota violations",
            ["resource_type"],
            registry=self.registry
        )
        
        # Message queue metrics
        self.messages_published = Counter(
            "glasseye_messages_published_total",
            "Total messages published",
            ["channel"],
            registry=self.registry
        )
        self.messages_consumed = Counter(
            "glasseye_messages_consumed_total",
            "Total messages consumed",
            ["channel"],
            registry=self.registry
        )
        
        # API metrics
        self.api_requests = Counter(
            "glasseye_api_requests_total",
            "Total API requests",
            ["endpoint", "method", "status"],
            registry=self.registry
        )
        self.api_latency = Summary(
            "glasseye_api_latency_seconds",
            "API request latency",
            ["endpoint"],
            registry=self.registry
        )
