# Eymen Deniz

**Industrial Engineering — Factory process design, industrial modeling and independent validation**

## Task overview

| Task | Required skills | Output |
| --- | --- | --- |
| E1 — Factory process design | Process mapping; flowcharts; production routing; precedence; machine, buffer and worker roles. | Process map and machine/worker/resource specification. |
| E2 — Factory input data and capacity | Cycle time; capacity; bottleneck calculation; queueing basics; Excel; CSV/JSON basics; failure/repair assumptions. | Baseline scenario data and capacity calculations. |
| E3 — Industrial KPI definitions | Throughput, waiting time, WIP, utilization, downtime; time-weighted metrics; percentages and denominators. | KPI specification and small worked numerical examples. |
| E4 — Independent simulation validation | Manual calculations; spreadsheet formulas; event timelines; job conservation; resource capacity checks. | Spreadsheet or calculation sheet with expected versus actual values. |
| E5 — Scenario design and experiments | Experimental design; paired seeds; variation; sensitivity analysis; descriptive statistics; spreadsheet charts. | Scenario configurations and experiment summary with assumptions and uncertainty. |
| E6 — Bottlenecks and process improvements | Capacity analysis; queueing; workload balancing; operations research; multi-metric trade-offs. | Prioritized improvements supported by scenario results. |
| E7 — Final validation and usability | Verification vs validation; acceptance testing; clear data presentation; technical communication; basic CSV interpretation. | Validation evidence and documented discrepancies or limitations. |

## Detailed tasks

### E1 — Factory process design

- [x] **Status:** Done
- **Required skills:** Process mapping; flowcharts; production routing; precedence; machine, buffer and worker roles.
- **Work:** Define fictional product routes, stations, processing sequence, shared resources, shifts and transport assumptions.
- **Deliverable:** Process map and machine/worker/resource specification.
- **Complete when:** Raed can implement the example factory without guessing routes, resource limits or units.
- **Dependencies / collaboration:** Initial task; coordinate R1
- **Learning resources:** [Mermaid](https://mermaid.js.org/intro/), [SimPy](https://simpy.readthedocs.io/en/latest/)

### E2 — Factory input data and capacity

- [x] **Status:** Done
- **Required skills:** Cycle time; capacity; bottleneck calculation; queueing basics; Excel; CSV/JSON basics; failure/repair assumptions.
- **Work:** Prepare processing times, arrivals, capacities, staffing and fault/repair values; distinguish assumed and calculated values.
- **Deliverable:** Baseline scenario data and capacity calculations.
- **Complete when:** Inputs have consistent units, realistic relationships and a reproducible baseline case.
- **Dependencies / collaboration:** E1; R1
- **Learning resources:** [Excel](https://support.microsoft.com/en-us/excel), [SimPy](https://simpy.readthedocs.io/en/latest/)

### E3 — Industrial KPI definitions

- [x] **Status:** Done
- **Required skills:** Throughput, waiting time, WIP, utilization, downtime; time-weighted metrics; percentages and denominators.
- **Work:** Define formulas, units, observation horizon and worker-use review threshold with Alaa. Clarify incomplete jobs.
- **Deliverable:** KPI specification and small worked numerical examples.
- **Complete when:** Alaa implements the same formulas; Raed labels results with the correct units.
- **Dependencies / collaboration:** E1–E2; A1
- **Learning resources:** [NIST statistics](https://www.itl.nist.gov/div898/handbook/), [Excel](https://support.microsoft.com/en-us/excel)

### E4 — Independent simulation validation

- [x] **Status:** Done
- **Required skills:** Manual calculations; spreadsheet formulas; event timelines; job conservation; resource capacity checks.
- **Work:** Construct a small deterministic case; independently calculate expected results and compare with exported simulation/analytics.
- **Deliverable:** Spreadsheet or calculation sheet with expected versus actual values.
- **Complete when:** Differences are explained and corrected; results do not depend on the software being validated.
- **Dependencies / collaboration:** E2–E3; R2–R3; A2
- **Learning resources:** [Excel](https://support.microsoft.com/en-us/excel), [NIST statistics](https://www.itl.nist.gov/div898/handbook/)

### E5 — Scenario design and experiments

- [x] **Status:** Done
- **Required skills:** Experimental design; paired seeds; variation; sensitivity analysis; descriptive statistics; spreadsheet charts.
- **Work:** Define normal demand, high demand and machine fault cases; compare policies with Alaa and test sensitivity to staffing or capacity.
- **Deliverable:** Scenario configurations and experiment summary with assumptions and uncertainty.
- **Complete when:** Scenarios differ in documented inputs; comparisons use matched settings; conclusions are reproducible.
- **Dependencies / collaboration:** E2–E4; A4
- **Learning resources:** [NIST statistics](https://www.itl.nist.gov/div898/handbook/), [Excel](https://support.microsoft.com/en-us/excel)

### E6 — Bottlenecks and process improvements

- [x] **Status:** Done
- **Required skills:** Capacity analysis; queueing; workload balancing; operations research; multi-metric trade-offs.
- **Work:** Interpret experimental results; identify constraints; propose alternative staffing, maintenance, scheduling or layout choices.
- **Deliverable:** Prioritized improvements supported by scenario results.
- **Complete when:** Each recommendation explains its impact on output, waiting, WIP, downtime and workload where relevant.
- **Dependencies / collaboration:** E5; A4, A7
- **Learning resources:** [OR-Tools](https://developers.google.com/optimization/scheduling/job_shop), [NIST statistics](https://www.itl.nist.gov/div898/handbook/)

### E7 — Final validation and usability

- [ ] **Status:** In progress (usability tasks not run yet)
- **Required skills:** Verification vs validation; acceptance testing; clear data presentation; technical communication; basic CSV interpretation.
- **Work:** Review integrated system, KPI labels and scenario behavior; reproduce calculations and evaluate usability with sample tasks.
- **Deliverable:** Validation evidence and documented discrepancies or limitations.
- **Complete when:** A teammate can reproduce the scenario and understand the industrial conclusions; remaining issues are identified.
- **Dependencies / collaboration:** E4–E6; R6–R7; A6
- **Learning resources:** [Excel](https://support.microsoft.com/en-us/excel), [GitHub](https://docs.github.com/en/get-started)

## Shared foundation

GitHub web editing, commits and pull requests; reading project data; research and source evaluation; explaining and verifying AI-assisted work. Basic Python is useful for all members, but industrial-engineering deliverables may be diagrams, spreadsheets or calculations.

## Personal records

[Work log](LOG.md) · [AI log](AI_LOG.md) · [Checkpoints](CHECKPOINT.md)

## Source and dataset

[Personal source folder](src/) — individual implementation, prototypes and calculations.

[dataset.json](src/dataset.json) — process routes, machines, buffers, workers, transport, capacity calculations, scenarios, reference calculations, validation results.

[Shared source](../../src/) · [Shared dataset](../../src/dataset.json)
