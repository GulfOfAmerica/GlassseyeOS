#!/bin/bash
# Quick start script for Glasseye API

set -e

echo "🚀 Starting Glasseye AI OS API Server"
echo "===================================="
echo ""

# Check if we're in the right directory
if [ ! -d "api" ]; then
    echo "❌ Error: Must run from GlassseyeOS root directory"
    exit 1
fi

# Install dependencies
echo "📦 Installing dependencies..."
pip install -q fastapi uvicorn websocket-client psutil pyjwt requests python-multipart 2>/dev/null || true

# Start server
echo ""
echo "✅ Dependencies installed"
echo ""
echo "🌐 Starting API server on http://localhost:8000"
echo ""
echo "📚 Documentation:"
echo "   - Swagger UI: http://localhost:8000/docs"
echo "   - ReDoc:      http://localhost:8000/redoc"
echo ""
echo "🔑 Default API key will be printed below..."
echo ""
echo "===================================="
echo ""

cd api && python server.py
