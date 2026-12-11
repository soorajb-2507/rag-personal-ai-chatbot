@echo off
setlocal enabledelayedexpansion
title Personal AI - Backend Server

echo ========================================================
echo   Starting Personal AI RAG Backend (FastAPI + Uvicorn)
echo ========================================================
echo.

cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo [!] Virtual environment not found. Creating .venv...
    py -3.13 -m venv .venv || python -m venv .venv
    echo [*] Installing dependencies...
    .\.venv\Scripts\pip.exe install -r backend\requirements.txt
)

echo [*] Activating Python virtual environment...
call .venv\Scripts\activate.bat

echo [*] Starting FastAPI server on http://127.0.0.1:8000 ...
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload

pause
