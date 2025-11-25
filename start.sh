#!/bin/bash

# SAM2 PIV WebApp Startup Script

set -e

echo "🚀 Starting SAM2 PIV Analysis WebApp..."

# Check if Docker is installed
if ! command -v docker &> /dev/null; then
    echo "❌ Docker is not installed. Please install Docker first."
    exit 1
fi

# Check if Docker Compose is installed (v2 uses 'docker compose', v1 uses 'docker-compose')
if command -v docker-compose &> /dev/null; then
    DOCKER_COMPOSE="docker-compose"
elif docker compose version &> /dev/null; then
    DOCKER_COMPOSE="docker compose"
else
    echo "❌ Docker Compose is not installed. Please install Docker Compose first."
    exit 1
fi

# Check if SAM2 checkpoints exist
if [ ! -d "../checkpoints" ]; then
    echo "❌ SAM2 checkpoints not found. Please download them first:"
    echo "   cd ../checkpoints && bash download_ckpts.sh"
    exit 1
fi

# Check for at least one checkpoint
if [ ! -f "../checkpoints/sam2.1_hiera_large.pt" ]; then
    echo "⚠️  Warning: SAM2 large model not found. Make sure you have downloaded the checkpoints."
fi

echo "✅ Prerequisites check passed"

# Build and start containers
echo "🔨 Building Docker containers..."
$DOCKER_COMPOSE build

echo "🎬 Starting services..."
$DOCKER_COMPOSE up -d

# Wait for services to be ready
echo "⏳ Waiting for services to start..."
sleep 5

# Check backend health
if curl -s http://localhost:8000/health > /dev/null; then
    echo "✅ Backend is running at http://localhost:8000"
    echo "   API Docs: http://localhost:8000/docs"
else
    echo "⚠️  Backend health check failed. Check logs: docker-compose logs backend"
fi

# Check frontend
if curl -s http://localhost:3000 > /dev/null; then
    echo "✅ Frontend is running at http://localhost:3000"
else
    echo "⚠️  Frontend health check failed. Check logs: docker-compose logs frontend"
fi

echo ""
echo "=========================================="
echo "🎉 SAM2 PIV WebApp is ready!"
echo "=========================================="
echo ""
echo "🌐 Open your browser and navigate to:"
echo "   http://localhost:3000"
echo ""
echo "📚 API Documentation available at:"
echo "   http://localhost:8000/docs"
echo ""
echo "🛠️  Useful commands:"
echo "   View logs:      $DOCKER_COMPOSE logs -f"
echo "   Stop services:  $DOCKER_COMPOSE down"
echo "   Restart:        $DOCKER_COMPOSE restart"
echo ""
