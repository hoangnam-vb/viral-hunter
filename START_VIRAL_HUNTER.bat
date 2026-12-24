@echo off
setlocal
title Viral Hunter AI - One Click Start
cd /d "%~dp0" || exit /b 1
if /i "%~1"=="--scan" (
    powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0bootstrap_windows.ps1" -Scan
) else (
    powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0bootstrap_windows.ps1"
)
set "rc=%errorlevel%"
if "%rc%"=="0" exit /b 0
if not "%rc%"=="37" (
    if not exist "local_data\logs" mkdir "local_data\logs"
    for %%F in ("local_data\logs\launcher.log") do if exist "%%~F" if %%~zF GEQ 5242700 (
        move /y "local_data\logs\launcher.log.2" "local_data\logs\launcher.log.3" >nul 2>&1
        move /y "local_data\logs\launcher.log.1" "local_data\logs\launcher.log.2" >nul 2>&1
        move /y "local_data\logs\launcher.log" "local_data\logs\launcher.log.1" >nul
    )
    >>"local_data\logs\launcher.log" echo Launcher failed %date% %time% exit %rc% && echo Log: "%~dp0local_data\logs\launcher.log"
)
echo Khong the khoi dong. Kiem tra PowerShell, mang va quyen ghi thu muc.
if /i not "%~1"=="--scan" pause
exit /b %rc%
