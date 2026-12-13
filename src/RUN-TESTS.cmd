@echo off
setlocal
cd /d "%~dp0.."
if exist "src\.venv\Scripts\python.exe" (
  src\.venv\Scripts\python.exe -m pytest -q tests
) else if exist ".venv\Scripts\python.exe" (
  .venv\Scripts\python.exe -m pytest -q tests
) else (
  python -m pytest -q tests
)
exit /b %errorlevel%
