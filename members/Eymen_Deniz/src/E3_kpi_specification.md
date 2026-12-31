# E3 — Industrial KPI Definitions

**Time unit:** minutes. **Observation horizon H:** 480 min (shift). **Agree with:** Alaa (implements the formulas), Raed (labels units on the dashboard).

## 1. Counting rules (apply to every KPI)
- **Arrived job:** arrival time < H.
- **Completed job:** finish time ≤ H (reference model) / accepted unit dispatched within H (native OIP).
- **Unfinished job:** arrived but not completed at H. Unfinished = Arrived − Completed.
- Unfinished jobs are **excluded** from throughput, cycle time and waiting time, and **included** in WIP until H.
- Busy time counts **partial work** on jobs still in process at H (e.g. M2 starts job 80 at t = 478 → 2 busy minutes).
- Report **Unfinished** and **WIP** next to cycle time and waiting; completed-only averages understate delay in overload cases.

## 2. Definitions
| KPI | Formula | Unit | Notes |
|---|---|---|---|
| Throughput | Completed × 60 / H | jobs/h | Completed within H only |
| Cycle time | mean over completed jobs of (finish − arrival) | min | Includes waiting and processing |
| Waiting time | mean over completed jobs of (M1 start − arrival) + (M2 start − M1 finish) | min | Excludes processing; a hold caused by an M2 outage counts as waiting |
| WIP (time-weighted) | Σ over all arrived jobs of (min(finish, H) − arrival) / H | jobs | Unfinished jobs counted until H |
| Machine busy time | Σ processing minutes inside [0, H] | min | Outage minutes are not busy |
| Utilization V1 | busy / H × 100 | % | **Official definition for the worker flag** (matches Team07 Table 26) |
| Utilization V2 | busy / (H − broken minutes) × 100 | % | Supplementary: use of the time the machine was available |
| Downtime | Σ (fault end − fault start), clipped to [0, H] | min | A fault still open at H counts until H |
| Worker use | worker busy / available × 100 | % | W1 = M1 busy, W2 = M2 busy, W3 = 2 × Completed / 480 |
| Review flag | worker use **> 85 %** | on/off | Planning threshold, **not** a fatigue or medical limit; exactly 85 % = off |
| Job conservation | Arrived = Completed + Unfinished | check | Must hold at every snapshot |

## 3. Worked example A — 20-minute shift (hand calculation)
Inputs: H = 20, M1 = 4, M2 = 6, arrivals 0, 6, 12, 18.

| Job | Arrives | M1 | M2 | Done | Time in system by H |
|---|---|---|---|---|---|
| J1 | 0 | 0–4 | 4–10 | 10 | 10 |
| J2 | 6 | 6–10 | 10–16 | 16 | 10 |
| J3 | 12 | 12–16 | 16–20 (not done) | — | 8 |
| J4 | 18 | 18–20 (not done) | — | — | 2 |

Completed 2, unfinished 2. Throughput = 2×60/20 = **6 jobs/h**. Cycle = (10+10)/2 = **10 min**. Waiting = **0**. WIP = (10+10+8+2)/20 = **1.5**. M1 busy 14 → **70 %**; M2 busy 16 → **80 %**. Downtime 0.

## 4. Worked example B — 60-minute shift with queueing and an outage
Inputs: H = 60, M1 = 4, M2 = 6, arrivals every 5 min (12 jobs), M2 outage [18, 24).
J3 starts M2 at 16, is interrupted at 18 and resumes at 24 with 4 min left, finishing at **28**. J4–J8 then finish at 34, 40, 46, 52, 58; J9 starts at 58 and is unfinished.

Completed **8**, unfinished **4**. Throughput = 8×60/60 = **8.0 jobs/h**. Cycle = 144/8 = **18.0 min**. Waiting = 58/8 = **7.25 min**. WIP = 194/60 = **3.233**. M1 busy **48**, M2 busy **50** (8 completed jobs × 6 min = 48, plus 2 min on J9 before t = 60; the 6 outage minutes are not busy). Downtime **6**. V1 (M2) = 50/60 = 83.3 %; V2 = 50/54 = 92.6 %.
*This case exercises the resume rule, queueing and V2, which example A does not.*

## 5. Scenario results (480 min, reference model)
| KPI | Normal | High demand | Machine fault |
|---|---|---|---|
| Arrived / completed / unfinished | 80 / 79 / 1 | 120 / 79 / 41 | 80 / 69 / 11 |
| Throughput (jobs/h) | 9.875 | 9.875 | 8.625 |
| Cycle time (min) | 10.00 | 88.00 | 52.61 |
| Waiting time (min) | 0.00 | 78.00 | 42.61 |
| WIP (jobs) | 1.66 | 21.66 | 8.39 |
| M1 busy (min), V1 | 320 (66.7 %) | 480 (100 %) | 320 (66.7 %) |
| M2 busy (min), V1 / V2 | 476 (99.2 %) | 476 (99.2 %) | 416 (86.7 % / 99.0 %) |
| Downtime M2 (min) | 0 | 0 | 60 |
| Worker flag | W2 ON | W1, W2 ON | W2 ON |

All values are recomputed independently in `E4_E5_Validation.xlsx`.

## 6. Decisions and notes
1. **Agreed (TEAM_LOG, 2026-12-15):** V1 (÷ 480) is the official worker-flag basis; V2 is shown only as supplementary (they differ in the fault case: 86.7 % vs 99.0 %).
2. The native OIP model counts dispatches and uses finite buffers, so its numbers (78/78/68) are not comparable to the reference model without stating that.
3. **Arrival rule:** the calculator also counts a job arriving exactly at the check time (matching the team engine). In a 480-min shift no job arrives at minute 480, so the results are the same as with arrival < H.
4. **Checked in the team calculator (2026-12-30):** example B matches `kpis.py` (`members/Alaa_Nassief/tests/test_eymen_cases.py`).

*AI assistance: drafted with Claude; all numbers hand-checked. Log in AI_LOG.md.*
