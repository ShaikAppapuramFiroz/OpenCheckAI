#!/bin/bash

# OpenCheckAI Complete Startup Script
echo "🚀 Starting OpenCheckAI..."
echo "================================"

# Install Python dependencies if needed
if ! python3 -c "import fastapi" 2>/dev/null; then
    echo "📦 Installing Python dependencies..."
    pip install -r backend/requirements.txt
fi

# Download models if needed
if [ ! -d "models" ] || [ -z "$(ls -A models)" ]; then
    echo "🤖 Downloading AI models..."
    python3 scripts/download_models.py
fi

# Setup corpus if needed
if [ ! -d "corpus" ] || [ $(ls -1 corpus | wc -l) -lt 2 ]; then
    echo "📚 Setting up reference corpus..."
    python3 scripts/setup_corpus.py
fi

# Install frontend dependencies if needed
if [ ! -d "node_modules" ]; then
    echo "📦 Installing frontend dependencies..."
    npm install
fi

echo ""
echo "✅ Setup complete!"
echo "================================"
echo ""

# Start backend in background
echo "🔧 Starting backend server..."
python3 scripts/start_backend.py &
BACKEND_PID=$!

# Wait for backend to start
sleep 5

# Start frontend
echo "🌐 Starting frontend..."
npm run dev &
FRONTEND_PID=$!

# Wait a bit for frontend to start
sleep 3

echo ""
echo "================================"
echo "✅ OpenCheckAI is now running!"
echo "================================"
echo ""
echo "📍 Backend API: http://localhost:8000"
echo "📍 Frontend: http://localhost:3000"
echo "📖 API Docs: http://localhost:8000/docs"
echo ""
echo "💡 Press Ctrl+C to stop all servers"
echo "================================"

# Wait for Ctrl+C
trap "echo ''; echo '🛑 Shutting down...'; kill $BACKEND_PID $FRONTEND_PID; echo '✓ All servers stopped'; exit" INT

wait
