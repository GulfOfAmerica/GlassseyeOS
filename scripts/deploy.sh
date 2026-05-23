#!/usr/bin/env bash
# Deploy Glasseye OS to production

set -e

echo "🚀 Deploying Glasseye AI OS..."

# Build Docker image
echo "Building Docker image..."
docker build -t glasseye-os:latest .

# Stop existing containers
echo "Stopping existing containers..."
docker-compose down || true

# Start services
echo "Starting services..."
docker-compose up -d

# Wait for services to be ready
echo "Waiting for services..."
sleep 10

# Check health
echo "Checking health..."
docker-compose exec glasseye glasseye health

echo "✅ Deployment complete!"
