"""
Script to start the FastAPI backend server
"""

import subprocess
import sys
import os

def start_backend():
    print("=" * 60)
    print("Starting OpenCheckAI Backend Server")
    print("=" * 60)
    print()
    
    # Check if we're in the right directory
    if not os.path.exists("backend"):
        print("Error: backend/ directory not found")
        print("Please run this script from the project root directory")
        return
    
    print("Starting FastAPI server on http://localhost:8000")
    print("API documentation available at http://localhost:8000/docs")
    print()
    print("Press Ctrl+C to stop the server")
    print("=" * 60)
    print()
    
    try:
        # Start uvicorn server
        subprocess.run(
            [sys.executable, "-m", "uvicorn", "backend.main:app", "--reload", "--host", "0.0.0.0", "--port", "8000"],
            cwd=os.getcwd()
        )
    except KeyboardInterrupt:
        print("\n\nServer stopped")

if __name__ == "__main__":
    start_backend()
