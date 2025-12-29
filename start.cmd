@echo off
REM OpenCheckAI Complete Startup Script for Windows

echo 🚀 Starting OpenCheckAI...
echo ================================

REM Install Python dependencies if needed
python -c "import fastapi" 2>nul
if errorlevel 1 (
    echo 📦 Installing Python dependencies...
    pip install -r backend\requirements.txt
)

REM Download models if needed
if not exist "models" (
    echo 🤖 Downloading AI models...
    python scripts\download_models.py
)

REM Setup corpus if needed
if not exist "corpus" (
    echo 📚 Setting up reference corpus...
    python scripts\setup_corpus.py
)

REM Install frontend dependencies if needed
if not exist "node_modules" (
    echo 📦 Installing frontend dependencies...
    call npm install
)

echo.
echo ✅ Setup complete!
echo ================================
echo.

REM Start backend
echo 🔧 Starting backend server...
start "OpenCheckAI Backend" python scripts\start_backend.py

REM Wait for backend to start
timeout /t 5 /nobreak >nul

REM Start frontend
echo 🌐 Starting frontend...
start "OpenCheckAI Frontend" npm run dev

REM Wait for frontend to start
timeout /t 3 /nobreak >nul

echo.
echo ================================
echo ✅ OpenCheckAI is now running!
echo ================================
echo.
echo 📍 Backend API: http://localhost:8000
echo 📍 Frontend: http://localhost:3000
echo 📖 API Docs: http://localhost:8000/docs
echo.
echo 💡 Close the terminal windows to stop servers
echo ================================

REM Open browser
start http://localhost:3000

pause
