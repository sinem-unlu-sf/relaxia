#!/bin/bash

# Stop Relaxia Frame Server

echo "🛑 Stopping Frame Server..."

# Find and kill process on port 5000
PID=$(lsof -ti:5000)

if [ -z "$PID" ]; then
    echo "✓ No server running on port 5000"
else
    echo "Found process $PID, killing..."
    kill -9 $PID
    sleep 1
    echo "✓ Server stopped"
fi
