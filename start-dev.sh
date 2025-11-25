#!/bin/bash

# SAM2 PIV WebApp - Development Mode Startup (No Docker Required)

set -e

echo "🚀 Starting SAM2 PIV WebApp in Development Mode..."
echo "=================================================="

# Get the absolute path to the webapp directory
WEBAPP_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
BACKEND_DIR="$WEBAPP_DIR/backend"
FRONTEND_DIR="$WEBAPP_DIR/frontend"

# Check Python
echo -n "Checking Python... "
if command -v python3 &> /dev/null; then
    PYTHON_VERSION=$(python3 --version | cut -d' ' -f2)
    echo "✓ (version $PYTHON_VERSION)"
else
    echo "✗ Python 3 not found"
    exit 1
fi

# Check Node.js
echo -n "Checking Node.js... "
if command -v node &> /dev/null; then
    NODE_VERSION=$(node --version)
    echo "✓ (version $NODE_VERSION)"
else
    echo "✗ Node.js not found. Please install Node.js 18+"
    exit 1
fi

# Check npm
echo -n "Checking npm... "
if command -v npm &> /dev/null; then
    NPM_VERSION=$(npm --version)
    echo "✓ (version $NPM_VERSION)"
else
    echo "✗ npm not found"
    exit 1
fi

# Check SAM2 checkpoints
echo -n "Checking SAM2 checkpoints... "
if [ -f "$WEBAPP_DIR/../checkpoints/sam2.1_hiera_large.pt" ]; then
    echo "✓ Large model found"
elif [ -f "$WEBAPP_DIR/../checkpoints/sam2.1_hiera_small.pt" ]; then
    echo "⚠ Only small model found"
else
    echo "✗ No checkpoints found"
    echo "  Download with: cd $WEBAPP_DIR/../checkpoints && bash download_ckpts.sh"
    exit 1
fi

echo ""
echo "=========================================="
echo "Setting up Backend..."
echo "=========================================="

cd "$BACKEND_DIR"

# Activate conda sam environment
echo "Activating conda 'sam' environment..."
eval "$(conda shell.bash hook)"
conda activate sam

# Install additional backend dependencies (if not already in sam env)
echo "Installing backend web dependencies..."
pip install -q fastapi uvicorn python-multipart aiofiles 2>/dev/null || true

echo "✓ Backend setup complete (using conda sam environment)"

echo ""
echo "=========================================="
echo "Setting up Frontend..."
echo "=========================================="

cd "$FRONTEND_DIR"

# Install frontend dependencies
if [ ! -d "node_modules" ]; then
    echo "Installing frontend dependencies (this may take a few minutes)..."
    npm install
else
    echo "Frontend dependencies already installed"
fi

echo "✓ Frontend setup complete"

echo ""
echo "=========================================="
echo "🎬 Starting Services..."
echo "=========================================="

# Create log directory
LOG_DIR="$WEBAPP_DIR/logs"
mkdir -p "$LOG_DIR"

# Start backend in background
echo "Starting backend server on http://localhost:8000 ..."
cd "$BACKEND_DIR"
eval "$(conda shell.bash hook)"
conda activate sam
nohup uvicorn app.main:app --host 0.0.0.0 --port 8000 > "$LOG_DIR/backend.log" 2>&1 &
BACKEND_PID=$!
echo $BACKEND_PID > "$LOG_DIR/backend.pid"
echo "  Backend PID: $BACKEND_PID"

# Wait for backend to start
echo "Waiting for backend to start..."
for i in {1..30}; do
    if curl -s http://localhost:8000/health > /dev/null 2>&1; then
        echo "✓ Backend is running"
        break
    fi
    sleep 1
    if [ $i -eq 30 ]; then
        echo "✗ Backend failed to start. Check logs: $LOG_DIR/backend.log"
        kill $BACKEND_PID 2>/dev/null || true
        exit 1
    fi
done

# Start frontend in background
echo "Starting frontend server on http://localhost:3000 ..."
cd "$FRONTEND_DIR"
nohup npm start > "$LOG_DIR/frontend.log" 2>&1 &
FRONTEND_PID=$!
echo $FRONTEND_PID > "$LOG_DIR/frontend.pid"
echo "  Frontend PID: $FRONTEND_PID"

echo ""
echo "=========================================="
echo "🎉 SAM2 PIV WebApp is running!"
echo "=========================================="
echo ""
echo "🌐 Access the application:"
echo "   Frontend: http://localhost:3000"
echo "   Backend:  http://localhost:8000"
echo "   API Docs: http://localhost:8000/docs"
echo ""
echo "📋 Process IDs:"
echo "   Backend:  $BACKEND_PID"
echo "   Frontend: $FRONTEND_PID"
echo ""
echo "📝 Logs:"
echo "   Backend:  $LOG_DIR/backend.log"
echo "   Frontend: $LOG_DIR/frontend.log"
echo ""
echo "🛑 To stop the services, run:"
echo "   $WEBAPP_DIR/stop-dev.sh"
echo ""
echo "💡 Or manually:"
echo "   kill $BACKEND_PID $FRONTEND_PID"
echo ""
echo "Waiting for frontend to start (this may take a minute)..."
echo "Once you see 'Compiled successfully!', open http://localhost:3000"
echo ""

# Follow frontend logs
tail -f "$LOG_DIR/frontend.log"
