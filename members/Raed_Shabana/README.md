# Raed Shabana

**Software Engineering — Simulation, dashboard, data and system integration**

## Task overview

| Task | Required skills | Output |
| --- | --- | --- |
| R1 — Shared data model | Python dictionaries and classes; JSON/CSV; types, units and validation; factory terminology. | Scenario and event schemas, reference records and integrated configuration. |
| R2 — Factory simulation | Python functions/classes; event simulation; seeded randomness; debugging. | Reference simulation engine and native factory scenarios. |
| R3 — Simulation data and event history | JSON/CSV serialization; SQLite; state versions and file I/O. | Persistent history, state snapshots, JSON and CSV exports. |
| R4 — Backend API | HTTP methods and status codes; REST; FastAPI; input validation. | Loopback-only REST API with command validation and error responses. |
| R5 — Dashboard and visual interface | HTML, CSS, JavaScript; fetch; data visualization; accessibility. | Browser 3D HMI and terminal monitor; original C# client preserved. |
| R6 — System integration | Module interfaces; Git; API debugging; event/state consistency; integration testing. | Shared runtime and database, mode-specific OIP connection, virtual command audit and native factory files. |
| R7 — Testing and usability | pytest; regression and integration tests; dependencies; performance and debugging. | Application and shared test suite, Windows launch scripts and final technical documentation. |

## Detailed tasks

### R1 — Shared data model

- **Status:** Implemented in shared release.
- **Required skills:** Python dictionaries and classes; JSON/CSV; types, units and validation; factory terminology.
- **Work:** Define scenario, job, machine, worker and event records.
- **Deliverable:** Scenario and event schemas, reference records and integrated configuration.
- **Complete when / evidence:** Configuration and reference catalog are readable by simulation and analytics; catalog matches engine output.
- **Dependencies / collaboration:** E1–E3; A1
- **Files:** src/backend/config.py; src/config/; src/dataset.json.
- **Learning resources:** [Python](https://docs.python.org/3/tutorial/), [FastAPI](https://fastapi.tiangolo.com/tutorial/), [pytest](https://docs.pytest.org/en/stable/)

### R2 — Factory simulation

- **Status:** Implemented in reference and native models.
- **Required skills:** Python functions/classes; event simulation; seeded randomness; debugging.
- **Work:** Model arrivals, processing, queues, resources and machine faults; start with a deterministic line.
- **Deliverable:** Reference simulation engine and native factory scenarios.
- **Complete when / evidence:** Normal, high-demand and fault results match the analytical reference; repeatability and independent capacity tests pass.
- **Dependencies / collaboration:** R1; E1–E2
- **Files:** src/backend/reference_engine.py; factory/native/; tests/test_shared_release.py.
- **Learning resources:** [Python](https://docs.python.org/3/tutorial/), [FastAPI](https://fastapi.tiangolo.com/tutorial/), [pytest](https://docs.pytest.org/en/stable/)

### R3 — Simulation data and event history

- **Status:** Implemented.
- **Required skills:** JSON/CSV serialization; SQLite; state versions and file I/O.
- **Work:** Capture events, run metadata, state changes and export results.
- **Deliverable:** Persistent history, state snapshots, JSON and CSV exports.
- **Complete when / evidence:** API and storage regression tests pass; run history and export are available.
- **Dependencies / collaboration:** R1–R2; A1
- **Files:** src/backend/database.py; src/backend/runtime.py; tests/test_runtime_api.py.
- **Learning resources:** [Python](https://docs.python.org/3/tutorial/), [FastAPI](https://fastapi.tiangolo.com/tutorial/), [pytest](https://docs.pytest.org/en/stable/)

### R4 — Backend API

- **Status:** Implemented.
- **Required skills:** HTTP methods and status codes; REST; FastAPI; input validation.
- **Work:** Expose scenarios, state, analytics, exports and virtual commands.
- **Deliverable:** Loopback-only REST API with command validation and error responses.
- **Complete when / evidence:** Tested requests return consistent state and invalid or unsafe virtual commands are rejected and logged.
- **Dependencies / collaboration:** R2–R3; A2, A5–A6
- **Files:** src/backend/server.py; src/backend/command_validator.py; tests/test_academic_r1_r8.py.
- **Learning resources:** [Python](https://docs.python.org/3/tutorial/), [FastAPI](https://fastapi.tiangolo.com/tutorial/), [pytest](https://docs.pytest.org/en/stable/)

### R5 — Dashboard and visual interface

- **Status:** Implemented; full keyboard walkthrough not recorded.
- **Required skills:** HTML, CSS, JavaScript; fetch; data visualization; accessibility.
- **Work:** Build scenario controls, equipment and queue views, KPI comparisons, alarms, events and export.
- **Deliverable:** Browser 3D HMI and terminal monitor; original C# client preserved.
- **Complete when / evidence:** Browser interface and export work in tested cases; renderer fallback tests pass; Windows operation reported successful.
- **Dependencies / collaboration:** R4; A2; E3
- **Files:** src/frontend/; src/terminal/; ScadaHmi/.
- **Learning resources:** [Python](https://docs.python.org/3/tutorial/), [FastAPI](https://fastapi.tiangolo.com/tutorial/), [pytest](https://docs.pytest.org/en/stable/)

### R6 — System integration

- **Status:** Implemented for reference mode; native desktop verification partial.
- **Required skills:** Module interfaces; Git; API debugging; event/state consistency; integration testing.
- **Work:** Connect simulator, analytics, decision validation, data and UI.
- **Deliverable:** Shared runtime and database, mode-specific OIP connection, virtual command audit and native factory files.
- **Complete when / evidence:** Reference-mode integration tests pass; mocked OIP interface passes. Full desktop Live Link remains a separate check.
- **Dependencies / collaboration:** R2–R5; A3–A6
- **Files:** src/backend/runtime.py; src/backend/live_link.py; tests/test_live_link.py.
- **Learning resources:** [Python](https://docs.python.org/3/tutorial/), [FastAPI](https://fastapi.tiangolo.com/tutorial/), [pytest](https://docs.pytest.org/en/stable/)

### R7 — Testing and usability

- **Status:** Implemented in tested scope.
- **Required skills:** pytest; regression and integration tests; dependencies; performance and debugging.
- **Work:** Add repeatable tests, fix integration issues and document local launch.
- **Deliverable:** Application and shared test suite, Windows launch scripts and final technical documentation.
- **Complete when / evidence:** 22 development-package tests pass; Windows operation reported successful. No full keyboard or timed desktop result is recorded.
- **Dependencies / collaboration:** R6; E7; A6
- **Files:** tests/; src/docs/; src/scripts/.
- **Learning resources:** [Python](https://docs.python.org/3/tutorial/), [FastAPI](https://fastapi.tiangolo.com/tutorial/), [pytest](https://docs.pytest.org/en/stable/)

## Shared foundation

Git, local API integration, reproducible simulation and documented verification. The integrated release is team work; individual member prototypes remain separate.

## Personal records

[Work log](LOG.md) · [AI log](AI_LOG.md) · [Checkpoints](CHECKPOINT.md) · [Tasks](TASKS.md)

## Source and dataset

[Personal source](src/) · [Reference dataset](src/dataset.json) · [C# SCADA HMI](ScadaHmi/)

[Shared source](../../src/) · [Shared dataset](../../src/dataset.json) · [Shared tests](../../tests/)
