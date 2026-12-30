# Alaa Nassief — Work log

## Entry

## 2026-12-13 — A1 setup and KPI cards

- Date / task ID: 2026-12-13, A1.
- Work and research: Set up the project, ran the tests and `peek_run.py`, learned the 6 terms, and wrote KPI cards for throughput, cycle time, waiting time, WIP, and machine utilization.
- Results / evidence: All 15 tests passed. In the fault scenario, 69 out of 80 jobs were completed. M1 was 66.7% busy and M2 was 86.7% busy.
- Problems: Some KPI formulas were confusing at first, especially the difference between waiting time, cycle time, and WIP. I also need to confirm how downtime affects machine utilization.
- Next step: Finish the downtime and worker utilization cards, understand the input schema, check the reference values, and confirm some details with Eymen.
- Files / commit: `members/Alaa_Nassief/src/notes_A1.md` and `members/Alaa_Nassief/src/peek_run.py`.

## 2026-12-13 — A5 validator tests and A2 KPI calculator

- Date / task ID: 2026-12-13, A1 (finished), A5 and A2
- Work and research: I finished A1 with the downtime and worker use cards, the input schema and the hand-calculated reference values. I found that the team already has a command validator (src/backend/command_validator.py), and I wrote 6 tests for it: valid command, stale command, faulted machine, duplicate command ID, physical action rejection, and audit log integrity. I also wrote a KPI calculator (members/Alaa_Nassief/src/kpis.py) to calculate throughput, cycle time, waiting time, WIP, machine utilization, downtime and worker use.
- Results / evidence: 13 tests pass. The KPI calculator gives the same numbers as my hand calculation for the 20-minute case (throughput 6 jobs/hour, WIP 1.5 jobs, M1 70%, M2 80%).
- Problems: Understanding the difference between cycle time, waiting time and WIP took some time. I also had to check how unfinished jobs and machine downtime should be counted. The validator review also pointed out 3 problems in command_validator.py that need further checking.
- Next step: Review the 3 validator problems with the team, confirm the KPI rules, and test the calculator with more simulation cases.
- Files / commit: members/Alaa_Nassief/tests/test_validator_basic.py, members/Alaa_Nassief/src/kpis.py, members/Alaa_Nassief/tests/test_kpis.py

## 2026-12-14 — A1 definitions and second KPI test case

- Date / task ID: 2026-12-14, A1 and A2
- Work and research: A teammate reviewed my KPI numbers and confirmed them. I added two definitions to notes_A1.md: busy minutes include partial work at the end of the shift, and the official worker review flag uses the full shift (480 min). I then designed a second 20-minute case with a queue at both machines, a fault on M2 from minute 8 to 12, and a job finishing exactly at minute 20. I calculated all the KPIs for it by hand before testing.
- Results / evidence: The 7 new tests match my hand values (mean cycle time 16, mean waiting time 4, WIP 1.6, M1 40%, M2 60%, M2 downtime 4, M2 utilization of available time 75%). The full suite runs 31 tests: OK, with 3 expected failures (the known validator problems).
- Problems: In my first table I put J2's start on M2 at minute 12. M2 was still busy with J1 until 14, so I corrected it.
- Next step: Check the policy comparison and runtime code (A4 and A5), then add tests for empty data and invalid denominators.
- Files / commit: members/Alaa_Nassief/src/notes_A1.md (5407cbd), members/Alaa_Nassief/tests/test_kpis.py (7bf9c17)

## 2026-12-15 — A2 edge-case tests and shift-length check

- Date / task ID: 2026-12-15, A2
- Work and research: I read kpis.py and listed what it does with odd input. I added tests for no events, a job still running at the end of the shift, and a machine broken for the whole shift. I also added a test that a shift length of 0 or less must be rejected.
- Results / evidence: The first three tests passed straight away. The shift-length test failed first with ZeroDivisionError in kpis.py. I then added a check that raises a clear ValueError, and the test passed. The suite now runs 35 tests: OK, with 3 expected failures (the known validator problems).
- Problems: Two weak spots found by reading and not fixed yet: an operation that starts without a queue entry (or finishes without a start) crashes with a KeyError, and events after minute 480 are counted in full, so utilization could go above 100%.
- Next step: Decide how to handle those two cases, then connect the KPI calculator to the app (A6) and look at A3.
- Files / commit: members/Alaa_Nassief/tests/test_kpis.py (0efc4f0), members/Alaa_Nassief/src/kpis.py and test_kpis.py (f6e5ff0)

