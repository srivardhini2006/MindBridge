@echo off
title MindBridge Launcher
color 0A

echo.
echo  ================================
echo   MindBridge - Starting Servers
echo  ================================
echo.

echo  [1/2] Starting Backend (FastAPI)...
start cmd /k "cd /d D:\mindbridge && color 0B && title MindBridge Backend && uvicorn main:app --reload"

timeout /t 3 /nobreak > nul

echo  [2/2] Starting Frontend (HTTP Server)...
start cmd /k "cd /d D:\mindbridge && color 0A && title MindBridge Frontend && python -m http.server 3000"

timeout /t 3 /nobreak > nul

echo.
echo  Both servers are starting...
echo  Opening browser in 3 seconds...
echo.

timeout /t 3 /nobreak > nul

start http://localhost:3000/index.html

echo  Done! MindBridge is running at http://localhost:3000
echo.
pause
