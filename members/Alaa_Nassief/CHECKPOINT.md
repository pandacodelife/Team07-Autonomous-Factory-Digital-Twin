# Alaa Nassief — Checkpoint

## Entry

## 2026-12-13 — A1, A2 and A5 checkpoint

- Date / task ID: 2026-12-13, A1, A2, A5
- Status: A1 done except confirmation from Eymen. A2: KPI calculator and tests done, not yet connected to the app. A5: tests written for the team's validator; checking that a rejected command leaves the state unchanged is still open.
- Completed: A1 (7 KPI cards, input schema, hand-calculated reference values). A2 (independent KPI calculator in kpis.py). A5 (6 tests for the team's command validator).
- In progress: Checking the KPI definitions and reviewing the 3 problems found in the command validator.
- Test results / evidence: 13 tests pass (6 validator tests, 7 KPI tests). The KPI calculator matches my hand calculation and Raed's simulation on the machine-fault run.
- Blockers: I still need to ask Eymen whether broken time should be excluded from machine utilization.
- Next step: Review the validator problems with the team, confirm the utilization rule with Eymen, and test the KPI calculator with more simulation cases.
- Commit / handoff: latest commit 6bd090f on main

## 2026-12-19 — A1 to A6 checkpoint

- Date / task ID: 2026-12-19, A1 to A6
- Status: A1, A2, A3 and A4 are done. A5 and A6 are finished on my side, except for the parts that depend on Raed. A7 (optional) has not been started.
- Completed: A1 (KPI cards, event schema and hand-calculated reference values, reviewed by Eymen). A2 (KPI calculator with machine, job and worker summaries, handling unusual data and repeatability). A3 (FIFO and SPT policies with feasibility checks, unavailable periods and a planned-maintenance cost helper). A4 (10-seed comparison of FIFO and SPT_PM using the same job streams, with saved results and a report). A5 (tests for the validator and runtime: checked that stale and physical commands are rejected, rejected commands do not change the system state, and rejections are recorded. Also found and documented five problems). A6 (my KPI calculator matches the dashboard reference numbers in all three scenarios. I also added the kpi_report function and traceability tests).
- In progress: Cleaning up the records and finishing the dataset file.
- Test results / evidence: 68 tests ran successfully, with 5 expected failures. These five tests cover known problems: 3 in the command validator (audit chain after 500 commands, non-numeric version and non-numeric time) and 2 in the runtime (clock keeps moving after a manual fault, and invalid step minutes cause a crash).
- Blockers: Raed still needs to fix the five known problems and decide whether to connect kpi_report to the API. After that, I can remove the expected-failure markers and check the dashboard values again.
- Next step: Finish src/dataset.json, wait for Raed's updates, and then possibly work on A7 (bottleneck detection with a baseline comparison).
- Commit / handoff: Latest commit before this cleanup: 93fd32b on main.
## 2026-12-20 - A1 to A6 finished
- Raed fixed the 5 problems from my tests. I removed the expectedFailure markers and fixed his 5 edge cases in kpis.py and policies.py (11 new tests).
- kpi_report is connected to the backend and dashboard. Shared tests: 148 passed. My tests: 84 passed.
- A1 to A6 and the dataset are done. Left: A7 (bottleneck detection).
