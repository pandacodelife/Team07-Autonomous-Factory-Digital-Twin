@echo off
setlocal
echo [TEAM07] Installing Python dependencies into local virtual environment...
cd /d "%~dp0"
where python >nul 2>&1 || (echo ERROR: Python 3.10+ not found in PATH. & exit /b 1)
if not exist ".venv" python -m venv .venv
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip >nul
pip install -r requirements.txt
python scripts\doctor.py
echo [TEAM07] Installation complete. Run START.cmd to launch.
