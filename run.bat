@echo off
REM OpenCheckAI - One-Command Launcher for Windows
REM This script automatically sets up and starts the entire system

echo ======================================
echo OpenCheckAI - Automatic Launcher
echo ======================================

REM Check if first time setup is needed
if not exist ".env.local" (
    echo.
    echo First time setup detected...
    echo Running automatic configuration...
    call npm run setup
    
    if errorlevel 1 (
        echo Setup failed. Please check errors above.
        exit /b 1
    )
)

REM Start all services
echo.
echo Starting all services...
call npm run start:all
