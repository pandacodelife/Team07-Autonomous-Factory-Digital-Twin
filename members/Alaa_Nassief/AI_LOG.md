# Alaa Nassief — AI log

## Entry

## 2026-12-13 — A1 learning and KPI cards

- Tool / model: Claude
- Prompt / purpose: I asked Claude to explain my part of the project and teach me the terms and KPI cards step by step.
- Output / suggestions: Claude explained the 6 terms and showed me how to write the KPI cards and gave me the Throughput card as an example.
- Human changes: I wrote the 6 term sentences myself, and I wrote the Cycle time, Waiting time and WIP cards myself. I ran the code myself and did these calculations by hand: J0002 cycle time and waiting time (10 and 0), M1 utilization (66.7%) and M2 utilization (86.7%).
- Verification / evidence: I checked the results by running the tests and comparing my numbers with the summary printed by the code.

## 2026-12-13 — A5 tests and A2 KPI calculator

- Tool / model: Claude
- Prompt / purpose: I asked Claude to help me check the team's analytics and command validator.
- Output / suggestions: Claude helped reviewing the analytics and command validator, also he helped explaining some problems it found in command_validator.py, and suggested what needed to be checked.
- Human changes: I worked on the KPI calculator and tests, ran the tests myself, and calculated the 20-minute reference values by hand. I also checked the results against my own calculations.
- Verification / evidence: All 13 tests passed. The code matched my hand calculations. The test output showed 7 KPI tests and 6 validator tests passing.

## 2026-12-13 — A3 rules, utilization update and validator problem tests

- Tool / model: Claude
- Prompt / purpose: I asked Claude to assist me with the A3 ordering rules, and a second utilization definition that Eymen asked for.
- Output / suggestions: Claude helped fix the problems with the code for policies.py, test_policies.py, test_validator_known_issues.py.
- Human changes: I created the files and ran all the tests myself. I worked out the FIFO and SPT schedules by hand: FIFO (J1 = 8, J2 = 10, J3 = 14) and SPT (J2 = 4, J3 = 8, J1 = 14). I wrote the TEAM_LOG entry about Eymen's decision myself,i wrote the code for policies.py, test_policies.py, test_validator_known_issues.py, and the update to kpis.py.
- Verification / evidence: 24 tests pass (3 are expected failures that document validator problems). My hand-calculated finish times were 8, 10, 14 for FIFO and 4, 8, 14 for SPT, and they matched the test values.

## 2026-12-14 — Claude (AI assistant)

- Task: A1 and A2 (KPI notes and second test case), plus a read-through of Raed's reference_engine.py and runtime.py for A4 and A5.
- What I asked: Help me understand the review comments, check my KPI calculations, and review some parts of the team's code.
- What the AI did: Claude explained a few points, helped me check my calculations, and gave suggestions for the test case and code review.
- What I did myself: I designed the 20-minute test case, wrote the event list, calculated all KPIs by hand, and added the results to my notes. I also reviewed the team's code, ran all 31 tests, and committed my work.
- What I checked: The new tests match my hand calculations. The full test suite passed with 31 tests and 3 expected failures.
- Still to verify: The possible runtime.py problems were found by reading the code only. I have not tested them yet.

## 2026-12-15 — Claude (AI assistant)

- Task: A2, edge cases of the KPI calculator.
- What the AI did: Claude helped me review kpis.py and pointed out some edge cases to check. It also gave suggestions for the tests and a small fix.
- What I did myself: I added the tests, ran them, found the ZeroDivisionError in the shift length of 0 case, fixed it, and ran the tests again. All 35 tests passed. I also committed and pushed my work.
- Still open: The KeyError and events after minute 480 cases are noted in LOG.md but have not been fixed or tested yet.

## 2026-12-15 — Claude (AI assistant), A4

- Task: A4, comparison of FIFO and SPT_PM.
- What the AI did: It read Raed's reference_engine.py and found that the policy gain depends on hard-coded breakdown chances. It wrote the code of compare_policies.py, calculated the rough 95% interval formula.
- What I did myself: I ran the script twice and checked the recalculation, read the per-seed results, and wrote a report skeleton, and text and a paragraph for "Where the gain comes from" in my own words, added the limitations, and committed and pushed everything.
- What I checked: Every number in the report against the script output and the stored JSON file.
- Still open: I compared the team's engine policies, not my own policies.py from A3.

## 2026-12-19 — Claude (AI assistant), A5

- Task: A5, testing that rejected commands do not change the runtime state.
- How I used AI: I used Claude to help review runtime.py and database.py and understand which cases needed testing. It also helped me think of possible problems and review the test results.
- What I did myself: I wrote the runtime tests, set up the temporary database and frozen clock, installed the missing numpy package, and ran the tests. I checked the results and confirmed which problems were real. I also found that the bad set_speed values were already rejected, so that suspicion was incorrect.
- Verification / evidence: The tests confirmed two runtime problems and checked that rejected commands do not change the runtime state. The full suite ran 42 tests successfully, with 5 expected failures.
- Still open: Raed has not fixed the validator or the two runtime problems yet. The non-numeric set_scenario seed case has not been tested.

## 2026-12-19 — Claude (AI assistant), A2

- Task: A2, adding summaries and handling unusual data in the KPI calculator.
- How I used AI: I asked Claude to review the KPI calculator and suggest ways to handle job and worker summaries and unusual data. It also gave me some code and test suggestions.
- What I did myself: I reviewed the suggestions, added the changes to kpis.py and the tests, ran the full test suite, and committed and pushed my work. I also calculated the expected values for the queue-and-fault test case by hand.
- Verification / evidence: All 51 tests passed, including the cross-check against Raed's simulation. The earlier KPI results remained unchanged.
- Still open: No new issues are mentioned here.

## 2026-12-19 — Claude (AI assistant), A6

- Task: A6, working on the parts that did not depend on Raed's changes.
- AI assistance: I used Claude during the work to discuss some implementation details and review parts of the code.
- My work: I worked on the KPI comparison, kpi_report, the fault-only fix, and the traceability tests. I ran the tests, noticed that one test was missing from the count, found the misplaced test, corrected its indentation, and committed and pushed my changes.
- Verification / evidence: All three scenarios matched the expected results. The new tests passed, and the older tests still passed, including the cross-check with Raed's simulation.
- Still open: It is not yet clear whether Raed will use kpi_report. I have not changed the dashboard itself.

## 2026-12-19 — Claude (AI assistant), A3

- Task: A3, availability and maintenance rules for the scheduling policies.
- What the AI did: It read my policies.py and wrote the extended version with unavailable periods, the maintenance helpers and the new tests. It chose the rule that a whole operation waits until a period ends.
- What I did myself: I pasted the code, ran all tests, and committed and pushed. I checked that the hand-calculated examples (6.5 and 10.5 minutes mean completion) agree with the tests.
- What I checked: The older policy tests still pass, so the default behaviour did not change.
- Still open: The rule is different from the engine's pause-and-resume rule, and the policies are not connected to the app.


## 2026-12-19 - Dataset
- Asked Claude to help fill src/dataset.json. Claude wrote the generator script and the dataset test. I ran both, checked the output (373 lines, 73 tests OK) and committed them.
- I checked that the numbers are the same as my hand calculations and Raed's reference engine, because the generator asserts this.
