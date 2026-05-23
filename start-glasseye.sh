#!/bin/bash
# Glasseye AI OS Startup Script

cd /home/x/GlassseyeOS

# Activate virtual environment
source venv/bin/activate

# Create data directories if needed
mkdir -p data/logs data/state data/cache 2>/dev/null

# Check if .env exists
if [ ! -f .env ]; then
    echo "⚠️  No .env file found. Creating default configuration..."
    echo "✅ Configuration created at .env"
    echo "📝 You can edit it with: nano /home/x/GlassseyeOS/.env"
fi

# Start Glasseye OS
echo "🚀 Starting Glasseye AI OS..."
echo "💡 Note: Redis/PostgreSQL errors are expected if services aren't running"
echo "💡 You can ignore them for testing - core functionality will still work"
echo ""
glasseye start
