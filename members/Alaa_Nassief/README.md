# Alaa Nassief

**Software Engineering — Analytics, scheduling, decision intelligence and virtual control**

## Task overview

| Task | Required skills | Output |
| --- | --- | --- |
| A1 — KPI definitions and analytics inputs | Python data structures; descriptive statistics; rates, ratios, units and denominators; factory event semantics. | Metric definitions, input schema and hand-calculated reference values. |
| A2 — Analytics engine | Python functions; pandas or standard-library aggregation; grouping; time-weighted averages; pytest. | Reusable KPI module and unit tests. |
| A3 — Scheduling and maintenance rules | Algorithms; sorting and priority queues; job-shop precedence; resource constraints; FIFO and shortest processing time. | Two explainable decision policies with feasibility tests. |
| A4 — Strategy comparison | Experimental design; paired random seeds; descriptive statistics; uncertainty and trade-off analysis. | Reproducible experiment data and comparison report. |
| A5 — Virtual decision validation | Finite-state models; version checks; boolean rules; error handling; unit testing. | Simulator-only command validator and decision event records. |
| A6 — Analytics and control integration | Python modules; JSON interfaces; API contracts; integration testing; debugging. | Integrated analytics/decision interfaces and regression tests. |
| A7 — Optimization and intelligent analysis | Operations research; objective functions and constraints; bottleneck analysis; baseline comparison; optional ML fundamentals. | Optional tested improvement with baseline comparison. |

## Detailed tasks

### A1 — KPI definitions and analytics inputs

