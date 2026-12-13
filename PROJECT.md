# Project plan

**Status:** Final integrated application available; shared-source update prepared for team review.

## Initial goal

Build a local, software-only virtual factory to compare scheduling, maintenance and resource decisions. Show throughput, queue waiting, work-in-progress (WIP), utilization and downtime without connecting to physical equipment.

## Development milestones

| Step | What to build | Lead / support | Status and evidence |
| --- | --- | --- | --- |
| 1 | Process, inputs, KPI definitions and data format | Eymen / both SE members | Reference scenarios and configuration documented. |
| 2 | Simulate jobs, machines, queues, workers and faults | Raed / Eymen | Reference engine and four native OIP scenes available. |
| 3 | Compute KPIs and compare decisions | Alaa / Eymen | Three reference cases and ten-seed policy comparison verified. |
| 4 | API, dashboard and scenario selection | Raed / Alaa | Browser HMI and terminal share local API; exports tested. |
| 5 | Validate and record virtual controls | Alaa / Raed | Accepted and rejected command cases tested; state and audit records available. |
| 6 | Integrate, test and improve | All | Integrated release imported; Windows operation reported; shared package passes 22 tests. |

## System architecture

```mermaid
flowchart LR
    P[Scenario data] --> S[Reference engine]
    S <--> R[Runtime manager]
    O[Native OIP factory] <--> L[Local Live Link]
    L <--> R
    R <--> V[Virtual command validation]
    R --> K[KPI and policy analysis]
    R <--> DB[(SQLite)]
    R <--> API[FastAPI]
    API <--> H[Browser HMI]
    API <--> T[Terminal HMI]
```

**Technology stack:** Python, FastAPI, SQLite, HTML/CSS/JavaScript, native OIP scene and virtual PLC logic. The original C# HMI is preserved in the member prototype, not a second backend.

## Quality checks

| Requirement | Evidence | Status |
| --- | --- | --- |
| R1 — three scenarios | Reference completions 79 / 79 / 69; waiting and WIP recorded | Pass in reference model |
| R2 — repeatability | Three equal KPI runs per scenario | Pass |
| R3 — policy comparison | Ten shared seeds; output and downtime comparison | Pass |
| R4 — virtual command validation | Accepted, duplicate, stale, fault and physical-action cases | Pass in tested cases |
| R5 — laptop operation and exports | API export checks; successful Windows operation reported | Pass in tested scope |
| R6 — worker monitoring | 85% / 90% boundary checked | Pass |
| R7 — HMI readability | Text contrast and state labels; keyboard walkthrough not recorded | Partly verified |
| R8 — virtual-only scope | Loopback interface and rejection of physical commands | Pass in tested scope |

The final shared source is in `src/`; shared checks are in `tests/`; native scenes are in `factory/`. The two models have different boundaries. Native desktop Live Link and timed soak measurements are not recorded.

## Learning references

- [Python tutorial](https://docs.python.org/3/tutorial/)
- [FastAPI](https://fastapi.tiangolo.com/tutorial/)
- [SQLite](https://sqlite.org/docs.html)
- [Git documentation](https://git-scm.com/doc)
- [WCAG 2.2](https://www.w3.org/TR/WCAG22/)

The proposal and analysis describe the initial research and design choices. See [architecture](src/docs/ARCHITECTURE.md), [verification](tests/README.md), and [native verification](factory/engineering/VERIFICATION.md).
