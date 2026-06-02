#!/bin/bash
# Gradio Interface Launcher for Window Cleaning System
# Linux/Mac Bash Script

echo ""
echo "========================================================================"
echo "    WINDOW CLEANING SYSTEM - GRADIO WEB INTERFACE LAUNCHER"
echo "========================================================================"
echo ""

# Check if Python is installed
if ! command -v python3 &> /dev/null; then
    echo "Error: Python 3 is not installed"
    echo "Please install Python 3.8+ using:"
    echo "  Ubuntu/Debian: sudo apt install python3 python3-pip"
    echo "  macOS: brew install python3"
    exit 1
fi

# Check Python version
python_version=$(python3 --version 2>&1 | awk '{print $2}')
echo "Found Python: $python_version"

# Check if gradio is installed
if ! python3 -c "import gradio" 2>/dev/null; then
    echo ""
    echo "Installing required packages..."
    pip3 install gradio==4.26.0 fastapi pydantic
    if [ $? -ne 0 ]; then
        echo "Error: Failed to install packages"
        exit 1
    fi
fi

# Check configuration file
echo ""
echo "Step 1: Checking configuration..."
if [ ! -f "config.py" ]; then
    echo "Error: config.py not found"
    echo "Please create config.py with your hardware settings"
    exit 1
fi

echo "Step 2: Starting Gradio interface..."
echo ""

# Parse command line arguments
PORT=${1:-7860}
SHARE=${2:-""}

if [ "$SHARE" == "--share" ]; then
    SHARE_FLAG="--share"
else
    SHARE_FLAG=""
fi

echo "========================================================================"
echo "Server Information:"
echo ""
echo "URL: http://localhost:$PORT"
echo "Python: $python_version"
echo "Share: $([[ -n $SHARE_FLAG ]] && echo 'Enabled' || echo 'Disabled')"
echo ""
echo "Tips:"
echo "- Open the URL above in your web browser"
echo "- Ensure ESP32-CAM is powered and connected to WiFi"
echo "- Check config.py for correct IP and COM port"
echo ""
echo "To stop the server: Press Ctrl+C"
echo "========================================================================"
echo ""

# Start Gradio
python3 app_gradio.py $PORT $SHARE_FLAG

if [ $? -ne 0 ]; then
    echo ""
    echo "Error: Failed to start Gradio interface"
    exit 1
fi
