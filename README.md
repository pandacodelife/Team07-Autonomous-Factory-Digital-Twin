# Autonomous Factory Digital Twin

**Team 07 | Software Engineering × Industrial Engineering**

## Project overview

The Autonomous Factory Digital Twin is a proposed software-only manufacturing decision-support system. It represents a small production line as a virtual factory, runs repeatable experiments, measures its performance, and recommends or validates changes to scheduling, maintenance and resource allocation. A dashboard connects the simulated factory, its data and the decision engine into a single application.

The project addresses a practical industrial problem: a local machine breakdown, queue, staffing shortage or change in order volume may affect the entire line. An isolated machine dashboard cannot explain all of those interactions. A connected model allows the team to compare alternatives before implementing changes in a real factory.

**Current state:** design and development workspace. The application has not yet been implemented in this repository. All records in the four dataset files are empty starter structures, not measured or simulated results.

## Objectives and scope

- Represent products, orders, machines, queues, shared workers and transport as interacting resources.
- Model demand, processing times, machine breakdowns, repairs and resource contention.
- Record state transitions, event history, run configurations and performance indicators.
- Compare scheduling, maintenance and allocation policies under matched experimental conditions.
- Provide interpretable recommendations and validate simulated control commands before applying them.
- Present results, warnings and experiment comparisons in an interactive local dashboard.
- Support reproducible experiments, independent industrial engineering calculations and incremental improvement.

The initial design has no physical sensors, PLCs, actuators or production connection. It is a **digital-twin prototype** using simulated state and telemetry, not a verified operational twin synchronized with real equipment. The term autonomous refers to the proposed ability to make bounded, explainable decisions inside the virtual environment, not unrestricted AI control. Research, architecture, technologies and project direction remain open to team-led changes.

## Factory model

The initial conceptual layout is a job-oriented production line. Eymen defines actual station capacities, routes, processing distributions and resource assumptions; the following is a candidate design, not a fixed specification.

```mermaid
flowchart LR
    O[Incoming orders] --> Q[Input buffer]
    Q --> M1[Processing station]
    M1 --> B[Intermediate buffer]
    B --> M2[Assembly station]
    M2 --> I[Inspection]
    I --> F[Finished products]
    W[Workers and transport] -. Shared resources .-> M1
    W -. Shared resources .-> M2
```

| Entity | State and behavior |
| --- | --- |
| Order/job | ID, product type, release time, route, due date, priority, completion status |
| Machine | ID, capability, capacity, idle/busy/blocked/fault/repair state, processing and downtime |
| Buffer | Capacity, contents, entry and exit times, blocking and waiting |
| Worker | Role, skills, availability, assigned work, busy duration |
| Transport | Capacity, travel time, availability, pickup and delivery events |
| Product route | Ordered operations, required resources, processing-time assumptions |
| Failure/repair | Affected machine, triggering conditions, duration, recovery state |
| Scenario | Demand, time horizon, resource limits, failure assumptions, seed and decision policy |

An order arrives, waits for required resources, is processed according to its route, moves between stations and either completes or remains unfinished at the observation horizon. A breakdown may interrupt work or delay a queued job according to an explicitly chosen interruption policy. Finite buffers can block upstream stations. Workers and transport may constrain otherwise available machines. Optional energy estimates depend on documented power assumptions; they are not real energy measurements.

## System architecture

```mermaid
flowchart LR
    S[Scenario and factory data] --> F[Discrete-event simulation]
    F --> E[State and event history]
    E --> K[Analytics and KPIs]
    K --> P[Scheduling and decision policies]
    P --> V[Virtual command validation]
    V --> F
    E --> API[Backend API]
    K --> API
    API <--> D[Dashboard]
    D --> V
    E --> DB[Persistence and exports]
```

| Component | Planned functionality | Lead |
| --- | --- | --- |
| Factory specification | Process map, resource capacity, routing and assumptions | Eymen |
| Simulation engine | Event clock, resource contention, job flow, failures and repairs | Raed |
| State and data layer | Run IDs, event ordering, state snapshots, persistence and export | Raed |
| Analytics engine | KPI calculation, comparisons and bottleneck indicators | Alaa |
| Decision engine | Feasible scheduling and maintenance policies, candidate evaluation | Alaa |
| Command validator | State/version checks, resource feasibility, accepted/rejected decision records | Alaa |
| API and dashboard | Scenario selection, execution status, visualization, comparisons, exports | Raed |
| Validation | Independent calculations, scenario realism, result interpretation | Eymen with both SE members |

