@echo off
setlocal
title Viral Hunter AI - One Click Start
cd /d "%~dp0"
if /i "%~1"=="--scan" (
    if not exist ".venv\Scripts\python.exe" exit /b 1
    ".venv\Scripts\python.exe" "youtube_collector.py" --mode both --max-terms 8 >> "scan.log" 2>&1
    exit /b
)
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0bootstrap_windows.ps1"
if errorlevel 1 (
    echo.
    echo Startup failed. See the error above.
    pause
)