## 2026-12-15 — A4 FIFO vs SPT_PM comparison

- Date / task ID: 2026-12-15, A4
- Work and research: I wrote my own script (src/compare_policies.py) that runs FIFO and SPT_PM from the team's engine on 10 paired seeds (101 to 110) and saves the settings and results in src/experiment_A4.json. It prints the mean, standard deviation, minimum and maximum, and checks itself against the stored file. I then wrote the report (src/report_A4.md).
- Results / evidence: SPT_PM completed 73.9 jobs on average against 68.7 for FIFO (+5.2, sd 4.98, range -1 to +11, rough 95% interval +1.6 to +8.8). It was better in 7 seeds, the same in 2 and worse in 1. Almost all of the gain is in the 6 seeds where FIFO had a breakdown; in the 4 seeds without one the difference is -1, +1, 0, 0. A second run printed "Same results as the stored file: True".
- Problems: The gain depends on assumed breakdown chances (70% vs 15%) and different breakdown lengths (60 vs 40 minutes) fixed in the code, and SPT_PM changes order and maintenance together. These are written as limitations in the report.
- Next step: A5 runtime check and the validator tests after Raed's fixes, then A6 integration.
- Files / commit: members/Alaa_Nassief/src/compare_policies.py, experiment_A4.json (3a881c8), report_A4.md (0e53331)

## 2026-12-19 — A5 runtime check: rejected commands

- Date / task ID: 2026-12-19, A5
- Work and research: I wrote tests that start the team's RuntimeManager with a temporary database and freeze its clock. I checked that stale commands (4 different actions) and a physical action are rejected, that the runtime state is identical before and after, and that a rejected command is recorded in the audit table. A control test checks that a valid command does change the state. I then tested three suspected problems.
- Results / evidence: Rejected commands leave version, state, time, scenario, seed, run and fault flag unchanged. Two problems are confirmed by failing tests: (1) after a manual M2 fault the simulation clock keeps moving (0.0 to 0.41 min in 0.5 s), (2) a non-numeric "minutes" in a step command crashes runtime.py with ValueError after the command is already recorded as accepted. A third suspicion was wrong: bad set_speed values ("fast", 0, -3) are already rejected. The suite runs 42 tests: OK, with 5 expected failures (3 validator problems and these 2).
- Problems: To run the runtime tests I had to install the project requirements (numpy was missing in my environment). I reported both runtime problems to Raed with suggested fixes.
- Next step: Remove the expected-failure markers when Raed fixes the validator and runtime, then work on A6 (connecting my KPI calculator to the app) and the remaining A2 leftovers.
- Files / commit: members/Alaa_Nassief/tests/test_runtime_rejections.py (fe58d46, 2490094)

## 2026-12-19 — A2 job and worker summaries, bad-data handling

- Date / task ID: 2026-12-19, A2
- Work and research: I added a job summary (arrival, finish, cycle time, waiting time, status) and a worker summary (busy minutes, utilization, review flag strictly above 85%, one operator per machine) to the KPI calculator. I decided how it handles odd data: events in an impossible order (start without queue entry, finish without start, fault end without fault start) raise a clear ValueError, and events after the end of the shift are ignored. I also added a repeatability test.
- Results / evidence: New tests use the hand-calculated queue-and-fault case (J1 cycle 14, J2 cycle 18 and waiting 8; M2 utilization 60%, not flagged) and check the 85% boundary (17 of 20 minutes = 85.0%, not flagged; 18 of 20 = 90%, flagged). The suite runs 51 tests: OK, with 5 expected failures (the known validator and runtime problems). The cross-check against Raed's simulation still passes.
- Problems: Nothing failed. The calculator is still separate from the app; connecting it is A6.
- Next step: A6: compare my calculator against the engine's numbers for all three scenarios, then connect it to the app with Raed.
- Files / commit: members/Alaa_Nassief/src/kpis.py and tests/test_kpis.py (0c9b5b4, d0f4499, and the repeatability test)

## 2026-12-19 — A6 integration work that does not need Raed

