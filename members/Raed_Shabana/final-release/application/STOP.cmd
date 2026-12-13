@echo off
setlocal
echo [TEAM07] Stopping TEAM07 backend processes listening on 127.0.0.1:8000...
for /f "tokens=5" %%a in ('netstat -ano ^| findstr "127.0.0.1:8000" ^| findstr "LISTENING"') do (
    taskkill /PID %%a /F >nul 2>&1 && echo Stopped PID %%a
)
echo [TEAM07] Done.
