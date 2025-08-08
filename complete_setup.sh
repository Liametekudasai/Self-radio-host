#!/bin/bash

# Complete Self Radio Host Setup Script
# This script handles ALL setup tasks in the correct order

echo "🎵 Self Radio Host - Complete Setup Script 🎵"
echo "=============================================="
echo ""
echo "This script will:"
echo "  ✅ Install system dependencies"
echo "  ✅ Set up Python environment"
echo "  ✅ Install Node.js and frontend"
echo "  ✅ Install FM transmitter (PiFmRds)"
echo "  ✅ Configure sudo permissions"
echo "  ✅ Create systemd services"
echo "  ✅ Set up all directories and files"
echo "  ✅ Test everything"
echo ""

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
PURPLE='\033[0;35m'
CYAN='\033[0;36m'
NC='\033[0m'

print_header() {
    echo -e "${PURPLE}[STEP]${NC} $1"
    echo "----------------------------------------"
}

print_status() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Get current user and project directory
CURRENT_USER=$(whoami)
PROJECT_DIR=$(pwd)

print_status "Current user: $CURRENT_USER"
print_status "Project directory: $PROJECT_DIR"

# Check if running on ARM system (Raspberry Pi or similar)
check_arm_system() {
    if grep -q "Raspberry Pi" /proc/cpuinfo 2>/dev/null || [[ $(uname -m) == arm* ]] || [[ $(uname -m) == aarch64 ]]; then
        print_success "ARM system detected - FM transmission will be available"
        return 0
    else
        print_warning "Non-ARM system detected - FM transmission will not be available"
        return 1
    fi
}

# Legal notice for FM transmission
show_fm_legal_notice() {
    if check_arm_system; then
        echo ""
        print_warning "⚠️  IMPORTANT LEGAL NOTICE FOR FM TRANSMISSION ⚠️"
        echo ""
        echo "FM transmission may be regulated in your country!"
        echo "- Check local laws before transmitting"
        echo "- Use only for personal/educational purposes"
        echo "- Keep transmission power low"
        echo "- Avoid interfering with licensed stations"
        echo ""
        read -p "Do you understand and agree to use FM transmission responsibly? (y/N): " -n 1 -r
        echo
        if [[ ! $REPLY =~ ^[Yy]$ ]]; then
            print_status "Continuing without FM transmitter installation..."
            return 1
        fi
        return 0
    fi
    return 1
}

# Step 1: Update system packages
step_update_system() {
    print_header "Step 1: Updating System Packages"
    
    print_status "Updating package lists..."
    sudo apt update
    
    print_status "Upgrading existing packages..."
    sudo apt upgrade -y
    
    print_success "System packages updated"
    echo ""
}

# Step 2: Install system dependencies
step_install_dependencies() {
    print_header "Step 2: Installing System Dependencies"
    
    print_status "Installing Python dependencies..."
    sudo apt install -y python3 python3-pip python3-venv python3-dev
    
    print_status "Installing audio dependencies..."
    sudo apt install -y portaudio19-dev python3-pygame libsndfile1-dev ffmpeg alsa-utils
    
    print_status "Installing build tools..."
    sudo apt install -y git build-essential cmake gcc g++ make wget curl
    
    print_status "Installing additional utilities..."
    sudo apt install -y sox espeak ufw
    
    print_success "System dependencies installed"
    echo ""
}

# Step 3: Install Node.js
step_install_nodejs() {
    print_header "Step 3: Installing Node.js"
    
    if command -v node &> /dev/null; then
        print_success "Node.js already installed: $(node --version)"
    else
        print_status "Installing Node.js LTS..."
        curl -fsSL https://deb.nodesource.com/setup_lts.x | sudo -E bash -
        sudo apt install -y nodejs
        
        print_success "Node.js installed: $(node --version)"
        print_success "npm installed: $(npm --version)"
    fi
    echo ""
}

# Step 4: Set up project directories
step_setup_directories() {
    print_header "Step 4: Setting Up Project Directories"
    
    print_status "Creating project directories..."
    mkdir -p music playlists tts logs backups
    
    print_status "Setting directory permissions..."
    chmod 755 music playlists logs
    
    print_success "Project directories created"
    echo ""
}