- Date / task ID: 2026-12-19, A6
- Work and research: I tested that my KPI calculator, fed with Raed's simulation events, gives the same numbers as the reference engine the dashboard shows (normal, high demand, machine fault). I added a stable, JSON-ready function kpi_report(events, horizon_min, run_id) in src/kpi_interface.py with a fixed layout and schema version. While doing this I found that a machine that only had a fault was missing from the results, and fixed it. I also tested that every command record in the audit table names its run and the state version it was checked against.
- Results / evidence: The numbers match in all three scenarios (orders, completed, throughput, waiting time, WIP, M1 and M2 utilization, M2 downtime). The suite runs 58 tests: OK, with 5 expected failures (known validator and runtime problems). I did not change any teammate files.
- Problems: One pasted test was nested in the wrong class and was not run; I noticed that 55 tests ran instead of 56, found it and fixed it.
- Next step: Wait for Raed to say whether he will call kpi_report from his API, then check that the dashboard values match. Remove the expected-failure markers when his fixes are in.
- Files / commit: members/Alaa_Nassief/src/kpi_interface.py, src/kpis.py, tests/test_kpis.py, tests/test_kpi_interface.py, tests/test_runtime_traceability.py (ba7afa1, dd33f19)

## 2026-12-19 — A3 availability and maintenance rules

- Date / task ID: 2026-12-19, A3
- Work and research: I extended the scheduling rules in src/policies.py with unavailable periods. A machine fault, planned maintenance or an absent operator is one period (one operator per machine). An operation is never split: if it would run into a period it waits until the period ends, and it may end exactly when a period starts. The feasibility check now also reports work inside a period. I added helpers to add a planned maintenance window and to measure what it costs in mean completion time.
- Results / evidence: Hand-calculated case with two equal jobs: mean completion 6.5 minutes without a fault, 10.5 with an M2 fault from 3 to 6 (maintenance cost 4.0). Tests cover an M1 period, the exact-boundary case, both policies staying feasible, and the checker catching a schedule that ignores a fault. Older FIFO and SPT tests are unchanged and still pass.
- Problems: The rule delays a whole operation instead of pausing and resuming it; this is simpler to explain but is not the same as the engine's pause-and-resume fault rule. The policies are still standalone and not connected to the app.
- Next step: Final cleanup, then the Raed-dependent items (his fixes, calling kpi_report).
- Files / commit: members/Alaa_Nassief/src/policies.py, tests/test_policies_availability.py


## 2026-12-19 - Dataset filled
- Wrote src/build_dataset.py. It builds src/dataset.json from my calculator, my policies and Raed's engine, and stops with an error if a number differs from the hand calculation or the engine.
- Wrote tests/test_dataset.py (5 tests). It recalculates the stored KPI results from the stored events.
- Build command: $env:PYTHONPATH = 'src;members/Alaa_Nassief/src;members/Raed_Shabana/src' then .\.venv\Scripts\python.exe members/Alaa_Nassief/src/build_dataset.py
- Result: 73 tests, OK, 5 expected failures (the known problems reported to Raed).

## 2026-12-20 - Raed's fixes checked
- Pulled Raed's fixes (commit 4dc99ef). The 5 known problems (3 validator, 2 runtime) are fixed: their tests now pass, so I removed the 5 expectedFailure markers.
- Dataset validation cases KP-01 to KP-05 now say "fixed by Raed, test now passes".
- Result: 73 tests, OK, no expected failures.

## 2026-12-20 - Edge cases from Raed's review
- Checked each of Raed's 5 points against the code first. All 5 were real bugs (the old-imports point did not show up in my tests).
- kpis.py: a completion before the arrival, or a negative time, now raises ValueError (before: negative cycle time and WIP, and utilization of 300 percent).
- policies.py: SPT chooses the job again when M1 maintenance ends; mean_completion of an empty schedule gives None; check_feasible reports bad input as messages instead of crashing.
- Added tests/test_edge_cases.py (11 tests). Checked 3000 random job sets: FIFO and all non-M1-maintenance schedules are unchanged, and every schedule passes check_feasible.

## 2026-12-30 - W3 (QC worker) and Eymen's cases added to kpis.py tests
- Ran Eymen's Case 2 and sensitivity cases through the calculator: all numbers match his workbook.
- kpis.py: added qc_worker (W3, 2 min per completed job, E3): normal 32.92, high demand 32.92, fault 28.75 percent.
- I first changed the arrival rule to E3's "arrival < H", but that broke 8 of Raed's shared dashboard tests: his engine counts a job arriving exactly at the check time as released. I put the old rule back. In a full 480-minute shift nothing arrives at minute 480, so both rules give the same numbers.
- Added tests/test_eymen_cases.py (12 tests): Case 2, 4 sensitivity cases, W3 and the arrival boundary.
