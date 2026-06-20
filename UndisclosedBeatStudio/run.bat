@echo off
title Undisclosed Beat Studio
cd /d "%~dp0"
python main.py
if %errorlevel% neq 0 (
    echo.
    echo [ERROR] Application failed to start.
    echo Make sure you ran install.bat first.
    echo.
    pause
)
