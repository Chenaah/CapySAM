#!/bin/bash

# Stop SAM2 PIV WebApp Development Servers

WEBAPP_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
LOG_DIR="$WEBAPP_DIR/logs"

echo "🛑 Stopping SAM2 PIV WebApp..."

# Stop backend
if [ -f "$LOG_DIR/backend.pid" ]; then
    BACKEND_PID=$(cat "$LOG_DIR/backend.pid")
    if ps -p $BACKEND_PID > /dev/null 2>&1; then
        echo "Stopping backend (PID: $BACKEND_PID)..."
        kill $BACKEND_PID
        rm "$LOG_DIR/backend.pid"
    else
        echo "Backend not running"
        rm "$LOG_DIR/backend.pid"
    fi
else
    echo "Backend PID file not found"
fi

# Stop frontend
if [ -f "$LOG_DIR/frontend.pid" ]; then
    FRONTEND_PID=$(cat "$LOG_DIR/frontend.pid")
    if ps -p $FRONTEND_PID > /dev/null 2>&1; then
        echo "Stopping frontend (PID: $FRONTEND_PID)..."
        kill $FRONTEND_PID
        rm "$LOG_DIR/frontend.pid"
    else
        echo "Frontend not running"
        rm "$LOG_DIR/frontend.pid"
    fi
else
    echo "Frontend PID file not found"
fi

# Also kill any stray node processes for this project
pkill -f "node.*react-scripts" 2>/dev/null || true
pkill -f "uvicorn app.main" 2>/dev/null || true

echo "✓ Services stopped"
