# Quick Start Guide

## Installation

1. **Clone or navigate to GlassseyeOS directory**
```bash
cd /home/x/GlassseyeOS
```

2. **Run setup script**
```bash
./scripts/setup.sh
```

3. **Configure environment**
```bash
# Edit .env with your settings
nano .env
```

## Basic Usage

### Start Glasseye OS
```bash
# Activate virtual environment
source venv/bin/activate

# Start the system
glasseye start
```

### Check System Health
```bash
glasseye health
```

### Initialize Configuration
```bash
glasseye init --output config/custom.yaml
```

## Using the API

### Start System Programmatically
```python
import asyncio
from glasseye_os import GlasseyeOS

async def main():
    # Create OS instance
    os_instance = GlasseyeOS()
    
    # Start all components
    await os_instance.start()
    
    # Get system status
    status = os_instance.get_status()
    print(status)
    
    # Run forever
    await os_instance.run_forever()

asyncio.run(main())
```

### Register Custom Agent
```python
from glasseye_os.core.agents.lifecycle import Agent

class MyAgent(Agent):
    async def execute(self):
        # Your agent logic
        pass

# Register the agent
agent = MyAgent(name="my-custom-agent")
agent_id = await os_instance.agent_registry.register_agent(agent)
```

### Submit Tasks
```python
from glasseye_os.core.orchestration.tasks import TaskPriority

async def my_task(target):
    # Task logic
    return f"Scanned {target}"

# Submit task
task_id = os_instance.orchestrator.submit_task(
    my_task,
    "example.com",
    name="scan-example",
    priority=TaskPriority.HIGH
)
```

### Use Message Bus
```python
# Subscribe to messages
async def handle_finding(message):
    print(f"New finding: {message.data}")

await os_instance.message_bus.subscribe("security-findings", handle_finding)

# Publish message
await os_instance.message_bus.publish(
    "security-findings",
    {"severity": "high", "description": "SQL injection found"}
)
```

### Allocate Resources
```python
from glasseye_os.core.resources import ResourceType

# Allocate CPU resources
allocation_id = await os_instance.resource_manager.allocate(
    agent_id="agent-123",
    resource_type=ResourceType.CPU,
    amount=10.0
)

# Release resources
await os_instance.resource_manager.release(allocation_id)
```

### Use Sandbox
```python
from glasseye_os.core.sandbox import SandboxConfig

# Create sandbox
sandbox = await os_instance.sandbox_manager.create_sandbox(
    agent_id="agent-123",
    config=SandboxConfig(
        image="python:3.11-slim",
        memory_limit="512m"
    )
)

# Execute in sandbox
await sandbox.start()
result = await sandbox.execute(["python", "-c", "print('Hello from sandbox')"])
print(result["stdout"])

# Cleanup
await sandbox.destroy()
```

## Docker Deployment

### Using Docker Compose
```bash
# Start all services
docker-compose up -d

# Check logs
docker-compose logs -f glasseye

# Stop services
docker-compose down
```

### Manual Docker Build
```bash
# Build image
docker build -t glasseye-os:latest .

# Run container
docker run -d \
  --name glasseye \
  -p 9090:9090 \
  -v $(pwd)/data:/app/data \
  -v /var/run/docker.sock:/var/run/docker.sock \
  glasseye-os:latest
```

## Monitoring

### Prometheus Metrics
Access metrics at: `http://localhost:9090/metrics`

Available metrics:
- `glasseye_cpu_usage_percent`
- `glasseye_memory_usage_percent`
- `glasseye_active_agents`
- `glasseye_tasks_queued`
- `glasseye_tasks_running`

### Grafana Dashboards
Access Grafana at: `http://localhost:3000`
- Username: `admin`
- Password: `admin`

## Troubleshooting

### Redis Connection Issues
```bash
# Check Redis is running
redis-cli ping

# Start Redis
redis-server --daemonize yes
```

### Docker Permission Issues
```bash
# Add user to docker group
sudo usermod -aG docker $USER

# Restart session
newgrp docker
```

### Health Check Failures
```bash
# Run health check
glasseye health

# Check logs
tail -f data/logs/glasseye.log
```

## Next Steps

1. **Create custom agents** - See `agents/` directory for examples
2. **Build plugins** - See `plugins/` directory for examples
3. **Configure monitoring** - Set up Prometheus and Grafana
4. **Read architecture docs** - See `docs/ARCHITECTURE.md`
5. **Run tests** - `pytest tests/ -v`

## Support

For issues, questions, or contributions, see the main README.md
