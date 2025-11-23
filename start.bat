@echo off
REM AURA Project Startup Script for Windows
REM This script starts both Backend (Django) and Frontend (React/Vite) servers

echo.
echo ======================================
echo    AURA Project Startup (Windows)
echo ======================================
echo.

SET PROJECT_DIR=%~dp0
SET BACKEND_DIR=%PROJECT_DIR%backend_maintenance
SET FRONTEND_DIR=%PROJECT_DIR%front_end 

echo Checking directories...
if not exist "%BACKEND_DIR%" (
    echo ERROR: Backend directory not found
    pause
    exit /b 1
)

if not exist "%FRONTEND_DIR%" (
    echo ERROR: Frontend directory not found
    pause
    exit /b 1
)

echo.
echo ======================================
echo    Installing Dependencies
echo ======================================
echo.

REM Install Backend Dependencies
echo Installing Python dependencies...
cd /d "%BACKEND_DIR%"
if not exist "venv" (
    echo Creating virtual environment...
    python -m venv venv
)
call venv\Scripts\activate.bat
pip install --upgrade pip
pip install -r requirements.txt
echo Backend dependencies installed!
echo.

REM Install Frontend Dependencies
echo Installing Node.js dependencies...
cd /d "%FRONTEND_DIR%"
if not exist "node_modules" (
    call npm install
) else (
    echo Node modules already installed
)
echo Frontend dependencies installed!
echo.

echo ======================================
echo    Setting up Database
echo ======================================
echo.

cd /d "%BACKEND_DIR%"
echo Running migrations...
python manage.py makemigrations
python manage.py migrate
echo Database ready!
echo.

echo ======================================
echo    Starting Servers
echo ======================================
echo.

REM Create logs directory
if not exist "%PROJECT_DIR%logs" mkdir "%PROJECT_DIR%logs"

REM Start Backend in new window
echo Starting Django Backend on http://localhost:8000
cd /d "%BACKEND_DIR%"
start "AURA Backend" cmd /k "venv\Scripts\activate.bat && python manage.py runserver 0.0.0.0:8000"
timeout /t 3 /nobreak >nul

REM Start Frontend in new window
echo Starting React Frontend on http://localhost:3000
cd /d "%FRONTEND_DIR%"
start "AURA Frontend" cmd /k "npm run dev"
timeout /t 3 /nobreak >nul

echo.
echo ======================================
echo    AURA Project is Running!
echo ======================================
echo.
echo Access Points:
echo   Frontend:  http://localhost:3000
echo   Backend:   http://localhost:8000
echo   API Docs:  http://localhost:8000/swagger/
echo   Admin:     http://localhost:8000/admin/
echo.
echo Two new windows have been opened for Backend and Frontend.
echo Close those windows to stop the servers.
echo.
pause
