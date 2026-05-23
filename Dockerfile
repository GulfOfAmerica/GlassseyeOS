FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    docker.io \
    redis-tools \
    postgresql-client \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements
COPY pyproject.toml setup.py ./

# Install Python dependencies
RUN pip install --no-cache-dir -e .

# Copy application code
COPY glasseye_os/ ./glasseye_os/
COPY agents/ ./agents/
COPY plugins/ ./plugins/
COPY config/ ./config/

# Create data directories
RUN mkdir -p data/logs data/state data/cache

# Expose ports
EXPOSE 9090

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD python -c "from glasseye_os.core.monitoring.health import HealthMonitor; import asyncio; m = HealthMonitor(); asyncio.run(m.check_system_health())" || exit 1

# Run Glasseye OS
CMD ["glasseye", "start"]
