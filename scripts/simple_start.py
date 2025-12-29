#!/usr/bin/env python3
"""
Simple startup script that runs everything needed for OpenCheckAI
"""
import subprocess
import sys
import os
import time
import webbrowser

def main():
    print("🚀 Starting OpenCheckAI System...")
    print("=" * 60)
    
    # Check if backend dependencies are installed
    print("\n📦 Checking Python dependencies...")
    try:
        import fastapi
        import transformers
        import sentence_transformers
        print("✓ Python dependencies installed")
    except ImportError:
        print("❌ Missing Python dependencies. Installing...")
        subprocess.run([sys.executable, "-m", "pip", "install", "-r", "backend/requirements.txt"])
    
    # Check if models are downloaded
    print("\n🤖 Checking AI models...")
    if not os.path.exists("models") or not os.listdir("models"):
        print("⬇️  Downloading AI models (this may take a few minutes)...")
        subprocess.run([sys.executable, "scripts/download_models.py"])
    else:
        print("✓ AI models ready")
    
    # Setup corpus if needed
    print("\n📚 Checking reference corpus...")
    if not os.path.exists("corpus") or len(os.listdir("corpus")) < 2:
        print("📝 Setting up reference corpus...")
        subprocess.run([sys.executable, "scripts/setup_corpus.py"])
    else:
        print("✓ Reference corpus ready")
    
    # Start backend
    print("\n🔧 Starting backend server...")
    backend_process = subprocess.Popen(
        [sys.executable, "scripts/start_backend.py"],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE
    )
    
    # Wait for backend to be ready
    print("⏳ Waiting for backend to start...")
    time.sleep(5)
    
    # Check if npm dependencies are installed
    print("\n📦 Checking frontend dependencies...")
    if not os.path.exists("node_modules"):
        print("⬇️  Installing frontend dependencies...")
        subprocess.run(["npm", "install"])
    else:
        print("✓ Frontend dependencies installed")
    
    # Start frontend
    print("\n🌐 Starting frontend...")
    frontend_process = subprocess.Popen(
        ["npm", "run", "dev"],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE
    )
    
    # Wait for frontend to start
    time.sleep(3)
    
    print("\n" + "=" * 60)
    print("✅ OpenCheckAI is now running!")
    print("=" * 60)
    print("\n📍 Backend API: http://localhost:8000")
    print("📍 Frontend: http://localhost:3000")
    print("📖 API Docs: http://localhost:8000/docs")
    print("\n💡 Press Ctrl+C to stop all servers")
    print("=" * 60)
    
    # Open browser
    time.sleep(2)
    webbrowser.open("http://localhost:3000")
    
    # Keep running
    try:
        backend_process.wait()
        frontend_process.wait()
    except KeyboardInterrupt:
        print("\n\n🛑 Shutting down...")
        backend_process.terminate()
        frontend_process.terminate()
        print("✓ All servers stopped")

if __name__ == "__main__":
    main()
