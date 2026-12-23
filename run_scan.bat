@echo off
cd /d "%~dp0"
"%~dp0.venv\Scripts\python.exe" "%~dp0youtube_collector.py" --mode both --max-terms 8 >> "%~dp0scan.log" 2>&1
