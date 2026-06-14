@echo off
title QnA System Launcher
cd /d "%~dp0"

echo ========================================
echo   Question Answer System - Starting...
echo ========================================
echo.

echo [1/3] Starting backend (port 8000)...
start "QnA-Backend" cmd /c "cd /d %~dp0backend && uvicorn app.main:app --host 0.0.0.0 --port 8000 --log-level warning && pause"

echo [2/3] Waiting for backend...
timeout /t 3 /nobreak >nul

echo [3/3] Starting frontend (port 5173)...
start "QnA-Frontend" cmd /c "cd /d %~dp0frontend && npm run dev"

echo.
echo   Waiting for frontend to compile...
timeout /t 5 /nobreak >nul

echo   Opening browser...
start "" http://localhost:5173

echo.
echo ========================================
echo   Backend:  http://localhost:8000
echo   Frontend: http://localhost:5173
echo   API Docs: http://localhost:8000/docs
echo ========================================
echo.
echo   Close "QnA-Backend" and "QnA-Frontend" windows to stop.
echo.

pause
