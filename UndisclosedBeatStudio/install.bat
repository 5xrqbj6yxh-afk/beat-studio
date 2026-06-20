@echo off
echo ============================================
echo   Undisclosed Beat Studio - Installer
echo ============================================
echo.

:: Check for Python
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [!] Python not found. Installing Python...
    echo.
    winget install Python.Python.3.12 --accept-package-agreements --accept-source-agreements
    if %errorlevel% neq 0 (
        echo [ERROR] Failed to install Python. Please install Python 3.12+ manually from python.org
        pause
        exit /b 1
    )
    echo [OK] Python installed. Please restart this script.
    pause
    exit /b 0
)

echo [OK] Python found.
python --version

:: Check for FFmpeg
where ffmpeg >nul 2>&1
if %errorlevel% neq 0 (
    echo [!] FFmpeg not found. Installing FFmpeg...
    winget install Gyan.FFmpeg --accept-package-agreements --accept-source-agreements
    if %errorlevel% neq 0 (
        echo [!] Winget FFmpeg install failed. Trying alternative method...
        echo [!] Please install FFmpeg manually: https://ffmpeg.org/download.html
    ) else (
        echo [OK] FFmpeg installed.
    )
) else (
    echo [OK] FFmpeg found.
)

:: Install Python dependencies
echo.
echo [*] Installing Python dependencies...
pip install -r requirements.txt
if %errorlevel% neq 0 (
    echo [!] Some dependencies may have failed. Trying with --user flag...
    pip install --user -r requirements.txt
)

echo.
echo ============================================
echo   Installation Complete!
echo ============================================
echo.
echo To run the app, double-click: run.bat
echo.
pause
