@echo off
setlocal enabledelayedexpansion
title Personal AI - Frontend Server

echo ========================================================
echo   Starting Personal AI Frontend (React + Vite)
echo ========================================================
echo.

cd /d "%~dp0frontend"

set PATH=C:\Program Files\nodejs;%PATH%

if not exist "node_modules" (
    echo [*] Installing Node.js dependencies...
    npm install
)

echo [*] Launching Vite development server...
npm run dev

pause
