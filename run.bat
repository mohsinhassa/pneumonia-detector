@echo off
setlocal enabledelayedexpansion

:: ── Always run from this .bat file's own folder ──
cd /d "%~dp0"

title Pneumonia Detection AI - Launcher
cls
echo =======================================================================
echo              PNEUMONIA DETECTION AI SYSTEM LAUNCHER
echo =======================================================================
echo.

:: ── Store the project root as a short variable ──
set "ROOT=%~dp0"

:: ── Check for Python ──
echo [1/4] Checking Python installation...
python --version >nul 2>&1
if !errorlevel! neq 0 (
    echo.
    echo [ERROR] Python is not installed or not in PATH.
    echo Download Python 3.9+ from https://www.python.org/
    echo Make sure to check "Add Python to PATH" during installation.
    echo.
    pause
    exit /b 1
)
for /f "tokens=*" %%v in ('python --version 2^>^&1') do echo        %%v found.
echo.

:: ── Check for Node.js ──
echo [2/4] Checking Node.js installation...
node --version >nul 2>&1
if !errorlevel! neq 0 (
    echo.
    echo [ERROR] Node.js is not installed or not in PATH.
    echo Download Node.js LTS from https://nodejs.org/
    echo.
    pause
    exit /b 1
)
for /f "tokens=*" %%v in ('node --version 2^>^&1') do echo        Node.js %%v found.
echo.

:: ── Set up Backend ──
echo [3/4] Setting up Python Backend...
cd /d "!ROOT!backend"

if not exist venv (
    echo        Creating virtual environment...
    python -m venv venv
    if !errorlevel! neq 0 (
        echo [ERROR] Failed to create virtual environment.
        pause
        exit /b 1
    )
)

echo        Activating virtual environment...
call venv\Scripts\activate.bat

echo        Installing Python packages (skips already-installed)...
pip install --quiet fastapi uvicorn python-multipart python-dotenv reportlab langchain-openai langchain-core langchain-mistralai
echo        Backend dependencies ready.

if not exist .env (
    echo.
    echo [NOTICE] No .env file found in backend folder.
    set /p "USER_KEY=Paste your OpenRouter API Key and press Enter (or just press Enter to skip): "
    if "!USER_KEY!"=="" (
        echo OPENROUTER_API_KEY=>.env
        echo        Created empty .env -- edit backend\.env later with your key.
    ) else (
        echo OPENROUTER_API_KEY=!USER_KEY!>.env
        echo        API key saved to .env
    )
)
echo.

:: ── Set up Frontend ──
echo [4/4] Setting up Next.js Frontend...
cd /d "!ROOT!frontend"

if not exist node_modules (
    echo        Installing node packages -- this may take a minute...
    call npm install
    if !errorlevel! neq 0 (
        echo [ERROR] npm install failed.
        pause
        exit /b 1
    )
)
echo        Frontend dependencies ready.
echo.

:: ── Create helper scripts for clean subprocess launching ──
cd /d "!ROOT!"

echo =======================================================================
echo   Starting Backend and Frontend servers in separate windows...
echo =======================================================================
echo.

:: Write a temporary backend launcher
> "_start_backend.bat" (
    echo @echo off
    echo title Pneumonia Detector - Backend
    echo cd /d "!ROOT!backend"
    echo call venv\Scripts\activate.bat
    echo echo.
    echo echo Backend server starting on http://localhost:8000
    echo echo Press Ctrl+C to stop.
    echo echo.
    echo uvicorn app:app --reload --port 8000
    echo pause
)

:: Write a temporary frontend launcher
> "_start_frontend.bat" (
    echo @echo off
    echo title Pneumonia Detector - Frontend
    echo cd /d "!ROOT!frontend"
    echo echo.
    echo echo Frontend server starting on http://localhost:3000
    echo echo Press Ctrl+C to stop.
    echo echo.
    echo call npm run dev:no-reload
    echo pause
)

:: Launch both in new windows
start "" "_start_backend.bat"
timeout /t 3 >nul
start "" "_start_frontend.bat"

echo Waiting for servers to start...
timeout /t 6 >nul

echo Opening browser...
start "" http://localhost:3000

echo.
echo =======================================================================
echo   SYSTEM IS RUNNING!
echo.
echo   Backend  :  http://localhost:8000
echo   Frontend :  http://localhost:3000
echo.
echo   Keep the two server windows open while using the application.
echo   To stop everything, close those windows.
echo =======================================================================
echo.
pause

:: Clean up temporary launchers
del /q "_start_backend.bat" 2>nul
del /q "_start_frontend.bat" 2>nul
