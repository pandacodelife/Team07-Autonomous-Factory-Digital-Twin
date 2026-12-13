@echo off
setlocal
cd /d "%~dp0"
if exist ".venv\Scripts\activate.bat" call .venv\Scripts\activate.bat
echo [TEAM07] 1/3 Hardware & Environment Diagnostics
python scripts\doctor.py
echo [TEAM07] 2/3 Academic & Backend Automated Test Suite
pytest tests -v
echo [TEAM07] 3/3 OIP Live Link Read-Only Check (127.0.0.1:5190)
powershell -Command "if ($env:TEAM07_OIP_TOKEN) { Invoke-RestMethod -Uri 'http://127.0.0.1:5190/v1/hello' -Headers @{ Authorization = 'Bearer ' + $env:TEAM07_OIP_TOKEN } } else { Write-Host 'TEAM07_OIP_TOKEN not set; skipping Live Link probe.' }"
