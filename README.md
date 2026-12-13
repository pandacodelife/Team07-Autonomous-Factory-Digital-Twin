# Autonomous Factory Digital Twin

**Team 07 | Software Engineering × Industrial Engineering**

## Project overview

The Autonomous Factory Digital Twin is a local software-only manufacturing decision-support system. It represents a factory with machines, queues, transport and virtual controls. The application supports production scenarios, monitoring, policy comparison and data export. Native Open Industry Project (OIP) scenes provide an interactive factory simulation alongside the mathematical reference model.

**Current state:** the final application and expanded OIP scenes are implemented. The reference model and native scene have separate results; neither is connected to physical equipment.

![Factory dashboard](src/docs/screenshots/01_factory_3d_isometric_normal.png)

## Objectives and scope

- Compare normal demand, high demand and machine faults.
- Record production flow, waiting time, work in progress, downtime and resource utilization.
- Compare scheduling and maintenance policies across shared random seeds.
- Validate and audit virtual commands before applying changes.
- Provide browser and terminal monitoring, replay in the original prototype, and CSV/JSON exports.
- Run locally on a laptop without custom hardware.

## Factory model

```mermaid
flowchart LR
    R[Receiving] --> A[AGV transport]
    A --> M1[M1 machining]
    M1 --> B[FIFO buffer]
    B --> M2[M2 assembly]
    M2 --> Q[Quality control]
    Q --> D[Dispatch]
    Q --> X[Reject spur]
```

The native scene additionally includes wrapping and rack storage. The mathematical reference model isolates the two-station production calculation, with M1 at 4 minutes per job and M2 at 6 minutes per job. A shift is 480 simulated minutes. Native full scenes include 129 scene components and 137 connected tags.

## System architecture

```mermaid
flowchart LR
    H[Browser HMI] <--> A[FastAPI]
    T[Terminal HMI] <--> A
    A <--> R[Runtime manager]
    R <--> S[Reference simulation]
    R <--> V[Virtual command validator]
    R --> K[KPI and policy analysis]
    R <--> D[(SQLite)]
    R <--> L[Local OIP Live Link]
    L <--> O[Native virtual factory]
```

### Simulation engine

The reference engine tracks scenario timing, processing, queue waits, fault intervals, jobs and KPIs. OIP scenes implement a separate virtual factory with part behavior and virtual PLC logic. Mode selection is explicit; disconnected native telemetry is not silently replaced with reference values.

### Decision engine and autonomy

The analytics module compares FIFO/reactive maintenance with SPT/preventive maintenance using ten paired seeds. The runtime validates command identity, state version, target and virtual safety constraints, and records accepted and rejected commands. All decisions affect virtual equipment only.

### API and dashboard

| Method and route | Function |
| --- | --- |
| `GET /api/health` | Runtime status and virtual-only control flag |
| `GET /api/scenarios` | Available reference scenarios |
| `GET /api/state` | Current mode and runtime state |
| `POST /api/commands` | Validated virtual action |
| `GET /api/commands/history` | Command audit history |
| `GET /api/history` | Stored state history |
| `GET /api/events` | Runtime events |
| `GET /api/analytics/reference` | Reference scenario calculations |
| `GET /api/analytics/policy-comparison` | Paired policy experiment |
| `GET /api/export/report.csv` | Reference KPI export |
| `GET /api/export/report.json` | Full evidence export |

## Data architecture

`src/config/` holds input definitions. `src/data/` contains public benchmark data, provenance and experiment outputs. SQLite stores runtime histories and command decisions locally. `src/dataset.json` is the generated reference fixture catalog, not a collection of physical factory measurements.

### Shared record contracts

Scenario inputs identify time units, horizon, arrival interval, processing durations, fault conditions and seed. Runtime state includes mode, state version, machine/resource information and run identity. Commands include target, action, expected version and parameters. The original two-machine member API remains in `members/Raed_Shabana/src/` and has its own contract.

## Performance indicators

| Scenario | Orders | Completed | Unfinished | Throughput (jobs/h) | Mean waiting (min) | Mean WIP |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Normal | 80 | 79 | 1 | 9.875 | 0.00 | 1.66 |
| High demand | 120 | 79 | 41 | 9.875 | 78.00 | 21.66 |
| Machine fault | 80 | 69 | 11 | 8.625 | 42.61 | 8.39 |

The paired experiment changes mean completed jobs from 68.70 to 73.90 (+7.57%) and mean downtime from 36 to 22 minutes (−38.89%). These are simulated reference results. The native scene reports its own shift results separately.

## Experiments and validation

- 17 integrated application tests and 5 shared engineering checks passed in the reorganized development package.
- Seven native scripted tests passed in the supplied OIP verification.
- Windows operation was tested successfully by Raed.
- Full keyboard evaluation, detailed native desktop Live Link and a timed native soak are not recorded.

See [shared tests](tests/README.md), [application test evidence](src/docs/TEST_RESULTS.md) and [native verification](factory/engineering/VERIFICATION.md).

## Team and tasks

### [Raed Shabana](members/Raed_Shabana/README.md)

Software Engineering: simulation data, API, dashboard, event history, exports and integration.

### [Alaa Nassief](members/Alaa_Nassief/README.md)

Software Engineering: analytics, scheduling/maintenance decision rules and virtual command validation (assigned area).

### [Eymen Deniz](members/Eymen_Deniz/README.md)

Industrial Engineering: process design, resource assumptions, KPI calculations and engineering validation (assigned area).

The member folders preserve individual prototypes and records. The shared application is the integrated team deliverable.

## Technology stack

Python, FastAPI, Uvicorn, SQLite, HTML/CSS/JavaScript, Rich terminal UI and Open Industry Project. Node.js is used for renderer verification. The earlier C# Windows Forms client is retained as a reference prototype.

## Run on Windows

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe src/team07.py serve
```

Open http://127.0.0.1:8000. In a second terminal, run `.venv\Scripts\python.exe src/team07.py terminal`. Node.js must be available to run the renderer tests. The native `.oip` files can be opened in the installed OIP runtime.

## Development direction

The current deliverable supports reference-mode experiments and native factory scenarios. Future work includes stronger desktop Live Link validation, sustained native runtime measurements and a representative keyboard usability evaluation.

## Repository structure

- [`src/`](src/README.md): shared application source, configuration, datasets and documentation.
- [`factory/`](factory/engineering/README.md): native factory files and editable scenes.
- [`tests/`](tests/README.md): shared automated tests.
- [`members/`](members/): individual tasks, development records and earlier prototypes.
- [`PROJECT.md`](PROJECT.md): requirements and project milestones.
- [`TEAM_LOG.md`](TEAM_LOG.md): dated project records.

## Research and technical references

- [FastAPI documentation](https://fastapi.tiangolo.com/)
- [SQLite documentation](https://sqlite.org/docs.html)
- [WCAG 2.2](https://www.w3.org/TR/WCAG22/)
- [Architecture](src/docs/ARCHITECTURE.md)
- [Dataset sources and licenses](src/data/DATA_SOURCES.md)
- [Native engineering evidence](factory/engineering/VERIFICATION.md)
