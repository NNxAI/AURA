@echo off
REM AURA Project Stop Script for Windows

echo.
echo Stopping AURA Project...
echo.

REM Kill processes on port 8000 (Backend)
for /f "tokens=5" %%a in ('netstat -ano ^| findstr :8000 ^| findstr LISTENING') do (
    echo Stopping Backend (PID: %%a)
    taskkill /F /PID %%a >nul 2>&1
)

REM Kill processes on port 3000 (Frontend)
for /f "tokens=5" %%a in ('netstat -ano ^| findstr :3000 ^| findstr LISTENING') do (
    echo Stopping Frontend (PID: %%a)
    taskkill /F /PID %%a >nul 2>&1
)

echo.
echo AURA Project stopped
echo.
pause
