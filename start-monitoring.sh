#!/bin/bash

# Glasseye AI OS Monitoring System - Quick Start Script

echo "==================================================================="
echo "  Glasseye AI OS - Monitoring & Analytics Dashboard"
echo "==================================================================="
echo ""

# Check if Redis is running
echo "[1/4] Checking Redis..."
if ! redis-cli ping > /dev/null 2>&1; then
    echo "❌ Redis is not running. Starting Redis..."
    redis-server --daemonize yes
    sleep 2
    if redis-cli ping > /dev/null 2>&1; then
        echo "✅ Redis started successfully"
    else
        echo "❌ Failed to start Redis. Please install and start Redis manually."
        exit 1
    fi
else
    echo "✅ Redis is running"
fi

# Check Python dependencies
echo ""
echo "[2/4] Checking Python dependencies..."
cd /home/x/GlassseyeOS/dashboard

if ! python3 -c "import flask" 2>/dev/null; then
    echo "📦 Installing dependencies..."
    pip install -q -r requirements.txt
    echo "✅ Dependencies installed"
else
    echo "✅ Dependencies already installed"
fi

# Verify monitoring module
echo ""
echo "[3/4] Verifying monitoring module..."
cd /home/x/GlassseyeOS
if python3 -c "from core.monitoring import MonitoringSystem" 2>/dev/null; then
    echo "✅ Monitoring module ready"
else
    echo "❌ Monitoring module not found"
    exit 1
fi

# Start the dashboard
echo ""
echo "[4/4] Starting dashboard..."
echo ""
echo "🚀 Launching Glasseye Monitoring Dashboard..."
echo "   Dashboard: http://localhost:5000"
echo "   API: http://localhost:5000/api/health"
echo "   Prometheus: http://localhost:5000/api/prometheus"
echo ""
echo "Press Ctrl+C to stop the dashboard"
echo ""

cd /home/x/GlassseyeOS/dashboard
python3 app.py
