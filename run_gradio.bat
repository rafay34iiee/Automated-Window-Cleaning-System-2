@echo off
REM Gradio Interface Launcher for Window Cleaning System
REM Windows Batch Script

echo.
echo ========================================================================
echo    WINDOW CLEANING SYSTEM - GRADIO WEB INTERFACE LAUNCHER
echo ========================================================================
echo.

REM Check if Python is installed
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo Error: Python is not installed or not in PATH
    echo Please install Python 3.8+ from python.org
    pause
    exit /b 1
)

REM Check if gradio is installed
python -c "import gradio" >nul 2>&1
if %errorlevel% neq 0 (
    echo Installing required packages...
    pip install gradio==4.26.0 fastapi pydantic
    if %errorlevel% neq 0 (
        echo Error: Failed to install packages
        pause
        exit /b 1
    )
)

echo.
echo Step 1: Checking configuration...
if not exist config.py (
    echo Error: config.py not found
    echo Please create config.py with your hardware settings
    pause
    exit /b 1
)

echo Step 2: Starting Gradio interface...
echo.
echo Starting server...
echo.

REM Parse command line arguments
set PORT=7860
set SHARE=false

if not "%1"=="" (
    set PORT=%1
)

if "%2"=="--share" (
    set SHARE=true
)

echo ========================================================================
echo Server Information:
echo.
echo URL: http://localhost:%PORT%
echo.
echo Tips:
echo - Open the URL above in your web browser
echo - Ensure ESP32-CAM is powered and connected to WiFi
echo - Check config.py for correct IP and COM port
echo.
echo To stop the server: Press Ctrl+C
echo ========================================================================
echo.

python app_gradio.py %PORT%

if %errorlevel% neq 0 (
    echo.
    echo Error: Failed to start Gradio interface
    echo.
    pause
    exit /b 1
)

pause
