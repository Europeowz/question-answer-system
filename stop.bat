@echo off
title QnA System - Stop

echo ========================================
echo   Stopping all services...
echo ========================================
echo.

echo   Stopping backend...
taskkill /FI "WINDOWTITLE eq QnA-Backend*" /T /F 2>nul

echo   Stopping frontend...
taskkill /FI "WINDOWTITLE eq QnA-Frontend*" /T /F 2>nul

echo   Cleaning port 8000...
for /f "tokens=5" %%a in ('netstat -ano ^| findstr ":8000" ^| findstr "LISTENING"') do (
    taskkill /F /PID %%a 2>nul
)

echo   Cleaning port 5173...
for /f "tokens=5" %%a in ('netstat -ano ^| findstr ":5173" ^| findstr "LISTENING"') do (
    taskkill /F /PID %%a 2>nul
)

echo.
echo   All services stopped.
echo.

pause
