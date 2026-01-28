#!/bin/bash

# Relaxia Frame Server Startup Script

echo "🎯 Starting Relaxia Frame Server..."
echo ""

# Kill any existing server on port 5000
PID=$(lsof -ti:5000)
if [ ! -z "$PID" ]; then
    echo "⚠️  Port 5000 in use, stopping existing server..."
    kill -9 $PID
    sleep 1
fi

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "❌ Virtual environment not found!"
    echo "Please run: python3 -m venv venv && source venv/bin/activate && pip install -r requirements.txt"
    exit 1
fi

# Activate virtual environment
source venv/bin/activate

# Check if dependencies are installed
python -c "import pytesseract" 2>/dev/null
if [ $? -ne 0 ]; then
    echo "⚠️  Installing dependencies..."
    pip install -r requirements.txt
fi

# Check if Tesseract is installed
if ! command -v tesseract &> /dev/null; then
    echo "⚠️  Tesseract OCR not found!"
    echo "Please install it:"
    echo "  macOS: brew install tesseract"
    echo "  Linux: sudo apt-get install tesseract-ocr"
    echo ""
    read -p "Continue anyway? (y/n) " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        exit 1
    fi
fi

echo ""
echo "Starting server..."
echo ""

# Run the server
python app.py
