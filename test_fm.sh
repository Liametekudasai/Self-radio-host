#!/bin/bash

echo "📻 Testing FM Transmission"
echo "========================="

# Colors for output
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

print_success() {
    echo -e "${GREEN}✅${NC} $1"
}

print_error() {
    echo -e "${RED}❌${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}⚠️${NC} $1"
}

print_info() {
    echo -e "${BLUE}ℹ️${NC} $1"
}

# Check if we're on ARM system
if ! (grep -q "Raspberry Pi" /proc/cpuinfo 2>/dev/null || [[ $(uname -m) == arm* ]] || [[ $(uname -m) == aarch64 ]]); then
    print_error "FM transmission is only available on ARM systems (Raspberry Pi)"
    exit 1
fi

# Find the correct executable
PIFM_CMD=""

# Check for setuid wrapper first
if [ -x "/usr/local/bin/pifm_wrapper" ]; then
    PIFM_CMD="/usr/local/bin/pifm_wrapper"
    print_success "Found setuid wrapper: $PIFM_CMD"
elif command -v pifmrds &> /dev/null; then
    PIFM_CMD="pifmrds"
    print_success "Found pifmrds in PATH"
elif command -v pi_fm_rds &> /dev/null; then
    PIFM_CMD="pi_fm_rds"
    print_success "Found pi_fm_rds in PATH"
else
    print_error "PiFmRds not found in PATH"
    print_info "Checking common locations..."
    
    for path in /usr/local/bin/pifmrds /usr/local/bin/pi_fm_rds /usr/bin/pifmrds /usr/bin/pi_fm_rds; do
        if [ -x "$path" ]; then
            PIFM_CMD="$path"
            print_success "Found: $path"
            break
        fi
    done
    
    if [ -z "$PIFM_CMD" ]; then
        print_error "No PiFmRds executable found"
        echo ""
        print_info "To install PiFmRds, run the complete setup script:"
        echo "  ./complete_setup.sh"
        exit 1
    fi
fi

# Check if we need sudo
USE_SUDO=true
if [[ "$PIFM_CMD" == *"pifm_wrapper"* ]]; then
    USE_SUDO=false
    print_success "Using setuid wrapper (no sudo needed)"
else
    print_info "Testing sudo access..."
    if sudo -n true 2>/dev/null; then
        print_success "Sudo access available"
    else
        print_error "No passwordless sudo access"
        print_info "Run the complete setup script to fix permissions:"
        echo "  ./complete_setup.sh"
        exit 1
    fi
fi

# Legal warning
echo ""
print_warning "LEGAL WARNING"
echo "FM transmission may be regulated in your country!"
echo "- Check local laws before transmitting"
echo "- Use only for personal/educational purposes"
echo "- Keep transmission power low"
echo "- Avoid interfering with licensed stations"
echo ""

read -p "Do you understand and agree? (y/N): " -n 1 -r
echo
if [[ ! $REPLY =~ ^[Yy]$ ]]; then
    echo "Test cancelled"
    exit 0
fi

# Test basic transmission
echo ""
print_info "Starting test transmission on 87.6 MHz..."
print_warning "This will transmit for 10 seconds only"
print_info "Tune your radio to 87.6 FM"
echo ""

# Build command
if [ "$USE_SUDO" = true ]; then
    CMD="sudo $PIFM_CMD"
else
    CMD="$PIFM_CMD"
fi

# Function to generate test audio
generate_test_audio() {
    # Try different methods to generate test audio
    if command -v sox &> /dev/null; then
        print_info "Using Sox to generate test tone..."
        sox -n -t wav - synth 10 sine 440 vol 0.1 2>/dev/null
    elif command -v espeak &> /dev/null; then
        print_info "Using espeak to generate test audio..."
        echo "Testing FM transmission from RadioLiro. If you can hear this, your FM transmitter is working correctly." | espeak --stdout 2>/dev/null
    else
        print_info "Using silent test transmission..."
        # Generate 10 seconds of silence at 44.1kHz, 16-bit stereo
        dd if=/dev/zero bs=176400 count=10 2>/dev/null
    fi
}

