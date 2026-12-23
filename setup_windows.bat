@echo off
cd /d "%~dp0"
py -3 -m venv .venv
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
if not exist .env copy .env.example .env
python -c "from core import connect,initialize; db=connect(); initialize(db); print('Database ready')"
echo EDIT THE .env FILE TO ENTER YOUR YOUTUBE API KEY.
pause
