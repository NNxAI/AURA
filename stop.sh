#!/bin/bash

# AURA Project Stop Script
# This script stops both Backend and Frontend servers

echo "🛑 Stopping AURA Project..."

# Color codes
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# Read PIDs from files
if [ -f "$PROJECT_DIR/.backend.pid" ]; then
    BACKEND_PID=$(cat "$PROJECT_DIR/.backend.pid")
    if kill -0 $BACKEND_PID 2>/dev/null; then
        kill $BACKEND_PID
        echo -e "${GREEN}✓ Backend stopped (PID: $BACKEND_PID)${NC}"
    else
        echo -e "${YELLOW}⚠️  Backend not running${NC}"
    fi
    rm "$PROJECT_DIR/.backend.pid"
else
    echo -e "${YELLOW}⚠️  No backend PID file found${NC}"
fi

if [ -f "$PROJECT_DIR/.frontend.pid" ]; then
    FRONTEND_PID=$(cat "$PROJECT_DIR/.frontend.pid")
    if kill -0 $FRONTEND_PID 2>/dev/null; then
        kill $FRONTEND_PID
        echo -e "${GREEN}✓ Frontend stopped (PID: $FRONTEND_PID)${NC}"
    else
        echo -e "${YELLOW}⚠️  Frontend not running${NC}"
    fi
    rm "$PROJECT_DIR/.frontend.pid"
else
    echo -e "${YELLOW}⚠️  No frontend PID file found${NC}"
fi

# Kill any remaining processes on ports 8000 and 3000
echo ""
echo "Checking for remaining processes on ports 8000 and 3000..."
lsof -ti:8000 | xargs kill -9 2>/dev/null && echo -e "${GREEN}✓ Cleared port 8000${NC}"
lsof -ti:3000 | xargs kill -9 2>/dev/null && echo -e "${GREEN}✓ Cleared port 3000${NC}"

echo ""
echo -e "${GREEN}✅ AURA Project stopped${NC}"
