# Project plan

**Status:** Proposed.

## Initial goal
Build a local, software-only virtual factory to compare scheduling, maintenance and resource decisions. Show throughput, queue waiting, work-in-progress (WIP), utilization and downtime. No physical factory is connected.

## Development milestones

| Step | What to build | Lead / support | Done when |
| --- | --- | --- | --- |
| 1 | Agree on process, inputs, KPI definitions and data format | Eymen / both SE members | One understandable example factory and shared data contract |
| 2 | Simulate jobs, machines, queues, workers and faults | Raed / Eymen | Repeatable seeded run and exported events |
| 3 | Compute KPIs and compare simple decisions | Alaa / Eymen | Baseline metrics match independent calculations |
| 4 | API, dashboard and scenario selection | Raed / Alaa | User can run a scenario and see the correct results |
| 5 | Validate virtual control actions and record decisions | Alaa / Raed | Accepted and rejected commands leave a trace |
| 6 | Integrate, test and improve | All | One reproducible end-to-end demonstration |



## Suggested architecture

```mermaid
flowchart LR
    P[Factory process and scenarios] --> S[Simulation]
    S --> E[Events and state]
    E --> A[Analytics and KPIs]
    A --> C[Decision rules and scheduling]
    C --> V[Virtual control validation]
    V --> S
    E --> API[API]
    A --> API
    API --> D[Dashboard]
    D --> API
    API --> V
```

**Potential stack:** Python, SimPy, FastAPI, OR-Tools, SQLite and a browser UI.

**Shared data contracts:** scenario (units, routes, times, capacities, workers, failures, seed, horizon); event (run ID, event ID, simulation time, job/machine ID, type, state version); KPI (name, value, unit, definition, run ID).

## Initial quality checks

**Status:** Untested.

| Check | Evidence to collect |
| --- | --- |
| Normal demand, high demand, machine fault | Output, waiting and WIP for each |
| Reproducibility | Same scenario/settings/seed, three matching KPI runs |
| Compare two rules | At least ten paired seeds; compare average output and downtime; report variation |
| Virtual control safety | Accepted, stale and fault-state command tests; record decisions |
| Usability | Run locally, change scenario, view/export data |
| Worker use | Percentage and documented review threshold |

**Validation scope:** KPI definitions, observation horizon, unfinished jobs, assumptions, unit tests, integration tests and independent hand calculations. Experiment metadata: command, configuration, seed, commit and output path.

## Learning references
- [Git documentation](https://git-scm.com/doc)
- [Python tutorial](https://docs.python.org/3/tutorial/)
- [SimPy](https://simpy.readthedocs.io/)
- [FastAPI](https://fastapi.tiangolo.com/tutorial/)
- [OR-Tools job-shop scheduling](https://developers.google.com/optimization/scheduling/job_shop)
- [SQLite](https://sqlite.org/docs.html)

The original proposal also cites Wooley et al. (2023), DOI `10.1016/j.mfglet.2023.08.014`, Ahmadi et al. (2025), DOI `10.1016/j.ifacol.2025.09.219`, and Eclipse Sparkplug 3.0.