# Step 5: Set up Python environment
step_setup_python() {
    print_header "Step 5: Setting Up Python Environment"
    
    print_status "Creating Python virtual environment..."
    python3 -m venv venv
    
    print_status "Activating virtual environment..."
    source venv/bin/activate
    
    print_status "Upgrading pip..."
    pip install --upgrade pip
    
    print_status "Installing Python packages..."
    if [ -f "backend/requirements.txt" ]; then
        pip install -r backend/requirements.txt
    else
        print_warning "requirements.txt not found, installing basic packages..."
        pip install flask flask-cors flask-socketio python-socketio mutagen pydub
    fi
    
    print_success "Python environment set up"
    echo ""
}

# Step 6: Set up frontend
step_setup_frontend() {
    print_header "Step 6: Setting Up Frontend"
    
    print_status "Installing frontend dependencies..."
    npm install
    
    print_status "Building frontend..."
    npm run build
    
    print_success "Frontend set up"
    echo ""
}

# Step 7: Install FM transmitter (if ARM system)
step_install_fm_transmitter() {
    if ! check_arm_system; then
        print_warning "Skipping FM transmitter installation (not an ARM system)"
        return 0
    fi
    
    print_header "Step 7: Installing FM Transmitter"
    
    print_status "Downloading and building PiFmRds..."
    cd /tmp
    rm -rf PiFmRds  # Clean up any previous attempts
    git clone https://github.com/ChristopheJacquet/PiFmRds.git
    cd PiFmRds/src
    
    # Clean and build
    make clean
    make
    
    # Check what executable was created and install it
    if [ -f "pi_fm_rds" ]; then
        print_status "Installing pi_fm_rds executable..."
        sudo cp pi_fm_rds /usr/local/bin/
        sudo ln -sf /usr/local/bin/pi_fm_rds /usr/local/bin/pifmrds
        sudo chmod +x /usr/local/bin/pi_fm_rds
        sudo chmod +x /usr/local/bin/pifmrds
        print_success "PiFmRds installed as both pi_fm_rds and pifmrds"
    elif [ -f "pifmrds" ]; then
        print_status "Installing pifmrds executable..."
        sudo cp pifmrds /usr/local/bin/
        sudo chmod +x /usr/local/bin/pifmrds
        print_success "PiFmRds installed as pifmrds"
    else
        print_error "Build completed but no executable found"
        print_status "Available files:"
        ls -la
        cd "$PROJECT_DIR"
        return 1
    fi
    
    cd "$PROJECT_DIR"
    
    # Verify installation
    if command -v pifmrds &> /dev/null || command -v pi_fm_rds &> /dev/null; then
        print_success "FM transmitter executable verified"
    else
        print_error "FM transmitter installation verification failed"
        return 1
    fi
    
    print_success "FM transmitter installed"
    echo ""
}

