@echo off
setlocal
cd /d "%~dp0"
if not exist "data\live\exports" mkdir data\live\exports
powershell -Command "Invoke-WebRequest -UseBasicParsing http://127.0.0.1:8000/api/export/report.csv -OutFile data\live\exports\team07_scenarios_report.csv"
powershell -Command "Invoke-WebRequest -UseBasicParsing http://127.0.0.1:8000/api/export/report.json -OutFile data\live\exports\team07_evidence_report.json"
echo [TEAM07] Exported CSV and JSON evidence to data\live\exports\
