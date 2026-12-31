# E7 — Final Validation and Usability

## 1. Verification vs validation
- **Verification** (is the model built right?): reference results reproduced independently in `E4_E5_Validation.xlsx` — 51/51 comparisons pass (three 480-min scenarios, 20-min hand case), closed-form completions ⌊(480−4−outage)/6⌋ = 79 / 79 / 69 match, native inventory conservation passes (Orders − Completed = backlog + live carriers), paired-policy statistics reproduced.
- **Validation** (is it the right model?): **limited.** No plant data, no representative-user study. Evidence is face validity, agreement with queueing/capacity theory (M2 bottleneck, 40 extra orders add no output) and external datasets that are not calibrated to M2. Claims must stay "under the modeled conditions".
- **Team code check (2026-12-30):** Case 2 (60-min, queue + outage) run through `kpis.py` gives completed 8, unfinished 4, cycle 18.0, waiting 7.25, WIP 3.233, M2 busy 50, as expected (`members/Alaa_Nassief/tests/test_eymen_cases.py`). Workbook status: 88 PASS / 0 FAIL / 0 PENDING (includes sensitivity cases).

## 2. Reproduction procedure (for a teammate)
1. Open `E4_E5_Validation.xlsx`, sheet Summary; read Expected vs Actual and the Result column.
2. For a scenario, open its sheet; parameters in B3:B8, per-job timeline below.
3. Run the same inputs in the application; paste the values into the blue Actual cells; PASS/FAIL updates.
4. Compare native OIP counts only on the Native_Check sheet, never against reference values.

## 3. Usability sample tasks (to be run by a teammate, results to fill in)
| # | Task | Success criterion | Result | Time | Issues |
|---|---|---|---|---|---|
| 1 | Launch the application | Browser interface opens at 127.0.0.1:8000 | | | |
| 2 | Select High demand and read completed jobs, waiting and WIP | 79 / 78.00 / 21.66 and labels match the selected source | | | |
| 3 | Identify the bottleneck from the interface | Names M2 without help | | | |
| 4 | Find which workers carry the review flag in Fault | W2 only; reads 86.7 % | | | |
| 5 | Export CSV and JSON | Files open and match the selected scenario | | | |
| 6 | Operate by keyboard only (scenario, run, export) | Reachable, focus visible | | | |
| 7 | Explain what the 85 % flag means | Says "planning threshold, not fatigue" | | | |
Existing evidence: contrast 6.88–15.38:1 (target ≥ 4.5:1), R7 recorded as **partial** (full keyboard evaluation incomplete).

## 4. Discrepancy and limitation log
| ID | Observation | Explanation / status |
|---|---|---|
| D1 | Reference completes 79/79/69, native OIP 78/78/68 | Different boundaries (transport, finite buffers, QC, dispatch). Explained; keep separate |
| D2 | High demand: reference unfinished 41, native 42; native spawned only 88 of 120 | 32 orders stay in backlog at receiving because the six FIFO zones are finite. Explained |
| D3 | Native throughput tags 9.743 / 9.743 / 8.494 vs normalized 9.75 / 9.75 / 8.50 | Eight-hour normalization of the native counters. Minor, documented |
| D4 | Worker flag basis: V1 (÷480) vs V2 (÷ available time) differ in Fault (86.7 % vs 99.0 %) | V1 is official (matches Table 26); V2 shown as supplementary. Agreed (TEAM_LOG, 2026-12-15). Closed |
| D5 | Report CI 1.64–8.76 vs recomputed 1.634–8.766 | Rounding of the SD. No action |
| D6 | Policy experiment changes dispatch and maintenance together; downtime of SPT+PM includes the planned 18-min stop | Cannot attribute the +5.2 jobs; run a 2×2 factorial |
| D7 | QC time/reject rate: carried inside W3 (2 min/completed job, 0 % rejects) in the reference model; AGV times not specified; processing-time parameters and the 40-min SPT+PM repair confirmed in `reference_engine.py` (see E2) | QC and parameters resolved; AGV out of reference scope |
| D8 | R7 partial; no user study | Declared limitation; run section 3 tasks |
| D9 | Failure model: breakdown probability 0.70 is an assumption; FIFO downtime is only 0 or 60 min | Not plant data; do not generalize |

## 5. Statement of limits (for the report)
The system supports reproducible *comparisons* of scheduling, maintenance and capacity decisions under stated assumptions. It is not calibrated to a real plant, is not safety-certified, and the 85 % worker threshold is a planning flag only.

*AI assistance: drafted with Claude; discrepancy items checked against the Team07 report tables and the workbook. Log in AI_LOG.md.*
