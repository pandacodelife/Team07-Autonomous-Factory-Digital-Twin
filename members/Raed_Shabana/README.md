# Raed Shabana

**Software Engineering — Simulation, dashboard, data and system integration**

## Task overview

| Task | Required skills | Output |
| --- | --- | --- |
| R1 — Shared data model | Python dictionaries and classes; JSON/CSV; data types, units and validation; basic factory terminology. | Example scenario and event schemas with sample records. |
| R2 — Factory simulation | Python functions/classes; discrete-event simulation; SimPy resources, processes and timeouts; seeded randomness; debugging. | Runnable simulation producing event history and machine states. |
| R3 — Simulation data and event history | JSON/CSV serialization; SQLite tables and basic SQL; data schemas, state versions and file I/O. | Persistent or exportable run data with unique IDs and scenario/seed metadata. |
| R4 — Backend API | HTTP methods/status codes; REST; FastAPI routing and input validation; exceptions; JSON. | Local API with documented endpoints and error responses. |
| R5 — Dashboard and visual interface | HTML, CSS, JavaScript; fetch and JSON; charting; accessibility; loading/error/empty states. | Browser dashboard connected to live simulation/API data. |
| R6 — System integration | Module interfaces; Git merge basics; API debugging; event/state consistency; integration testing. | One end-to-end application flow with traceable run/state IDs. |
| R7 — Testing and usability | pytest; regression and integration tests; dependency management; performance basics; bug diagnosis. | Test suite and reproducible local demonstration. |

## Detailed tasks

### R1 — Shared data model

- [ ] **Status:** Open
- **Required skills:** Python dictionaries and classes; JSON/CSV; data types, units and validation; basic factory terminology.
- **Work:** Define scenario, job, machine, worker and event records. Agree IDs, timestamps, units and run identifiers with the team.
- **Deliverable:** Example scenario and event schemas with sample records.
- **Complete when:** The same example is understood and read by simulation, analytics and validation.
- **Dependencies / collaboration:** E1–E3; A1
- **Learning resources:** [Python](https://docs.python.org/3/tutorial/), [GitHub](https://docs.github.com/en/get-started)

### R2 — Factory simulation

- [ ] **Status:** Open
- **Required skills:** Python functions/classes; discrete-event simulation; SimPy resources, processes and timeouts; seeded randomness; debugging.
- **Work:** Model arrivals, processing, queues, finite resources, workers and machine faults/repairs. Start with a deterministic small line.
- **Deliverable:** Runnable simulation producing event history and machine states.
- **Complete when:** Known small example matches E4; same inputs and seed give identical KPI-relevant events.
- **Dependencies / collaboration:** R1; E1–E2
- **Learning resources:** [Python](https://docs.python.org/3/tutorial/), [SimPy](https://simpy.readthedocs.io/en/latest/)

### R3 — Simulation data and event history

- [ ] **Status:** Open
- **Required skills:** JSON/CSV serialization; SQLite tables and basic SQL; data schemas, state versions and file I/O.
- **Work:** Capture job/machine/worker events, simulation timestamps, run metadata, state changes and export results.
- **Deliverable:** Persistent or exportable run data with unique IDs and scenario/seed metadata.
- **Complete when:** Alaa can calculate metrics from the export; runs remain distinguishable and queryable.
- **Dependencies / collaboration:** R1–R2; A1
- **Learning resources:** [Python](https://docs.python.org/3/tutorial/), [SQLite](https://sqlite.org/docs.html)

### R4 — Backend API

- [ ] **Status:** Open
- **Required skills:** HTTP methods/status codes; REST; FastAPI routing and input validation; exceptions; JSON.
- **Work:** Expose scenario selection, run creation, state, KPI results and export; connect analytics and virtual commands without duplicating their rules.
- **Deliverable:** Local API with documented endpoints and error responses.
- **Complete when:** Valid requests work; malformed input is rejected; outputs match the simulator and analytics.
- **Dependencies / collaboration:** R2–R3; A2, A5–A6
- **Learning resources:** [FastAPI](https://fastapi.tiangolo.com/tutorial/), [pytest](https://docs.pytest.org/en/stable/)

### R5 — Dashboard and visual interface

- [ ] **Status:** Open
- **Required skills:** HTML, CSS, JavaScript; fetch and JSON; charting; accessibility; loading/error/empty states.
- **Work:** Build scenario controls, machine and queue views, KPI cards, comparisons, event history and export.
- **Deliverable:** Browser dashboard connected to live simulation/API data.
- **Complete when:** A teammate can run two scenarios, inspect results and export data without editing code.
- **Dependencies / collaboration:** R4; A2; E3
- **Learning resources:** [MDN](https://developer.mozilla.org/en-US/docs/Learn_web_development)

### R6 — System integration

- [ ] **Status:** Open
- **Required skills:** Module interfaces; Git merge basics; API debugging; event/state consistency; integration testing.
- **Work:** Connect simulator, analytics, scheduler, validator and UI; display recommendation reasons and rejected/accepted command history.
- **Deliverable:** One end-to-end application flow with traceable run/state IDs.
- **Complete when:** The UI, exported data and analytics agree; rejected commands do not change virtual state.
- **Dependencies / collaboration:** R2–R5; A3–A6
- **Learning resources:** [GitHub](https://docs.github.com/en/get-started), [FastAPI](https://fastapi.tiangolo.com/tutorial/), [pytest](https://docs.pytest.org/en/stable/)

### R7 — Testing and usability

- [ ] **Status:** Open
- **Required skills:** pytest; regression and integration tests; dependency management; performance basics; bug diagnosis.
- **Work:** Add repeatable tests, fix integration issues, document real launch steps once code exists and review usability with the team.
- **Deliverable:** Test suite and reproducible local demonstration.
- **Complete when:** Fresh setup works with documented dependencies; core flow passes tests; limitations are known.
- **Dependencies / collaboration:** R6; E7; A6
- **Learning resources:** [pytest](https://docs.pytest.org/en/stable/), [Python](https://docs.python.org/3/tutorial/)

## Shared foundation

GitHub web editing, commits and pull requests; reading project data; research and source evaluation; explaining and verifying AI-assisted work. Basic Python is useful for all members, but industrial-engineering deliverables may be diagrams, spreadsheets or calculations.

## Personal records

[Work log](LOG.md) · [AI log](AI_LOG.md) · [Checkpoints](CHECKPOINT.md)

## Source and dataset

[Personal source folder](src/) — individual implementation, prototypes and calculations.

[dataset.json](src/dataset.json) — scenario inputs, runs, events, state snapshots, api test cases, dashboard test cases. The dataset is currently empty.

[Shared source](../../src/) · [Shared dataset](../../src/dataset.json)
