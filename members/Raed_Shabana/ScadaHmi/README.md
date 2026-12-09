# C# Factory SCADA HMI

Windows Forms (.NET 10) client for the existing virtual factory API. The Python simulation and SQLite database remain the single source of data. The browser HMI remains available. The C# interface uses only the loopback API at `http://127.0.0.1:8000/`.

## Start (PowerShell, repository root)

Install Python 3.10+ and the .NET 10 SDK. Start the simulation API in one terminal:

```powershell
python -m pip install -r members/Raed_Shabana/requirements.txt
$env:PYTHONPATH = 'members/Raed_Shabana/src'
python -m uvicorn factory.api:local_app --factory --host 127.0.0.1 --port 8000
```

Open another terminal in the repository root:

```powershell
dotnet build members/Raed_Shabana/ScadaHmi/ScadaHmi.csproj
dotnet run --project members/Raed_Shabana/ScadaHmi/ScadaHmi.csproj
```

## Operator workflow

- Choose a scenario, seed, arrival jitter and dedicated operators; select Run scenario.
- Inspect shift totals, machine states, queues, work in progress, operator workload and active fault labels.
- Move the timeline or select Play to replay the saved events. Fault scenario: minute 150 shows M2 in FAULT; minute 184 shows the repair transition.
- Filter the event list to fault and interruption events; load previous runs and export event CSV, summary CSV or JSON.
- Refresh API reconnects after an interruption. Start/Pause changes only local replay, not machine operation.

Worker review is a planning indicator above 85% utilization, based on dedicated operators. The application is simulation-only, with no PLC, physical machine connection or control endpoint.
