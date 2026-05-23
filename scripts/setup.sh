#!/usr/bin/env bash
# Setup script for Glasseye OS

set -e

echo "🔍 Setting up Glasseye AI OS..."

# Check Python version
echo "Checking Python version..."
python3 --version

# Create virtual environment
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
source venv/bin/activate

# Upgrade pip
echo "Upgrading pip..."
pip install --upgrade pip

# Install dependencies
echo "Installing dependencies..."
pip install -e ".[dev]"

# Create directories
echo "Creating directories..."
mkdir -p data/logs
mkdir -p data/state
mkdir -p data/cache
mkdir -p config
mkdir -p plugins

# Copy environment file
if [ ! -f ".env" ]; then
    echo "Creating .env file..."
    cp .env.example .env
    echo "⚠️  Please edit .env file with your configuration"
fi

# Check Docker
echo "Checking Docker..."
if command -v docker &> /dev/null; then
    echo "✅ Docker is installed"
else
    echo "⚠️  Docker not found. Install Docker for sandbox functionality."
fi

# Check Redis
echo "Checking Redis..."
if command -v redis-server &> /dev/null; then
    echo "✅ Redis is installed"
    
    # Start Redis if not running
    if ! pgrep -x "redis-server" > /dev/null; then
        echo "Starting Redis..."
        redis-server --daemonize yes
    fi
else
    echo "⚠️  Redis not found. Install Redis for message bus functionality."
fi

# Check PostgreSQL
echo "Checking PostgreSQL..."
if command -v psql &> /dev/null; then
    echo "✅ PostgreSQL is installed"
else
    echo "⚠️  PostgreSQL not found. Install PostgreSQL for state management."
fi

# Run tests
echo "Running tests..."
pytest tests/ -v

echo ""
echo "✅ Setup complete!"
echo ""
echo "Next steps:"
echo "1. Edit .env file with your configuration"
echo "2. Start Glasseye OS: glasseye start"
echo "3. Check health: glasseye health"
echo ""
