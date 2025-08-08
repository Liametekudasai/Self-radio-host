#!/bin/bash

# Self Radio Host Start Script
# Use this script to start the radio station services

echo "🎵 Self Radio Host - Starting Services 🎵"
echo "========================================"

# Colors for output
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
NC='\033[0m'

print_status() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

# Function to check if a service is installed
check_service() {
    if systemctl list-unit-files | grep -q "$1"; then
        return 0
    else
        return 1
    fi
}

# Function to get local IP address
get_local_ip() {
    hostname -I | awk '{print $1}'
}

# Check if services are installed
if check_service "radio-backend" && check_service "radio-frontend"; then
    print_status "Using systemd services..."
    
    # Start backend service
    print_status "Starting backend service..."
    sudo systemctl start radio-backend
    sleep 2
    
    # Start frontend service  
    print_status "Starting frontend service..."
    sudo systemctl start radio-frontend
    sleep 2
    
    # Check service status
    if systemctl is-active --quiet radio-backend; then
        print_success "Backend service is running"
    else
        print_warning "Backend service failed to start"
        sudo systemctl status radio-backend --no-pager -l
    fi
    
    if systemctl is-active --quiet radio-frontend; then
        print_success "Frontend service is running"
    else
        print_warning "Frontend service failed to start"
        sudo systemctl status radio-frontend --no-pager -l
    fi
    
else
    print_status "Services not installed, starting manually..."
    
    # Change to project directory
    cd "$(dirname "$0")"
    
    # Check if virtual environment exists
    if [ ! -d "venv" ]; then
        print_warning "Python virtual environment not found. Running setup first..."
        ./setup.sh
    fi
    
    # Activate virtual environment
    source venv/bin/activate
    
    # Install/update dependencies
    print_status "Installing/updating dependencies..."
    pip install -r backend/requirements.txt > /dev/null 2>&1
    npm install > /dev/null 2>&1
    
    # Build frontend
    print_status "Building frontend..."
    npm run build
    
    # Start backend in background
    print_status "Starting backend server..."
    cd backend
    python app.py &
    BACKEND_PID=$!
    cd ..
    
    # Wait a moment for backend to start
    sleep 3
    
    # Start frontend
    print_status "Starting frontend server..."
    npm run preview -- --host 0.0.0.0 --port 3000 &
    FRONTEND_PID=$!
    
    # Save PIDs for cleanup
    echo $BACKEND_PID > /tmp/radio-backend.pid
    echo $FRONTEND_PID > /tmp/radio-frontend.pid
    
    # Wait a moment for services to start
    sleep 3
fi

# Display status and URLs
echo ""
print_success "🎉 Self Radio Host is now running!"
echo ""
echo "📡 Access Points:"
echo "  Web Interface:  http://localhost:3000"
echo "  Network Access: http://$(get_local_ip):3000"
echo "  Backend API:    http://$(get_local_ip):5000"
echo ""
echo "📁 Important Paths:"
echo "  Music Directory:  /home/project/music/"
echo "  Settings:         /home/project/settings.json"
echo "  Logs:            /home/project/logs/"
echo ""
echo "🎛️  Quick Commands:"
echo "  Stop Services:    ./stop.sh"
echo "  View Logs:        tail -f /home/project/logs/*.log"
echo "  Add Music:        Copy files to /home/project/music/"
echo ""

# Create stop script if it doesn't exist
if [ ! -f "stop.sh" ]; then
    cat > stop.sh << 'EOF'
#!/bin/bash
echo "Stopping Self Radio Host services..."

# Try systemd services first
if systemctl list-unit-files | grep -q "radio-backend"; then
    sudo systemctl stop radio-backend radio-frontend
    echo "Systemd services stopped"
else
    # Stop manual processes
    if [ -f /tmp/radio-backend.pid ]; then
        kill $(cat /tmp/radio-backend.pid) 2>/dev/null
        rm /tmp/radio-backend.pid
    fi
    
    if [ -f /tmp/radio-frontend.pid ]; then
        kill $(cat /tmp/radio-frontend.pid) 2>/dev/null
        rm /tmp/radio-frontend.pid
    fi
    
    # Fallback: kill by name
    pkill -f "python.*app.py"
    pkill -f "npm.*preview"
    
    echo "Manual processes stopped"
fi

echo "Self Radio Host stopped"
EOF
    chmod +x stop.sh
fi

print_warning "Press Ctrl+C to stop the services, or run ./stop.sh from another terminal"

# Keep script running if started manually
if [ ! -f /tmp/radio-backend.pid ]; then
    # Services are managed by systemd, just exit
    exit 0
else
    # Wait for manual processes
    wait
fi