# Create a temporary test audio file
TEMP_AUDIO="/tmp/fm_test_audio.wav"

print_info "Generating test audio..."
if command -v sox &> /dev/null; then
    print_info "Creating test tone with Sox..."
    sox -n -r 44100 -b 16 -c 2 "$TEMP_AUDIO" synth 10 sine 440 vol 0.1 2>/dev/null
    if [ $? -eq 0 ] && [ -f "$TEMP_AUDIO" ]; then
        print_success "Test audio file created: $TEMP_AUDIO"
    else
        print_error "Failed to create test audio with Sox"
        TEMP_AUDIO=""
    fi
elif command -v espeak &> /dev/null; then
    print_info "Creating test speech with espeak..."
    echo "Testing FM transmission from RadioLiro. If you can hear this, your FM transmitter is working correctly." | espeak -w "$TEMP_AUDIO" 2>/dev/null
    if [ $? -eq 0 ] && [ -f "$TEMP_AUDIO" ]; then
        print_success "Test speech file created: $TEMP_AUDIO"
    else
        print_error "Failed to create test speech with espeak"
        TEMP_AUDIO=""
    fi
else
    print_info "No audio generation tools available, using stdin method..."
    TEMP_AUDIO=""
fi

# Run the test transmission
print_info "Starting transmission..."

if [ -n "$TEMP_AUDIO" ] && [ -f "$TEMP_AUDIO" ]; then
    # Use the temporary audio file
    print_info "Transmitting audio file..."
    if timeout 15s $CMD -freq 87.6 -audio "$TEMP_AUDIO" -ps "RadioLiro" -rt "Test transmission"; then
        TRANSMISSION_RESULT=0
    else
        TRANSMISSION_RESULT=$?
    fi
    
    # Clean up temporary file
    rm -f "$TEMP_AUDIO"
else
    # Use stdin method with generated audio
    print_info "Transmitting via stdin..."
    if timeout 15s bash -c "generate_test_audio | $CMD -freq 87.6 -audio - -ps 'RadioLiro' -rt 'Test transmission'"; then
        TRANSMISSION_RESULT=0
    else
        TRANSMISSION_RESULT=$?
    fi
fi

# Evaluate results
if [ $TRANSMISSION_RESULT -eq 0 ]; then
    print_success "Test transmission completed successfully"
elif [ $TRANSMISSION_RESULT -eq 124 ]; then
    print_success "Test transmission completed (timeout reached - this is normal)"
else
    print_error "Test transmission failed with exit code: $TRANSMISSION_RESULT"
    
    # Show diagnostic information
    echo ""
    print_info "Diagnostic information:"
    echo "Command used: $CMD"
    echo "Executable path: $PIFM_CMD"
    echo "Using sudo: $USE_SUDO"
    
    # Test the executable directly
    print_info "Testing executable directly..."
    if [ "$USE_SUDO" = true ]; then
        timeout 5s sudo $PIFM_CMD --help 2>&1 | head -5 || echo "No help available"
    else
        timeout 5s $PIFM_CMD --help 2>&1 | head -5 || echo "No help available"
    fi
    
    # Additional troubleshooting
    echo ""
    print_info "Troubleshooting tips:"
    echo "1. Make sure you're running on a Raspberry Pi"
    echo "2. Check that PiFmRds is properly installed"
    echo "3. Verify sudo permissions are configured"
    echo "4. Try running the complete setup script again"
    echo "5. Check system logs: sudo journalctl -f"
    
    exit 1
fi

echo ""
print_success "Test transmission complete!"
print_info "If you heard audio on 87.6 FM, the transmitter is working!"
echo ""
print_info "Next steps:"
echo "1. Restart the radio backend: sudo systemctl restart radio-backend"
echo "2. Access the web interface and try FM transmission"
echo "3. Check diagnostic info: curl http://localhost:5000/api/fm/diagnostic"
echo ""
print_warning "Remember: Check local regulations before regular use!"