- [x] **Status:** Done. KPI cards, input schema and hand-calculated reference values are in src/notes_A1.md. Eymen decided to report both utilization versions and reviewed the reference numbers by hand on 2026-12-15 (see TEAM_LOG.md). A second hand-calculated case with a queue and a fault is added in tests/test_kpis.py.
- **Required skills:** Python data structures; descriptive statistics; rates, ratios, units and denominators; factory event semantics.
- **Work:** Agree throughput, waiting time, time-weighted WIP, utilization, downtime and worker use with Eymen; align event input with Raed.
- **Deliverable:** Metric definitions, input schema and hand-calculated reference values.
- **Complete when:** All metrics have units, time horizon and handling for unfinished jobs; reference results are agreed.
- **Dependencies / collaboration:** E3; R1
- **Learning resources:** [Python](https://docs.python.org/3/tutorial/), [NIST statistics](https://www.itl.nist.gov/div898/handbook/)

### A2 — Analytics engine

- [x] **Status:** Done. src/kpis.py computes the KPIs plus machine, job and worker summaries from events. tests/test_kpis.py covers the hand-calculated cases, empty and odd data, a shift length of 0, impossible event order and repeatability. Connecting it to the app is A6.
- **Required skills:** Python functions; pandas or standard-library aggregation; grouping; time-weighted averages; pytest.
- **Work:** Compute all agreed KPIs from events and produce machine/job/worker summaries. Cover empty data and invalid denominators.
- **Deliverable:** Reusable KPI module and unit tests.
- **Complete when:** Known example matches E4 and repeated input gives matching results.
- **Dependencies / collaboration:** A1; R3; E4
- **Learning resources:** [pandas](https://pandas.pydata.org/docs/getting_started/index.html), [pytest](https://docs.pytest.org/en/stable/)

### A3 — Scheduling and maintenance rules

- [x] **Status:** Done. FIFO and SPT with feasibility checks (src/policies.py), with machine/operator unavailable periods that operations never run inside, and a planned-maintenance helper that measures the cost in completion time (tests/test_policies.py, tests/test_policies_availability.py). Standalone; not connected to the app.
- **Required skills:** Algorithms; sorting and priority queues; job-shop precedence; resource constraints; FIFO and shortest processing time.
- **Work:** Implement FIFO and one alternative rule; enforce feasible machine/worker availability and job sequence. Evaluate optional maintenance rules.
- **Deliverable:** Two explainable decision policies with feasibility tests.
- **Complete when:** Both produce valid decisions on a small reference case without resource overlaps.
- **Dependencies / collaboration:** E1–E2; R2
- **Learning resources:** [Python](https://docs.python.org/3/tutorial/), [OR-Tools](https://developers.google.com/optimization/scheduling/job_shop)

### A4 — Strategy comparison

- [x] **Status:** Done. 10 paired seeds (101 to 110), FIFO vs SPT_PM from the team's engine, with mean, standard deviation, range and a rough 95% interval. Settings and results are stored in src/experiment_A4.json, the report is src/report_A4.md, and src/compare_policies.py recalculates and rechecks them. It compares the engine's policies, not my own src/policies.py.
- **Required skills:** Experimental design; paired random seeds; descriptive statistics; uncertainty and trade-off analysis.
- **Work:** Compare the policies with matching inputs and at least ten paired test seeds; summarize output and downtime plus variability.
- **Deliverable:** Reproducible experiment data and comparison report.
- **Complete when:** Results can be recalculated from stored settings and outputs; limitations are explicit.
- **Dependencies / collaboration:** A2–A3; E5; R2–R3
- **Learning resources:** [NIST statistics](https://www.itl.nist.gov/div898/handbook/), [pandas](https://pandas.pydata.org/docs/getting_started/index.html)

### A5 — Virtual decision validation

- [ ] **Status:** Nearly done. Tests for the team's validator and runtime are in tests/test_validator_basic.py and tests/test_runtime_rejections.py. Stale and physical commands are rejected and leave the runtime state unchanged, and rejections are recorded. 5 problems are documented as known (3 in the validator, 2 in the runtime) and reported to Raed; waiting for his fixes.
- **Required skills:** Finite-state models; version checks; boolean rules; error handling; unit testing.
- **Work:** Validate allowed actions, state versions, fault state and resource limits; return reasons and record accepted/rejected decisions.
- **Deliverable:** Simulator-only command validator and decision event records.
- **Complete when:** Valid commands pass; stale/unsafe commands fail without mutating virtual state.
- **Dependencies / collaboration:** R1–R3; E1–E3
- **Learning resources:** [Python](https://docs.python.org/3/tutorial/), [pytest](https://docs.pytest.org/en/stable/)

### A6 — Analytics and control integration

- [ ] **Status:** In progress. My KPI calculator matches the dashboard reference numbers for all three scenarios (tests/test_kpis.py). A stable JSON-ready function exists (src/kpi_interface.py), and command records are traceable to run and state (tests/test_runtime_traceability.py). Waiting for Raed to call kpi_report from the API so the dashboard uses one KPI implementation.
- **Required skills:** Python modules; JSON interfaces; API contracts; integration testing; debugging.
- **Work:** Expose stable KPI and decision results to Raed; ensure dashboard uses one validator and one KPI implementation.
- **Deliverable:** Integrated analytics/decision interfaces and regression tests.
- **Complete when:** Dashboard values match analytics; command results are traceable to the originating run and state.
- **Dependencies / collaboration:** A2–A5; R4–R6
- **Learning resources:** [FastAPI](https://fastapi.tiangolo.com/tutorial/), [pytest](https://docs.pytest.org/en/stable/)

### A7 — Optimization and intelligent analysis

- [ ] **Status:** Open
- **Required skills:** Operations research; objective functions and constraints; bottleneck analysis; baseline comparison; optional ML fundamentals.
- **Work:** Investigate OR-Tools optimization, bottleneck detection or a justified AI method after baseline; compare benefits and costs.
- **Deliverable:** Optional tested improvement with baseline comparison.
- **Complete when:** Evidence supports adoption or explains why the approach was rejected.
- **Dependencies / collaboration:** A4; E6
- **Learning resources:** [OR-Tools](https://developers.google.com/optimization/scheduling/job_shop), [NIST statistics](https://www.itl.nist.gov/div898/handbook/)

## Shared foundation

GitHub web editing, commits and pull requests; reading project data; research and source evaluation; explaining and verifying AI-assisted work. Basic Python is useful for all members, but industrial-engineering deliverables may be diagrams, spreadsheets or calculations.

## Personal records

[Work log](LOG.md) · [AI log](AI_LOG.md) · [Checkpoints](CHECKPOINT.md)

## Source and dataset

[Personal source folder](src/) — individual implementation, prototypes and calculations.

[dataset.json](src/dataset.json) — metric definitions, reference inputs, policy definitions, experiments, kpi results, decisions, validation cases. The dataset is filled: src/dataset.json is built by src/build_dataset.py (metric definitions, 5 reference inputs, 4 policies, 2 experiments, 85 KPI results, 3 decisions, 16 validation cases). tests/test_dataset.py checks it against the calculator.

[Shared source](../../src/) · [Shared dataset](../../src/dataset.json)
