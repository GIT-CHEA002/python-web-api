@echo off
REM Start the Flask API server for development (Windows)
REM Usage: start-local.bat

setlocal enabledelayedexpansion

echo.
echo PythonIOT API Server
echo ====================
echo.

REM Check if .env exists, if not create from example
if not exist ".env" (
    echo ^!^! .env file not found. Creating from .env.example...
    copy .env.example .env
    echo ^? Please edit .env with your credentials
)

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo X Python is not installed
    pause
    exit /b 1
)

REM Create virtual environment if it doesn't exist
if not exist "venv" (
    echo Creating virtual environment...
    python -m venv venv
)

REM Activate virtual environment
echo Activating virtual environment...
call venv\Scripts\activate.bat

REM Install/upgrade dependencies
echo Installing dependencies...
python -m pip install --upgrade pip
pip install -r requirements.txt

REM Load environment variables from .env
for /f "tokens=1,2 delims==" %%A in (.env) do (
    set "%%A=%%B"
)

echo.
echo ^+ Environment setup complete!
echo.
echo ^- Starting API server on http://localhost:5000
echo ^- Health check: http://localhost:5000/api/health
echo.
echo Press Ctrl+C to stop the server
echo.

REM Run Flask app
python -m flask run --host=0.0.0.0 --port=5000

pause
