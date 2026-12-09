# Raed's initial working prototype

> The current C# HMI and operator instructions are in [ScadaHmi/README.md](ScadaHmi/README.md). The notes below describe the initial reference model.

This starter implements the two-station reference model from Assignment 2, section 6. It is a virtual model only, not an operational industrial digital twin.

## Run locally (Windows PowerShell, from repository root)

Python 3.10+ is required. Use a virtual environment without changing PowerShell execution policy:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r members/Raed_Shabana/requirements.txt
$env:PYTHONPATH = 'members/Raed_Shabana/src'
.\.venv\Scripts\python.exe -m unittest discover -s members/Raed_Shabana/tests -v
.\.venv\Scripts\python.exe -m uvicorn factory.api:local_app --factory --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000 in a browser. Select a scenario, run it, inspect the final machine state and event history, and export CSV or JSON. API documentation: http://127.0.0.1:8000/docs. Stop the server using Ctrl+C. The database defaults to `~/.team07-factory/runs.sqlite`; `FACTORY_DB` overrides it. Do not expose the server to the network.

## Actual test results

| Scenario | Orders | Completed | Unfinished | Throughput (jobs/h) | Mean queue wait (min) | Mean WIP (jobs) |
|---|---:|---:|---:|---:|---:|---:|
| Normal | 80 | 79 | 1 | 9.875 | 0.00 | 1.66 |
| High demand | 120 | 79 | 41 | 9.875 | 78.00 | 21.66 |
| Machine fault | 80 | 69 | 11 | 8.625 | 42.61 | 8.39 |

Eight unittest cases passed in the development environment (including multiple scenarios, validation, repeatability, fault interruption, storage and HTTP requests). The test covers serving the HTML/JS but does not automate browser interactions. Windows launch has not been tested on the target laptop.

## Handoff and scope

- Python standard library for the restricted deterministic FIFO event model; FastAPI for the backend. SimPy is not installed in the development environment; it remains an option when adding resource contention.
- The summary values are temporary reference calculations; Alaa owns the final analytics, policy comparisons and validated virtual commands. No command endpoint is currently implemented.
- Eymen must confirm factory assumptions and independently validate results. Workers, transport, finite buffers, random failures and paired-seed policy comparison are future work. The seed is saved but does not influence this deterministic case.
- Events, final state and scenario settings are persisted in SQLite. No live playback or real-time progress updates yet. No physical equipment connection.
- The code is in Raed's personal folder pending integration into shared source with the team. R1–R7 are not all complete.