### Simulation engine

A discrete-event engine advances time to the next scheduled event rather than repeatedly updating every possible state. Candidate events include order arrival, queue entry, resource acquisition, operation start/end, transport, failure, repair and completion. SimPy offers process-based simulation and shared limited-capacity resources [1]. Reproducibility requires storing the input scenario, random seed, policy, observation horizon and code revision. Stable ordering for simultaneous events and explicit time units are part of the data contract.

### Decision engine and autonomy

The initial baseline may use FIFO. An alternative may use shortest processing time or due-date priority with deterministic tie-breaking. Both must respect route precedence, machine availability, worker qualifications and capacity. OR-Tools provides a reference for constrained job-shop scheduling [2]; a solver is optional until the baseline works.

The proposed loop is observe state → calculate KPIs → generate a candidate decision → check feasibility and state version → apply only to the simulation → record outcome → reevaluate. A stale command, unavailable resource or incompatible machine state produces a rejection record rather than an untracked state change. The policy may abstain when no feasible improvement exists. Later experiments may investigate optimization or ML, but improvement claims require comparison with a baseline under controlled conditions.

### API and dashboard

The following interfaces are proposed, not implemented endpoints.

| Method and route | Intended result |
| --- | --- |
| `GET /scenarios` | List available scenario definitions |
| `POST /runs` | Start a run with scenario, seed and policy |
| `GET /runs/{id}` | Return progress and run metadata |
| `GET /runs/{id}/state` | Current machine/job/worker snapshot and version |
| `GET /runs/{id}/events` | Ordered run event records |
| `GET /runs/{id}/kpis` | Computed metrics with units and scope |
| `POST /runs/{id}/commands` | Validate and record a virtual command |
| `GET /runs/{id}/export` | Export experiment data |

The dashboard is intended to show a factory flow view, machine status, queue sizes, order progress, worker workload, scenario controls, KPI cards, event history, decision outcomes and policy comparisons. A simple 2D interface is sufficient; 3D visualization is optional. UI data originates from shared state and analytics rather than independently generated numbers.

## Data architecture

There are four actual JSON dataset files, each located inside a source-code directory. They are separate working data collections with a common concept of run identity, units and provenance; the shared file represents agreed integration data.

