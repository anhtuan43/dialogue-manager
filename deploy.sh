#!/bin/bash

# Deploy script for Dialogue Manager

echo "🚀 Deploying Dialogue Manager..."

# Create data directory
mkdir -p data

# Stop existing containers
echo "Stopping existing containers..."
docker-compose down

# Build and start containers
echo "Building and starting containers..."
docker-compose up --build -d

# Wait for services to be ready
echo "Waiting for services to start..."
sleep 10

# Check if services are running
if docker-compose ps | grep -q "Up"; then
    echo "✅ Services are running!"
    echo "🌐 Application available at: http://localhost"
    echo "📊 API available at: http://localhost/api"
    echo "🔍 Health check: http://localhost/health"
else
    echo "❌ Failed to start services"
    docker-compose logs
    exit 1
fi

# Show logs
echo "📝 Recent logs:"
docker-compose logs --tail=20