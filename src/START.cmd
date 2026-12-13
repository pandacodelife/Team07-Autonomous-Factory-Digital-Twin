@echo off
setlocal
cd /d "%~dp0"
if exist ".venv\Scripts\activate.bat" call .venv\Scripts\activate.bat
echo [TEAM07] Running preflight check...
python scripts\doctor.py || (echo Preflight failed. & exit /b 1)
netstat -ano | findstr ":8000 " | findstr "LISTENING" >nul && (
    echo ERROR: Port 8000 is already occupied. Run STOP.cmd or free port 8000 before starting.
    exit /b 1
)
echo [TEAM07] Starting local FastAPI backend on http://127.0.0.1:8000 ...
start "TEAM07-API" /B cmd /c "python -m uvicorn backend.server:app --host 127.0.0.1 --port 8000 > data\live\server.log 2>&1"
timeout /t 2 /nobreak >nul
powershell -Command "try { (Invoke-WebRequest -UseBasicParsing http://127.0.0.1:8000/api/health -TimeoutSec 4).StatusCode } catch { exit 1 }" || (
    echo ERROR: Backend did not respond on 127.0.0.1:8000/api/health. Check data\live\server.log.
    exit /b 1
)
echo [TEAM07] Opening Web HMI at http://127.0.0.1:8000/
start "" "http://127.0.0.1:8000/"
echo [TEAM07] Launching Terminal Monitor (Ctrl+C to close TUI; run STOP.cmd to stop backend)...
python terminal\tui.py --api http://127.0.0.1:8000