| Dataset | Intended contents |
| --- | --- |
| [Shared dataset](src/dataset.json) | Factory definitions, scenarios, runs, events, KPIs and decisions |
| [Raed's dataset](members/Raed_Shabana/src/dataset.json) | Simulation events, state snapshots, API/dashboard test data |
| [Alaa's dataset](members/Alaa_Nassief/src/dataset.json) | Metric definitions, experiments, decisions and analytics results |
| [Eymen's dataset](members/Eymen_Deniz/src/dataset.json) | Process routes, capacities, worker assumptions, scenarios and validation calculations |

### Proposed shared record contracts

| Record | Fields |
| --- | --- |
| Factory | `factory_id`, `machines`, `buffers`, `workers`, `transport`, `routes` |
| Scenario | `scenario_id`, `factory_id`, `horizon_min`, `seed`, `demand`, `failure_model`, `policy` |
| Run | `run_id`, `scenario_id`, `seed`, `policy`, `code_revision`, `status` |
| Event | `run_id`, `event_id`, `time_min`, `sequence`, `event_type`, `job_id`, `resource_id`, `state_version` |
| KPI | `run_id`, `metric`, `value`, `unit`, `scope`, `definition_id` |
| Decision | `run_id`, `decision_id`, `time_min`, `expected_state_version`, `action`, `status`, `reason` |

Data validation covers unique IDs, valid entity references, nonnegative durations, capacity limits, consistent units, ordered event sequences and defined handling of missing values. Provenance distinguishes assumed inputs, synthetic/generated data, independent calculations and observed data. Large run histories may eventually use SQLite or CSV exports rather than growing one JSON file indefinitely. The dataset files are intentionally empty until the team adds data with a known origin.

## Performance indicators

Let T be the observation duration, C the number of jobs completed within that duration, and WIP(t) the number of released but unfinished jobs at time t. The proposed metrics are:

| Metric | Calculation / interpretation |
| --- | --- |
| Throughput | C / T, expressed in jobs per minute or converted to jobs per hour |
| Queue waiting | Mean sum of queue waits per completed job; separately report unfinished jobs and their accrued waits |
| Cycle time | Mean completion time minus release time for completed jobs |
| Time-weighted WIP | Integral of WIP(t) over the horizon divided by T |
| Machine utilization | Busy duration / eligible observation duration; capacity-weighted for parallel units |
| Downtime | Total fault/repair duration within the horizon; avoid overlapping double counts |
| Worker utilization | Assigned busy duration / available scheduled duration, per worker; undefined if availability is zero |
| On-time completion | Jobs completed by due date / completed jobs with a due date; separately report overdue unfinished jobs |
| Makespan | Last completion minus first release for a finite completed batch; incomplete batches reported separately |
| Bottleneck indicator | Combined evidence from queue growth, utilization, blocking and response to capacity changes |

The team agrees on horizon boundaries, warm-up, denominator conventions, unfinished work and units before comparing outputs. A worker review flag is a configurable threshold, not a diagnosis or a validated ergonomic limit. Little's law can serve as a consistency check when its assumptions and matching measurement scope are satisfied.

## Experiments and validation

| Experiment | Proposed acceptance evidence |
| --- | --- |
| Normal demand | Throughput, queue wait, WIP, resource utilization |
| High demand | Queue and bottleneck changes relative to baseline |
| Machine fault | Downtime, delay propagation and recovery |
| Deterministic repeatability | Three identical runs with same settings and seed produce matching KPI values |
| Policy comparison | At least ten paired seeds across two policies; report average output, downtime and variability |
| Command validation | Valid, stale and fault-state actions; accepted or blocked outcomes and reasons |
| Local usability | Select a scenario, execute it, view results and export |
| Worker use | Per-worker utilization and documented review threshold |

Validation includes tiny deterministic examples with hand-calculated outputs, unit tests for analytics and state transitions, integration tests linking API and simulation, and independent checks of industrial assumptions. Paired comparisons use matched exogenous input conditions and separate random streams where possible; seed equality alone may not guarantee matched disturbances if policy decisions change the order of random draws. Conclusions are conditional on model assumptions, not claims about a real factory. The acceptance criteria are initial project targets, not completed work.

## Team and tasks

### [Raed Shabana](members/Raed_Shabana/README.md)
**Software Engineering — Simulation, dashboard, data and system integration**

| Task | Responsibility / result |
| --- | --- |
| R1 — Shared data model | Example scenario and event schemas with sample records. |
| R2 — Factory simulation | Runnable simulation producing event history and machine states. |
| R3 — Simulation data and event history | Persistent or exportable run data with unique IDs and scenario/seed metadata. |
| R4 — Backend API | Local API with documented endpoints and error responses. |
| R5 — Dashboard and visual interface | Browser dashboard connected to live simulation/API data. |
| R6 — System integration | One end-to-end application flow with traceable run/state IDs. |
| R7 — Testing and usability | Test suite and reproducible local demonstration. |

### [Alaa Nassief](members/Alaa_Nassief/README.md)
**Software Engineering — Analytics, scheduling, decision intelligence and virtual control**

| Task | Responsibility / result |
| --- | --- |
| A1 — KPI definitions and analytics inputs | Metric definitions, input schema and hand-calculated reference values. |
| A2 — Analytics engine | Reusable KPI module and unit tests. |
| A3 — Scheduling and maintenance rules | Two explainable decision policies with feasibility tests. |
| A4 — Strategy comparison | Reproducible experiment data and comparison report. |
| A5 — Virtual decision validation | Simulator-only command validator and decision event records. |
| A6 — Analytics and control integration | Integrated analytics/decision interfaces and regression tests. |
| A7 — Optimization and intelligent analysis | Optional tested improvement with baseline comparison. |

### [Eymen Deniz](members/Eymen_Deniz/README.md)
**Industrial Engineering — Factory process design, industrial modeling and independent validation**

| Task | Responsibility / result |
| --- | --- |
| E1 — Factory process design | Process map and machine/worker/resource specification. |
| E2 — Factory input data and capacity | Baseline scenario data and capacity calculations. |
| E3 — Industrial KPI definitions | KPI specification and small worked numerical examples. |
| E4 — Independent simulation validation | Spreadsheet or calculation sheet with expected versus actual values. |
| E5 — Scenario design and experiments | Scenario configurations and experiment summary with assumptions and uncertainty. |
| E6 — Bottlenecks and process improvements | Prioritized improvements supported by scenario results. |
| E7 — Final validation and usability | Validation evidence and documented discrepancies or limitations. |

## Technology options

| Layer | Initial option | Reason |
| --- | --- | --- |
| Language | Python | Simulation, data processing and backend ecosystem |
| Simulation | SimPy | Discrete events and limited-capacity resources |
| Optimization | OR-Tools | Job precedence and resource constraints |
| Backend | FastAPI | Typed HTTP APIs and validation |
| Data | JSON, CSV, SQLite | Simple exchange formats and local persistence |
| Analytics | Python, pandas | Aggregation, statistics and experiment comparisons |
| Dashboard | HTML, CSS, JavaScript | Lightweight local browser interface |
| Testing | pytest, independent calculations | Repeatability and verification |

These are proposed starting choices, not fixed restrictions. The initial deliverable is a coherent local application with verified data flow; more advanced techniques are optional research directions.

## Development direction

The project starts with one understandable factory model and data contract, progresses to simulation and independent validation, integrates analytics and a dashboard, and then compares decision policies. Detailed responsibilities, task-specific skills, outputs, dependencies and learning resources are in the member READMEs. The [project plan](PROJECT.md) records the proposed milestones; the [team log](TEAM_LOG.md) records shared progress and decisions.

## Repository structure

| Location | Contents |
| --- | --- |
| [src/](src/) | Shared integrated source and dataset file |
| [members/Raed_Shabana/](members/Raed_Shabana/) | Raed's tasks, logs, checkpoint, source and dataset |
| [members/Alaa_Nassief/](members/Alaa_Nassief/) | Alaa's tasks, logs, checkpoint, source and dataset |
| [members/Eymen_Deniz/](members/Eymen_Deniz/) | Eymen's tasks, logs, checkpoint, source and dataset |
| [tests/](tests/) | Shared validation and tests |
| [PROJECT.md](PROJECT.md) | Project plan |
| [TEAM_LOG.md](TEAM_LOG.md) | Team decisions and progress |

Personal source folders contain individual prototypes and contributions. Integrated implementations and agreed data belong in the shared source folder. All source folders are currently ready for future code, not a runnable application.

## Research and technical references

| Reference | Relevance |
| --- | --- |
| [1] [SimPy documentation](https://simpy.readthedocs.io/en/stable/) and [shared resources](https://simpy.readthedocs.io/en/stable/simpy_intro/shared_resources.html) | Event simulation, queues and resource contention |
| [2] [Google OR-Tools — The Job Shop Problem](https://developers.google.com/optimization/scheduling/job_shop) | Scheduling constraints and makespan optimization |
| [3] Wooley, A., Silva, D. F., & Bitencourt, J. (2023). [When is a simulation a digital twin? A systematic literature review](https://doi.org/10.1016/j.mfglet.2023.08.014). Manufacturing Letters. | Distinguishing simulation from digital twinning |
| [4] Ahmadi, A., Costa, F., & Portioli Staudacher, A. (2025). [Enhancing Labor Flexibility in Industry 5.0: Integrating Discrete Event Simulation and Digital Twin for Human-Centric Production Efficiency](https://doi.org/10.1016/j.ifacol.2025.09.219). IFAC-PapersOnLine. | Human resource flexibility and production efficiency |
| [5] [NIST — Manufacturing Digital Twin Standards](https://www.nist.gov/publications/manufacturing-digital-twin-standards) | ISO 23247 framework context; not a claim of compliance |
| [6] [NIST — Digital Twins for Advanced Manufacturing](https://www.nist.gov/programs-projects/digital-twins-advanced-manufacturing) | Verification, validation and uncertainty research |
| [7] [Eclipse Sparkplug specification 3.0](https://sparkplug.eclipse.org/specification/version/3.0/) | Industrial state and message interoperability; conceptual reference |
| [8] [FastAPI tutorial](https://fastapi.tiangolo.com/tutorial/) | Backend API design |
| [9] [SQLite documentation](https://sqlite.org/docs.html) | Local persistence |
| [10] [NIST/SEMATECH e-Handbook of Statistical Methods](https://www.itl.nist.gov/div898/handbook/) | Experiment design, statistics and variability |
| [11] [Python tutorial](https://docs.python.org/3/tutorial/) | Programming fundamentals |
| [12] [pandas documentation](https://pandas.pydata.org/docs/) | Tabular analytics |
| [13] [pytest documentation](https://docs.pytest.org/en/stable/) | Automated software tests |
| [14] [MDN Web Docs](https://developer.mozilla.org/en-US/docs/Web) | Browser UI and web development |

The original proposal informs the problem, team roles and initial acceptance targets. External sources support the design; they do not establish that the proposed system has been implemented or validated.
