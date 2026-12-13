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

