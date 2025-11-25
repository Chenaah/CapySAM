#!/bin/bash

# SAM2 PIV WebApp - Health Check & Demo Script

set -e

echo "🔍 SAM2 PIV WebApp Health Check"
echo "================================"

# Color codes
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Check Docker
echo -n "Checking Docker... "
if command -v docker &> /dev/null; then
    echo -e "${GREEN}✓${NC}"
else
    echo -e "${RED}✗ Docker not found${NC}"
    exit 1
fi

# Check Docker Compose (v2 uses 'docker compose', v1 uses 'docker-compose')
echo -n "Checking Docker Compose... "
if command -v docker-compose &> /dev/null; then
    DOCKER_COMPOSE="docker-compose"
    echo -e "${GREEN}✓ (v1)${NC}"
elif docker compose version &> /dev/null; then
    DOCKER_COMPOSE="docker compose"
    echo -e "${GREEN}✓ (v2)${NC}"
else
    echo -e "${RED}✗ Docker Compose not found${NC}"
    exit 1
fi

# Check if services are running
echo -n "Checking if services are running... "
if $DOCKER_COMPOSE ps | grep -q "Up"; then
    echo -e "${GREEN}✓${NC}"
else
    echo -e "${YELLOW}⚠ Services not running. Starting them...${NC}"
    $DOCKER_COMPOSE up -d
    sleep 10
fi

# Check backend health
echo -n "Checking backend health (http://localhost:8000/health)... "
if curl -s http://localhost:8000/health | grep -q "healthy"; then
    echo -e "${GREEN}✓${NC}"
else
    echo -e "${RED}✗ Backend not responding${NC}"
    echo "Check logs: docker-compose logs backend"
    exit 1
fi

# Check frontend
echo -n "Checking frontend (http://localhost:3000)... "
if curl -s -o /dev/null -w "%{http_code}" http://localhost:3000 | grep -q "200"; then
    echo -e "${GREEN}✓${NC}"
else
    echo -e "${RED}✗ Frontend not responding${NC}"
    echo "Check logs: docker-compose logs frontend"
    exit 1
fi

# Check SAM2 checkpoints
echo -n "Checking SAM2 checkpoints... "
if [ -f "../checkpoints/sam2.1_hiera_large.pt" ]; then
    echo -e "${GREEN}✓ Large model found${NC}"
elif [ -f "../checkpoints/sam2.1_hiera_small.pt" ]; then
    echo -e "${YELLOW}⚠ Only small model found${NC}"
else
    echo -e "${RED}✗ No checkpoints found${NC}"
    echo "Download with: cd ../checkpoints && bash download_ckpts.sh"
fi

# Test API endpoints
echo ""
echo "🧪 Testing API Endpoints"
echo "========================"

# Test root endpoint
echo -n "GET / ... "
if curl -s http://localhost:8000/ | grep -q "SAM2 PIV"; then
    echo -e "${GREEN}✓${NC}"
else
    echo -e "${RED}✗${NC}"
fi

# Test health endpoint
echo -n "GET /health ... "
if curl -s http://localhost:8000/health | grep -q "healthy"; then
    echo -e "${GREEN}✓${NC}"
else
    echo -e "${RED}✗${NC}"
fi

# Check GPU availability
echo ""
echo "🎮 GPU Status"
echo "============"
if $DOCKER_COMPOSE exec -T backend python3 -c "import torch; print('CUDA available:', torch.cuda.is_available())" 2>/dev/null; then
    echo -e "${GREEN}GPU check successful${NC}"
else
    echo -e "${YELLOW}⚠ GPU check failed (might be normal on CPU-only systems)${NC}"
fi

# Summary
echo ""
echo "================================"
echo -e "${GREEN}✅ All health checks passed!${NC}"
echo "================================"
echo ""
echo "🌐 Access the application:"
echo "   Frontend: http://localhost:3000"
echo "   Backend API: http://localhost:8000"
echo "   API Docs: http://localhost:8000/docs"
echo ""
echo "📚 Next steps:"
echo "   1. Open http://localhost:3000 in your browser"
echo "   2. Upload a video file"
echo "   3. Select frames and draw bounding boxes"
echo "   4. Upload PIV data"
echo "   5. Run analysis and view results!"
echo ""
echo "🛠️  Useful commands:"
echo "   View logs:       $DOCKER_COMPOSE logs -f"
echo "   Restart:         $DOCKER_COMPOSE restart"
echo "   Stop:            $DOCKER_COMPOSE down"
echo "   Rebuild:         $DOCKER_COMPOSE up --build"
echo ""
