# Team log

## 2026-11 — Factory concept and project preparation

- Date / participants: November 2026; project planning phase, exact meeting dates not recorded.
- Topic: autonomous factory digital twin and manufacturing decision support.
- Research / options: virtual factory model, machine condition analytics, and production scheduling.
- Decision / experiment: factory digital twin identified as the leading concept in Assignment 1.
- Impact: simulation data, dashboard, analytics and process validation responsibilities defined.
- Next actions / owners: develop the requirements, reference calculations and subsystem interfaces according to the team plan.
- Evidence: Assignment 1 and initial repository plan; repository created on 29 November (`1f61817`).
- Open questions: detailed implementation and validation method.

## 2026-12-02 — Requirements and concept selection

- Date / participants: dated Assignment 2, Team 07.
- Topic: requirements R1–R8 and concept selection.
- Research / options: functional analysis, human factors, risk, cost, technical feasibility and weighted decision matrix.
- Decision / experiment: use the software-only factory model with local monitoring, virtual controls and reproducible scenarios.
- Impact: reference parameters and verification targets established.
- Next actions / owners: build simulation and dashboard; connect analytics and decision rules; check process results.
- Evidence: Assignment 2.
- Open questions: implementation and acceptance testing.

## 2026-12-09 — Reference prototype

- Date / participants: repository commits under Raed's member folder.
- Topic: simulation, data, API and HMI.
- Research / options: deterministic FIFO reference model, seeded variation, event playback and C# desktop monitoring.
- Decision / experiment: implement a local reference model and two monitoring clients.
- Impact: scenario output, saved history, worker workload and export became available in the member prototype.
- Next actions / owners: integrate the final team release and preserve the reference baseline.
- Evidence: commits `e200a20` through `c17647a`; 15-test handoff result.
- Open questions: final integration and desktop acceptance.

## 2026-12-11 — Expanded native factory

- Date / participants: supplied native engineering verification dated 11 December; individual session attendance not recorded.
- Topic: production flow, AGV transport, machining, assembly, QC, wrapping and rack storage.
- Research / options: native OIP scenes and virtual PLC/part behavior.
- Decision / experiment: verify normal, high-demand, fault and AGV commissioning scenes.
- Impact: expanded full scenes include 129 parts and 137 wired tags; seven native scripted tests passed in the supplied verification.
- Next actions / owners: integrate the native deliverables and document their relationship to the reference model.
- Evidence: native verification report and editable OIP projects.
- Open questions: desktop soak and full Live Link operation.

## 2026-12-13 — Final release integration

- Date / participants: repository imports by Raed; Windows operation reported by Raed.
- Topic: integrated application, native models and final delivery.
- Research / options: reference analytics, local API, browser 3D HMI, terminal monitor and native OIP mode.
- Decision / experiment: publish the team release as ten component imports; prepare shared source and independent verification.
- Impact: final application and native files are available in Git history. The shared-source development package passed 22 tests.
- Next actions / owners: review the shared migration and complete final team submission.
- Evidence: `20add98` through `f46512d`; application and shared verification; final technical report and presentation.
- Open questions: full keyboard walkthrough, detailed native Live Link and timed desktop testing.

## 2026-12-13 — Machine utilization definition

- Date / participants: 2026-12-13, Alaa and Eymen
- Topic: How to calculate machine utilization when a machine is broken
- Research / options: Option 1: busy minutes ÷ 480. Option 2: busy minutes ÷ (480 − broken minutes). In the machine-fault run, M2 was busy 416 min and broken 60 min.
- Decision / experiment: Eymen decided to report both. Results: M2 = 86.7% (option 1) and 99.0% (option 2).
- Impact: Reporting both gives a clearer view of machine use. The first shows utilization across the full shift, while the second shows how much the machine was used when it was available. This may affect decisions based on utilization, such as the 85% worker review flag.
- Next actions / owners: Alaa will keep both values in the KPI calculator and report them. The team should check which value the decision engine needs.
- Evidence: members/Alaa_Nassief/src/kpis.py and members/Alaa_Nassief/tests/test_kpis.py
- Open questions: Which utilization value does the decision engine use: total-time utilization or available-time utilization?

## 2026-12-13 — Raed's answers on validator problems and the worker review flag

- Date / participants: 2026-12-13, Alaa and Raed
- Topic: Three problems in command_validator.py, and which utilization the decision engine uses
- Research / options: Alaa wrote tests for the validator (members/Alaa_Nassief/tests/test_validator_known_issues.py) and reported 3 problems.
- Decision / experiment: Raed agreed to fix all three: (1) keep the hash before the first remaining audit entry, so the chain can be verified after 500 entries; (2) return a rejection decision instead of raising ValueError for invalid inputs; (3) reject any state version that does not match the current one when a version is given.
- Impact: The worker review flag is busy time / available time x 100. Available time is 480 minutes for a full shift and the elapsed simulation time in a live run. The flag is on above 85%, not at exactly 85%.
- Next actions / owners: Raed fixes the validator. Alaa removes the expected-failure marks from the tests once the fixes are in.
- Evidence: Raed's reply in the team chat, 2026-12-13
- Open questions: Does "available time" subtract broken time? Alaa's reading: no (it uses 480 or elapsed time).

## 2026-12-15 — Eymen reviewed Alaa's KPI reference numbers (A1)

- Eymen checked the numbers in Alaa's A1 notes by hand: the 20-minute case and the three 480-minute scenarios (normal, high demand, machine fault). All numbers are correct.
- He did not review the code (kpis.py), only the numbers.
- His requests, both done: (1) state that busy minutes include partial work at the end of the shift, (2) use the full-shift version as the official worker flag and show the "available time" version as an extra. Both are in notes_A1.md (commit 5407cbd).
- He also suggested a second case with a queue and a fault. It is added and tested (commit 7bf9c17). Eymen has not seen this second case yet.
