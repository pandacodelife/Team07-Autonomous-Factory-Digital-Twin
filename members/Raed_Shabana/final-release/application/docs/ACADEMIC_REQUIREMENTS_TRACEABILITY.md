# Academic Requirements Traceability Matrix (R1–R8)

| ID | Requirement | Status | Measured Evidence | Remaining Blocker / Scope Note |
|---|---|---|---|---|
| **R1** | Normal, High Demand, Machine Fault scenarios | **PASS** | Exact match to Assignment 2: Normal (80/79/1, 9.875 j/h, 0.00m wait, 1.66 WIP), High Demand (120/79/41, 9.875 j/h, 78.00m wait, 21.66 WIP), Machine Fault (80/69/11, 8.625 j/h, 42.61m wait, 8.39 WIP, 60m downtime). | Verified in `REFERENCE` mode; native OIP physics run pending on Windows. |
| **R2** | Repeatability (3 identical runs) | **PASS** | `test_r2_repeatability_three_identical_runs`: 3/3 identical KPI dicts across all 3 scenarios with seed=42. | None for Reference mode. |
| **R3** | Compare 2 policies (>=10 shared seeds) | **PASS** | 10 shared seeds (`101..110`): FIFO+Reactive (`68.70 ± 5.19` completed, `36.00 ± 30.98m` down, `49.44m` wait) vs SPT+PM (`73.90 ± 5.20` completed, `22.00 ± 12.65m` down, `20.74m` wait; mean delta `+5.20` jobs, `-14.0m` downtime). | None. |
| **R4** | Validate virtual commands (100% logged) | **PASS** | `test_r4_and_r8_command_validation_cases`: valid accepted; duplicate, stale `state_version`, fault-state interlock, and physical actuation 100% rejected with reason codes and verified SHA-256 audit chain. | None. |
| **R5** | Free, laptop-based (open, change scenario, export) | **PASS (Linux) / PENDING (Windows)** | $0 software cost (MIT/BSD Python + browser); open, scenario switch, and CSV/JSON export verified via FastAPI API. | End-to-end Windows desktop click-through pending on HP Victus. |
| **R6** | Worker utilization & >85% review flag | **PASS** | `408/480 = 85.0%` -> `review_flag=False`; `432/480 = 90.0%` -> `review_flag=True`; `0` denominator -> `UNAVAILABLE_DENOMINATOR`. | Planning threshold only (not safety/fatigue limit). |
| **R7** | HMI accessibility (contrast >=4.5:1, keyboard, labels) | **PASS** | Measured `6.88:1`–`15.38:1` across all CSS text/background pairs; semantic buttons/tabs/labels and `:focus-visible` outlines implemented. | Visual browser keyboard walkthrough pending on Windows. |
| **R8** | Zero physical industrial control paths | **PASS** | Loopback-only `127.0.0.1` binding; `physical_control_enabled: false`; `CommandValidator` explicitly rejects physical coil/PLC force commands. | None. |
