#!/usr/bin/env python3
"""
Start both backend and frontend servers automatically
"""

import subprocess
import sys
import time
import os
from pathlib import Path

def check_env_configured():
    """Check if environment is configured"""
    env_file = Path(".env.local")
    if not env_file.exists():
        print("Environment not configured. Running auto setup...")
        subprocess.run([sys.executable, "scripts/auto_setup.py"])
        print("\nEnvironment configured successfully!")
        time.sleep(2)

def start_backend():
    """Start the FastAPI backend server"""
    print("Starting backend server on http://localhost:8000...")
    backend_process = subprocess.Popen(
        [sys.executable, "scripts/start_backend.py"],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE
    )
    return backend_process

def start_frontend():
    """Start the Next.js frontend server"""
    print("Starting frontend server on http://localhost:3000...")
    frontend_process = subprocess.Popen(
        ["npm", "run", "dev"],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE
    )
    return frontend_process

def main():
    """Main function to start all services"""
    print("=" * 60)
    print("OpenCheckAI - Starting All Services")
    print("=" * 60)
    
    # Check and configure environment
    check_env_configured()
    
    # Start services
    backend = start_backend()
    time.sleep(3)  # Give backend time to start
    
    frontend = start_frontend()
    
    print("\n" + "=" * 60)
    print("Services Started Successfully!")
    print("=" * 60)
    print("Backend API: http://localhost:8000")
    print("Frontend UI: http://localhost:3000")
    print("API Docs: http://localhost:8000/docs")
    print("\nPress Ctrl+C to stop all services")
    print("=" * 60)
    
    try:
        # Keep the script running
        backend.wait()
        frontend.wait()
    except KeyboardInterrupt:
        print("\n\nStopping services...")
        backend.terminate()
        frontend.terminate()
        print("All services stopped.")

if __name__ == "__main__":
    main()
