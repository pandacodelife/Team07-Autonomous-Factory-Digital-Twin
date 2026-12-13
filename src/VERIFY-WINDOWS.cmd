@echo off
setlocal
cd /d "%~dp0"
if exist ".venv\Scripts\activate.bat" call .venv\Scripts\activate.bat
python scripts\doctor.py || exit /b 1
call RUN-TESTS.cmd || exit /b 1
exit /b 0
