#!/bin/bash

# OpenCheckAI - One-Command Launcher
# This script automatically sets up and starts the entire system

echo "======================================"
echo "OpenCheckAI - Automatic Launcher"
echo "======================================"

# Check if first time setup is needed
if [ ! -f ".env.local" ]; then
    echo ""
    echo "First time setup detected..."
    echo "Running automatic configuration..."
    npm run setup
    
    if [ $? -ne 0 ]; then
        echo "Setup failed. Please check errors above."
        exit 1
    fi
fi

# Start all services
echo ""
echo "Starting all services..."
npm run start:all
