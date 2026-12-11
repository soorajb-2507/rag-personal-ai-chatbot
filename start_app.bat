@echo off
setlocal enabledelayedexpansion
title Personal AI - One-Click Launcher

echo ================================================================
echo        Personal AI Knowledge Assistant - One Click Launcher
echo ================================================================
echo.

cd /d "%~dp0"

set PATH=C:\Program Files\nodejs;%PATH%

:: 1. Check Python
echo [1/4] Checking Python environment...
where python >nul 2>nul
if %errorlevel% neq 0 (
    where py >nul 2>nul
    if %errorlevel% neq 0 (
        echo [ERROR] Python is not installed or not in PATH. Please install Python 3.11+.
        pause
        exit /b 1
    )
)

:: 2. Check Node.js
echo [2/4] Checking Node.js environment...
where node >nul 2>nul
if %errorlevel% neq 0 (
    if not exist "C:\Program Files\nodejs\node.exe" (
        echo [WARNING] Node.js not detected in PATH.
        echo Please ensure Node.js LTS is installed from https://nodejs.org/
    )
)

:: 3. Check Ollama
echo [3/4] Checking local Ollama installation...
where ollama >nul 2>nul
if %errorlevel% neq 0 (
    echo [INFO] Ollama command not detected in PATH.
    echo If you want local LLM generation, download Ollama from https://ollama.com/
    echo The application will run smoothly with extractive fallback if Ollama is not installed.
) else (
    echo [INFO] Ollama detected. Checking background service...
    curl -s http://localhost:11434/api/tags >nul 2>nul
    if %errorlevel% neq 0 (
        echo [INFO] Starting Ollama server in background...
        start /b ollama serve >nul 2>nul
    )
)

:: 4. Setup Python Virtual Environment
echo [4/4] Verifying Python virtual environment and dependencies...
if not exist ".venv\Scripts\python.exe" (
    echo [*] Creating virtual environment...
    py -3.13 -m venv .venv 2>nul || python -m venv .venv
    echo [*] Installing required Python packages...
    .\.venv\Scripts\pip.exe install -r backend\requirements.txt
)

:: 5. Setup Frontend Dependencies
if not exist "frontend\node_modules" (
    echo [*] Installing frontend npm packages...
    pushd frontend
    call npm install
    popd
)

echo.
echo ================================================================
echo   Launching Personal AI Application...
echo   Backend URL:  http://127.0.0.1:8000
echo   Frontend URL: http://localhost:5173
echo ================================================================
echo.

:: Start Backend
start "Personal AI - Backend" cmd /k "call start_backend.bat"

:: Small pause for backend initialization
timeout /t 3 /nobreak >nul

:: Start Frontend
start "Personal AI - Frontend" cmd /k "call start_frontend.bat"

:: Wait and open browser
timeout /t 4 /nobreak >nul
start http://localhost:5173

echo [*] Application started! You can close this launcher window.
timeout /t 3 >nul
exit
