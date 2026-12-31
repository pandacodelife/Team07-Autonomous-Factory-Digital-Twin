# E5 — Scenario Design and Experiments

**Workbook:** `E4_E5_Validation.xlsx` (sheets Normal / High / Fault / Policy_Paired). **Horizon:** 480 min, empty start, FIFO, M1 = 4 min, M2 = 6 min unless stated.

## 1. Scenario definitions (documented, matched inputs)
| | Normal | High demand | Machine fault |
|---|---|---|---|
| Arrival interval (min) | 6 | 4 | 6 |
| Orders | 80 | 120 | 80 |
| M2 outage | none | none | [124, 184) |
| What differs from Normal | — | demand +50 % | one 60-min M2 outage |

Scenarios differ in exactly one documented input each, so any KPI change is attributable. Results (verified by hand, 51/51 checks pass): completed 79 / 79 / 69; unfinished 1 / 41 / 11; waiting 0 / 78.00 / 42.61 min; WIP 1.66 / 21.66 / 8.39.

**Key reading.** High demand adds 40 orders and **zero** output: M2 (10 jobs/h) is saturated in Normal already, so extra orders only wait. The outage costs exactly 10 jobs = 60 min ÷ 6 min/job, because there is no spare M2 capacity to catch up.

## 2. Paired policy experiment (R3), recomputed independently
Seeds 101–110 shared by both policies (same arrivals, processing draws and failure-propensity draw).

| Metric | FIFO + reactive | SPT + preventive |
|---|---|---|
| Completed jobs | 68.70 ± 5.19 | 73.90 ± 5.20 |
| Downtime (min) | 36.00 ± 30.98 | 22.00 ± 12.65 |

Paired difference: mean **+5.20 jobs (+7.57 %)**, SD 4.98, SE 1.576, t(9, 95 %) = 2.262 → **95 % CI 1.63 to 8.77** (report: 1.64–8.76; the 0.006 gap is rounding of the SD). Seven seeds improved, two tied, one declined. All Table 25 statistics reproduced.

**Uncertainty and limits (state these in the report):**
- The experiment changes **two things at once** (dispatch rule and maintenance), so the +5.2 cannot be credited to either. A 2×2 factorial (FIFO/SPT × reactive/preventive) is needed to separate them.
- Breakdown probabilities (0.70 vs 0.15), the repair times (60 min FIFO, 40 min SPT+PM) and the 18-min preventive stop are **assumptions in the code, not plant data**. The 5.2-job gain is conditional on them.
- SPT+PM downtime (mostly 18 min) includes the planned preventive stop (confirmed in `reference_engine.py`), so "downtime 36 → 22" mixes planned and unplanned time.
- 10 seeds is small; the CI is wide (1.6 to 8.8 jobs).
- In the 4 seeds with no FIFO breakdown (101, 107, 109, 110) the difference is only −1 to +1 job, so most of the gain seems linked to the breakdown and maintenance assumptions, not to SPT order alone (see Alaa's `report_A4.md`).

## 3. Sensitivity tests
Each single-server case is computed **two independent ways**: spreadsheet timelines in `E4_E5_Validation.xlsx` and a separate script; all 26 comparisons agree. The two-server case follows a hand formula (M2 never queues because 6 < 2 × 4, so job j finishes at 4j + 6 and completed = ⌊(480 − 6)/4⌋ = 118; workbook check passes). **Checked in the team simulation (2026-12-30):** the four single-server changes (M2 5 min in High, Normal and Fault, and arrival interval 5 min) match (`members/Alaa_Nassief/tests/test_eymen_cases.py`). The two-station cases are **not** run in the team simulation, which has one M2.

| Change (all else as base) | Scenario | Completed | Unfinished | Waiting (min) | WIP | Observation |
|---|---|---|---|---|---|---|
| Base | High demand | 79 | 41 | 78.0 | 21.66 | Reference |
| M2 time 6 → 5 min | High demand | **95** | 25 | 47.0 | 13.79 | M2 still the bottleneck (12 jobs/h < 15) |
| Second M2 station (2 servers) | High demand | **118** | 2 | 0.0 | 2.48 | M1 (15 jobs/h) becomes the bottleneck |
| M2 time 5 min | Normal | 79 | 1 | 0.0 | 1.49 | Output unchanged: demand-limited; cycle 10 → 9 min |
| Second M2 station | Normal | 79 | 1 | 0.0 | 1.66 | No output gain at normal demand |
| M2 time 5 min | Fault | **79** | 1 | 23.2 | 5.30 | Spare capacity lets the line recover the outage |
| Second M2 station* | Fault | 79 | 1 | 7.6 | 2.91 (script only) | *assumes the outage stops both servers (worst case) |
| Arrival interval 5 min | Demand sweep | 79 | 17 | 39.0 | 9.66 | Any interval ≤ 6 min gives the same 79 |

**Staffing sensitivity.** W2 serves M2 at 99.2 % in Normal and High and 86.7 % in Fault, so it is above the 85 % review flag in every scenario. In the 2-server case each M2 operator would run at about 74 % (712 busy min over 2 × 480). Worker numbers are modeled planning values, not fatigue measures.

## 4. Conclusions you can defend
1. M2 is the capacity constraint in all three scenarios.
2. Any demand above 10 jobs/h creates backlog, not output.
3. Capacity added at M2 pays off only under high demand or after disruption; it does nothing for output at normal demand.
4. The reported policy gain is real under the stated assumptions but is a combined effect with wide uncertainty.

*AI assistance: drafted with Claude; statistics and predictions recomputed in the workbook and a separate script. Log in AI_LOG.md.*