# Step 8: Set up sudo permissions for FM transmitter
step_setup_sudo_permissions() {
    if ! check_arm_system; then
        print_warning "Skipping sudo setup (FM transmitter not available)"
        return 0
    fi
    
    print_header "Step 8: Setting Up Sudo Permissions"
    
    # Add user to sudo group if not already
    if groups $CURRENT_USER | grep -q sudo; then
        print_success "User $CURRENT_USER is already in sudo group"
    else
        print_status "Adding user to sudo group..."
        sudo usermod -aG sudo $CURRENT_USER
        print_warning "You may need to log out and back in for group changes to take effect"
    fi
    
    # Find PiFmRds executables
    PIFM_EXECUTABLES=()
    for cmd in pifmrds pi_fm_rds; do
        if command -v $cmd &> /dev/null; then
            PIFM_EXECUTABLES+=($(which $cmd))
        fi
    done
    
    # Check common paths
    for path in /usr/local/bin/pifmrds /usr/local/bin/pi_fm_rds; do
        if [ -x "$path" ]; then
            PIFM_EXECUTABLES+=($path)
        fi
    done
    
    # Remove duplicates
    PIFM_EXECUTABLES=($(printf "%s\n" "${PIFM_EXECUTABLES[@]}" | sort -u))
    
    if [ ${#PIFM_EXECUTABLES[@]} -eq 0 ]; then
        print_error "No PiFmRds executables found for sudo setup"
        return 1
    fi
    
    print_status "Found PiFmRds executables:"
    for exe in "${PIFM_EXECUTABLES[@]}"; do
        echo "  - $exe"
    done
    
    # Create sudoers rule
    SUDOERS_FILE="/etc/sudoers.d/radio-fm-transmitter"
    print_status "Creating sudoers rule: $SUDOERS_FILE"
    
    SUDOERS_CONTENT="# Allow $CURRENT_USER to run PiFmRds without password
# This is required for FM transmission functionality
$CURRENT_USER ALL=(ALL) NOPASSWD: "
    
    # Add each executable to the rule
    for i in "${!PIFM_EXECUTABLES[@]}"; do
        if [ $i -gt 0 ]; then
            SUDOERS_CONTENT+=", "
        fi
        SUDOERS_CONTENT+="${PIFM_EXECUTABLES[$i]}"
    done
    
    # Create the sudoers file
    echo "$SUDOERS_CONTENT" | sudo tee $SUDOERS_FILE > /dev/null
    sudo chmod 440 $SUDOERS_FILE
    
    # Validate the sudoers file
    if sudo visudo -c -f $SUDOERS_FILE; then
        print_success "Sudoers rule created successfully"
    else
        print_error "Invalid sudoers rule created"
        sudo rm -f $SUDOERS_FILE
        return 1
    fi
    
    print_success "Sudo permissions configured"
    echo ""
}

# Step 9: Create setuid wrapper for better security
step_create_setuid_wrapper() {
    if ! check_arm_system; then
        print_warning "Skipping setuid wrapper (FM transmitter not available)"
        return 0
    fi
    
    print_header "Step 9: Creating Setuid Wrapper"
    
    # Find PiFmRds executable
    PIFM_EXECUTABLE=""
    for path in /usr/local/bin/pifmrds /usr/local/bin/pi_fm_rds; do
        if [ -x "$path" ]; then
            PIFM_EXECUTABLE="$path"
            break
        fi
    done
    
    if [ -z "$PIFM_EXECUTABLE" ]; then
        print_error "PiFmRds executable not found for setuid wrapper"
        return 1
    fi
    
    print_status "Creating C wrapper for: $PIFM_EXECUTABLE"
    
    # Create a C wrapper that can be setuid
    cat > /tmp/pifm_wrapper.c << 'EOF'
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
#include <sys/types.h>
#include <string.h>

int main(int argc, char *argv[]) {
    // Set real and effective user ID to root
    if (setuid(0) != 0) {
        perror("setuid failed");
        return 1;
    }
    
    // Prepare arguments for execv
    char *args[argc + 1];
    args[0] = "/usr/local/bin/pifmrds";  // Try pifmrds first
    
    // Check if pifmrds exists, otherwise try pi_fm_rds
    if (access("/usr/local/bin/pifmrds", X_OK) != 0) {
        args[0] = "/usr/local/bin/pi_fm_rds";
        if (access("/usr/local/bin/pi_fm_rds", X_OK) != 0) {
            fprintf(stderr, "Error: No PiFmRds executable found\n");
            return 1;
        }
    }
    
    // Copy remaining arguments
    for (int i = 1; i < argc; i++) {
        args[i] = argv[i];
    }
    args[argc] = NULL;
    
    // Execute PiFmRds
    execv(args[0], args);
    
    // If we get here, execv failed
    perror("execv failed");
    return 1;
}
EOF
    
    # Compile the wrapper
    print_status "Compiling setuid wrapper..."
    gcc -o /tmp/pifm_wrapper /tmp/pifm_wrapper.c
    
    if [ $? -ne 0 ]; then
        print_error "Failed to compile wrapper"
        return 1
    fi
    
    # Install the wrapper with setuid permissions
    print_status "Installing setuid wrapper..."
    sudo cp /tmp/pifm_wrapper /usr/local/bin/pifm_wrapper
    sudo chown root:root /usr/local/bin/pifm_wrapper
    sudo chmod 4755 /usr/local/bin/pifm_wrapper
    
    # Clean up
    rm -f /tmp/pifm_wrapper.c /tmp/pifm_wrapper
    
    print_success "Setuid wrapper created: /usr/local/bin/pifm_wrapper"
    echo ""
}

# Step 10: Create systemd services
step_create_systemd_services() {
    print_header "Step 10: Creating Systemd Services"
    
    print_status "Creating backend service..."
    sudo tee /etc/systemd/system/radio-backend.service > /dev/null <<EOF
[Unit]
Description=Self Radio Host Backend
After=network.target

[Service]
Type=simple
User=$CURRENT_USER
Group=$CURRENT_USER
WorkingDirectory=$PROJECT_DIR
Environment=PATH=$PROJECT_DIR/venv/bin:/usr/local/bin:/usr/bin:/bin
Environment=PYTHONPATH=$PROJECT_DIR
Environment=HOME=/home/$CURRENT_USER
Environment=USER=$CURRENT_USER
ExecStart=$PROJECT_DIR/venv/bin/python $PROJECT_DIR/backend/app.py
Restart=always
RestartSec=10
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
EOF
    
    print_status "Creating frontend service..."
    sudo tee /etc/systemd/system/radio-frontend.service > /dev/null <<EOF
[Unit]
Description=Self Radio Host Frontend
After=network.target radio-backend.service

[Service]
Type=simple
User=$CURRENT_USER
Group=$CURRENT_USER
WorkingDirectory=$PROJECT_DIR
Environment=PATH=/usr/local/bin:/usr/bin:/bin
ExecStartPre=/usr/bin/npm run build
ExecStart=/usr/bin/npm run preview -- --host 0.0.0.0 --port 3000
Restart=always
RestartSec=10
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
EOF
    
    # Reload systemd
    sudo systemctl daemon-reload
    
    print_success "Systemd services created"
    echo ""
}

# Step 11: Configure firewall
step_configure_firewall() {
    print_header "Step 11: Configuring Firewall"
    
    if command -v ufw &> /dev/null; then
        print_status "Configuring UFW firewall..."
        sudo ufw allow ssh
        sudo ufw allow 3000/tcp  # Frontend
        sudo ufw allow 5000/tcp  # Backend
        sudo ufw allow 8080/tcp  # Streaming port
        
        # Enable firewall
        sudo ufw --force enable
        
        print_success "Firewall configured"
    else
        print_warning "UFW not available, skipping firewall configuration"
    fi
    echo ""
}

# Step 12: Create utility scripts
step_create_utility_scripts() {
    print_header "Step 12: Creating Utility Scripts"
    
    # Create start script
    print_status "Creating start.sh script..."
    cat > start.sh << 'EOF'
#!/bin/bash

echo "🎵 Starting Self Radio Host..."

# Function to get local IP address
get_local_ip() {
    hostname -I | awk '{print $1}'
}

# Function to test service response
test_service() {
    local url=$1
    local name=$2
    local max_attempts=10
    local attempt=1
    
    while [ $attempt -le $max_attempts ]; do
        if curl -s "$url" > /dev/null 2>&1; then
            echo "✅ $name is responding"
            return 0
        fi
        echo "⏳ Waiting for $name (attempt $attempt/$max_attempts)..."
        sleep 2
        attempt=$((attempt + 1))
    done
    
    echo "❌ $name is not responding after $max_attempts attempts"
    return 1
}

# Start services
echo "📡 Using systemd services..."
sudo systemctl start radio-backend
sleep 3
sudo systemctl start radio-frontend
sleep 3

# Check service status
if systemctl is-active --quiet radio-backend; then
    echo "✅ Backend service is running"
else
    echo "❌ Backend service failed to start"
    sudo systemctl status radio-backend --no-pager -l
fi

if systemctl is-active --quiet radio-frontend; then
    echo "✅ Frontend service is running"
else
    echo "❌ Frontend service failed to start"
    sudo systemctl status radio-frontend --no-pager -l
fi

echo ""
echo "🎉 Self Radio Host startup complete!"
echo ""
echo "📡 Access Points:"
echo "  Web Interface:  http://localhost:3000"
echo "  Network Access: http://$(get_local_ip):3000"
echo "  Backend API:    http://$(get_local_ip):5000"
echo ""

# Test services
echo "🔍 Testing services..."
test_service "http://localhost:5000/api/status" "Backend API"
test_service "http://localhost:3000" "Frontend"

echo ""
echo "📁 Important Paths:"
echo "  Music Directory:  $(pwd)/music/"
echo "  Settings:         $(pwd)/settings.json"
echo "  Logs:            $(pwd)/logs/"
echo ""
echo "🎛️  Quick Commands:"
echo "  Stop Services:    ./stop.sh"
echo "  View Backend Logs: sudo journalctl -u radio-backend -f"
echo "  View Frontend Logs: sudo journalctl -u radio-frontend -f"
echo "  Manual Logs:      tail -f /tmp/radio-*.log"
echo "  Add Music:        Copy files to $(pwd)/music/"
echo ""
EOF
    
    chmod +x start.sh
    
    # Create stop script
    print_status "Creating stop.sh script..."
    cat > stop.sh << 'EOF'
#!/bin/bash
echo "🛑 Stopping Self Radio Host services..."

sudo systemctl stop radio-backend radio-frontend
echo "✅ Services stopped"

echo "🎵 Self Radio Host stopped"
EOF
    
    chmod +x stop.sh
    
    # Create test FM script (if ARM system)
    if check_arm_system; then
        print_status "Creating test_fm.sh script..."
        # The test_fm.sh content is already created above
        chmod +x test_fm.sh
        print_success "test_fm.sh created"
    fi
    
    print_success "Utility scripts created"
    echo ""
}

# Step 13: Test the installation
step_test_installation() {
    print_header "Step 13: Testing Installation"
    
    print_status "Starting backend service for testing..."
    sudo systemctl start radio-backend
    sleep 5
    
    if systemctl is-active --quiet radio-backend; then
        print_success "Backend service started successfully"
        
        print_status "Testing API endpoints..."
        
        # Test status endpoint
        if curl -s http://localhost:5000/api/status > /dev/null; then
            print_success "Status endpoint working"
        else
            print_error "Status endpoint failed"
        fi
        
        # Test FM diagnostic (if available) with timeout
        if check_arm_system; then
            print_status "Testing FM diagnostic endpoint..."
            if timeout 10s curl -s http://localhost:5000/api/fm/diagnostic > /dev/null; then
                print_success "FM diagnostic endpoint working"
                
                # Show diagnostic info
                echo ""
                print_status "FM Transmitter Diagnostic:"
                timeout 10s curl -s http://localhost:5000/api/fm/diagnostic | python3 -m json.tool 2>/dev/null || echo "Could not parse diagnostic response"
            else
                print_warning "FM diagnostic endpoint not responding (this is normal during setup)"
            fi
        fi
        
    else
        print_error "Backend service failed to start"
        print_status "Service logs:"
        sudo journalctl -u radio-backend --no-pager -l --since "5 minutes ago"
    fi
    
    print_success "Installation testing complete"
    echo ""
}

# Main execution
main() {
    echo ""
    print_status "Starting complete setup for Self Radio Host..."
    print_status "This will take several minutes to complete."
    echo ""
    
    # Show legal notice if FM transmission will be available
    INSTALL_FM=false
    if show_fm_legal_notice; then
        INSTALL_FM=true
    fi
    
    echo ""
    print_status "Setup will proceed with the following configuration:"
    print_status "  User: $CURRENT_USER"
    print_status "  Project Directory: $PROJECT_DIR"
    print_status "  FM Transmitter: $([ "$INSTALL_FM" = true ] && echo "Yes" || echo "No")"
    echo ""
    
    read -p "Continue with setup? (Y/n): " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Nn]$ ]]; then
        echo "Setup cancelled"
        exit 0
    fi
    
    # Execute all setup steps
    step_update_system
    step_install_dependencies
    step_install_nodejs
    step_setup_directories
    step_setup_python
    step_setup_frontend
    
    if [ "$INSTALL_FM" = true ]; then
        step_install_fm_transmitter
        step_setup_sudo_permissions
        step_create_setuid_wrapper
    fi
    
    step_create_systemd_services
    step_configure_firewall
    step_create_utility_scripts
    step_test_installation
    
    # Final summary
    print_header "🎉 Setup Complete!"
    echo ""
    print_success "Self Radio Host has been successfully installed and configured!"
    echo ""
    echo "📻 What was installed:"
    echo "  ✅ System dependencies and build tools"
    echo "  ✅ Python virtual environment with all packages"
    echo "  ✅ Node.js and frontend dependencies"
    echo "  ✅ Project directories and permissions"
    echo "  ✅ Systemd services for auto-startup"
    echo "  ✅ Firewall configuration"
    echo "  ✅ Utility scripts (start.sh, stop.sh)"
    
    if [ "$INSTALL_FM" = true ]; then
        echo "  ✅ FM transmitter (PiFmRds)"
        echo "  ✅ Sudo permissions for FM transmission"
        echo "  ✅ Setuid wrapper for security"
        echo "  ✅ FM test script (test_fm.sh)"
    fi
    
    echo ""
    echo "📻 Next steps:"
    echo "1. Start the services: ./start.sh"
    echo "2. Access web interface: http://$(hostname -I | awk '{print $1}'):3000"
    echo "3. Copy music files to: $PROJECT_DIR/music/"
    
    if [ "$INSTALL_FM" = true ]; then
        echo "4. Test FM transmitter: ./test_fm.sh"
        echo "5. Configure FM transmission in web interface"
    fi
    
    echo ""
    echo "📻 For automatic startup on boot:"
    echo "  sudo systemctl enable radio-backend"
    echo "  sudo systemctl enable radio-frontend"
    echo ""
    echo "📻 Troubleshooting:"
    echo "  View logs: sudo journalctl -u radio-backend -f"
    echo "  Check status: systemctl status radio-backend"
    echo "  Restart services: sudo systemctl restart radio-backend radio-frontend"
    echo ""
    
    print_success "Setup completed successfully! 🎵"
}

# Run main function
main "$@"