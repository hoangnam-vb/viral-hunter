@echo off
setlocal
title Viral Hunter AI - One Click Start
cd /d "%~dp0"
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0bootstrap_windows.ps1"
if errorlevel 1 (
    echo.
    echo Startup failed. See the error above.
    pause
)
