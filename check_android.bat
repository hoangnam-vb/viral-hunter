@echo off
cd /d "%~dp0"
if exist .venv\Scripts\python.exe (
    .venv\Scripts\python.exe android_publisher.py status
) else (
    py -3 android_publisher.py status
)
pause
