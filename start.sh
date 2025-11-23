#!/bin/bash

# AURA Project Startup Script
# This script starts both Backend (Django) and Frontend (React/Vite) servers

echo "🚀 Starting AURA Project..."
echo ""

# Color codes for output
GREEN='\033[0;32m'
BLUE='\033[0;34m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Function to check if a port is in use
check_port() {
    if lsof -Pi :$1 -sTCP:LISTEN -t >/dev/null 2>&1 ; then
        echo -e "${YELLOW}⚠️  Port $1 is already in use${NC}"
        return 1
    else
        return 0
    fi
}

# Get the project root directory
PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BACKEND_DIR="$PROJECT_DIR/backend_maintenance"
FRONTEND_DIR="$PROJECT_DIR/front_end "

# Check if directories exist
if [ ! -d "$BACKEND_DIR" ]; then
    echo -e "${RED}❌ Backend directory not found: $BACKEND_DIR${NC}"
    exit 1
fi

if [ ! -d "$FRONTEND_DIR" ]; then
    echo -e "${RED}❌ Frontend directory not found: $FRONTEND_DIR${NC}"
    exit 1
fi

# Check ports
echo "🔍 Checking ports..."
check_port 8000
BACKEND_PORT_FREE=$?
check_port 3000
FRONTEND_PORT_FREE=$?

if [ $BACKEND_PORT_FREE -ne 0 ] || [ $FRONTEND_PORT_FREE -ne 0 ]; then
    echo -e "${YELLOW}Some ports are in use. Kill processes and retry? (y/n)${NC}"
    read -r response
    if [[ "$response" =~ ^[Yy]$ ]]; then
        lsof -ti:8000 | xargs kill -9 2>/dev/null
        lsof -ti:3000 | xargs kill -9 2>/dev/null
        echo -e "${GREEN}✓ Ports cleared${NC}"
    else
        echo -e "${RED}❌ Cannot start servers with occupied ports${NC}"
        exit 1
    fi
fi

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo -e "${BLUE}📦 STEP 1: Installing Dependencies${NC}"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

# Install Backend Dependencies
echo -e "${BLUE}🐍 Installing Python dependencies...${NC}"
cd "$BACKEND_DIR"
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
fi
source venv/bin/activate
pip install -q --upgrade pip
pip install -q -r requirements.txt
echo -e "${GREEN}✓ Backend dependencies installed${NC}"
echo ""

# Install Frontend Dependencies
echo -e "${BLUE}📦 Installing Node.js dependencies...${NC}"
cd "$FRONTEND_DIR"
if [ ! -d "node_modules" ]; then
    npm install
else
    echo "Node modules already installed"
fi
echo -e "${GREEN}✓ Frontend dependencies installed${NC}"
echo ""

echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo -e "${BLUE}🗄️  STEP 2: Setting up Database${NC}"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

cd "$BACKEND_DIR"
echo "Running migrations..."
python manage.py makemigrations
python manage.py migrate
echo -e "${GREEN}✓ Database ready${NC}"
echo ""

# Create superuser if needed (optional)
echo -e "${YELLOW}Do you want to create a Django superuser? (y/n)${NC}"
read -r create_user
if [[ "$create_user" =~ ^[Yy]$ ]]; then
    python manage.py createsuperuser
fi
echo ""

echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo -e "${BLUE}🚀 STEP 3: Starting Servers${NC}"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

# Create log directory
mkdir -p "$PROJECT_DIR/logs"

# Start Backend
echo -e "${GREEN}🔧 Starting Django Backend on http://localhost:8000${NC}"
cd "$BACKEND_DIR"
python manage.py runserver 0.0.0.0:8000 > "$PROJECT_DIR/logs/backend.log" 2>&1 &
BACKEND_PID=$!
echo "Backend PID: $BACKEND_PID"
echo ""

# Wait for backend to start
sleep 3

# Start Frontend
echo -e "${GREEN}⚛️  Starting React Frontend on http://localhost:3000${NC}"
cd "$FRONTEND_DIR"
npm run dev > "$PROJECT_DIR/logs/frontend.log" 2>&1 &
FRONTEND_PID=$!
echo "Frontend PID: $FRONTEND_PID"
echo ""

# Wait for frontend to start
sleep 3

echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo -e "${GREEN}✅ AURA Project is Running!${NC}"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo -e "${BLUE}📍 Access Points:${NC}"
echo -e "   Frontend:  ${GREEN}http://localhost:3000${NC}"
echo -e "   Backend:   ${GREEN}http://localhost:8000${NC}"
echo -e "   API Docs:  ${GREEN}http://localhost:8000/swagger/${NC}"
echo -e "   Admin:     ${GREEN}http://localhost:8000/admin/${NC}"
echo ""
echo -e "${YELLOW}📋 Process IDs:${NC}"
echo "   Backend PID:  $BACKEND_PID"
echo "   Frontend PID: $FRONTEND_PID"
echo ""
echo -e "${YELLOW}📝 Logs:${NC}"
echo "   Backend:  tail -f $PROJECT_DIR/logs/backend.log"
echo "   Frontend: tail -f $PROJECT_DIR/logs/frontend.log"
echo ""
echo -e "${RED}🛑 To stop both servers, run:${NC}"
echo "   kill $BACKEND_PID $FRONTEND_PID"
echo "   Or use: ./stop.sh"
echo ""
echo "Press Ctrl+C to stop monitoring (servers will continue running)"
echo ""

# Save PIDs to file for stop script
echo "$BACKEND_PID" > "$PROJECT_DIR/.backend.pid"
echo "$FRONTEND_PID" > "$PROJECT_DIR/.frontend.pid"

# Monitor both processes
trap "echo ''; echo 'Use ./stop.sh to stop servers'; exit 0" INT

echo "Monitoring servers (Ctrl+C to exit monitor)..."
while kill -0 $BACKEND_PID 2>/dev/null && kill -0 $FRONTEND_PID 2>/dev/null; do
    sleep 5
done

echo -e "${RED}⚠️  One or both servers stopped unexpectedly${NC}"
echo "Check logs for details:"
echo "  Backend:  cat $PROJECT_DIR/logs/backend.log"
echo "  Frontend: cat $PROJECT_DIR/logs/frontend.log"
