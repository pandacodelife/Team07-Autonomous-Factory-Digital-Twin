# E2 — Factory Input Data and Capacity

**Units:** minutes, jobs, jobs/h. **Horizon:** 480 min, empty start. "Assumed" = chosen input; "Calculated" = derived here.

## 1. Baseline inputs
| Parameter | Normal | High demand | Machine fault | Type |
|---|---|---|---|---|
| Arrival interval (min) | 6 | 4 | 6 | Assumed |
| First arrival | t = 0 | t = 0 | t = 0 | Assumed |
| Orders (arrivals < 480) | 80 | 120 | 80 | Calculated |
| M1 time (min/job) | 4 | 4 | 4 | Assumed |
| M2 time (min/job) | 6 | 6 | 6 | Assumed |
| M2 outage | none | none | [124, 184) = 60 min | Assumed |
| Interrupted job | n/a | n/a | resumes with remaining time | Assumed rule |
| Release / queue | unlimited logical | unlimited logical | unlimited logical | Assumed |
| Dispatch policy | FIFO | FIFO | FIFO | Assumed |
| Worker availability | 480 | 480 | 480 | Assumed |
| W3 handling | 2 min per completed job | same | same | Assumed |

**Resolved items**
- **QC time and reject rate: resolved inside the reference model.** QC and handling cost 2 min per completed job and are carried in W3's workload; QC is not a separate queueing server and no rejects occur (reject rate 0 %). Native OIP QC logic is outside the reference model.
- **AGV travel times:** exist only in the native OIP line and are not specified in the report; they do not affect the reference results. Left empty.
- **Shortened repair time of SPT + preventive: 40 min**, confirmed in `src/backend/reference_engine.py` (`run_stochastic_policy_trial`). Table 39 agrees: 18 min of preventive stop in nine seeds, 58 min in seed 104 (= 18 + 40).
- **Processing times in the stochastic experiment: resolved from the same code.** M1: normal(mean 4.0, SD 0.45), lower bound 2.5 min. M2: normal(mean 6.0, SD 0.95), lower bound 3.5 min (values below the bound are raised to it).

## 2. Capacity and bottleneck
- M1 = 60/4 = **15 jobs/h**; M2 = 60/6 = **10 jobs/h**; line = min(15, 10) = **10 jobs/h** → **M2 is the bottleneck**.

| Case | Demand (jobs/h) | M1 load | M2 load (capacity ratio) | Effect |
|---|---|---|---|---|
| Normal | 10 | 0.67 | 1.00 | M2 saturated; only startup loss |
| High demand | 15 | 1.00 | 1.50 | Queue grows; output capped by M2 |
| Fault | 10 | 0.67 | 1.00 (+ outage) | 60-min loss cannot be recovered (no spare M2 capacity) |

## 3. Closed-form expected completions
M2 can only start once the first job leaves M1, at t = 4. Available M2 time = 480 − 4 − outage.
- Normal: ⌊(480 − 4) / 6⌋ = ⌊79.33⌋ = **79**
- High demand: same M2 limit = **79** (unfinished 120 − 79 = **41**)
- Fault: ⌊(480 − 4 − 60) / 6⌋ = ⌊69.33⌋ = **69** (unfinished 80 − 69 = **11**)

Valid only while M2 is never starved after its first start (checked job-by-job in `E4_E5_Validation.xlsx`).

**Timelines.** Normal: job j finishes M2 at 10 + 6(j−1); last completion is job 79 at t = 478. Fault: job 20 finishes at 124 (outage begins); job 21 waits until 184 and finishes at 190; then job j finishes at 64 + 6j (job 69 at 478).

## 4. Expected utilization (busy ÷ 480 × 100)
| Worker | Normal | High | Fault | Basis |
|---|---|---|---|---|
| W1 / M1 | 66.67 % | 100.00 % | 66.67 % | 80×4 = 320; 120×4 = 480 |
| W2 / M2 | 99.17 % | 99.17 % | 86.67 % | 79×6 + 2 = 476; fault 480 − 4 − 60 = 416 |
| W3 / QC | 32.92 % | 32.92 % | 28.75 % | 79×2 = 158; 69×2 = 138 |

Review flag: > 85 % (a planning threshold only, not a fatigue limit).

## 5. Stochastic policy experiment inputs (see E5)
Seeds 101–110 shared by both policies; interarrival exponential, mean parameter 5.5 min, minimum 2 min; processing times as in section 1. Breakdown onset is uniform between 110 and 220 min. FIFO + reactive: 0.70 probability of a 60-min breakdown at the onset. SPT + preventive: 18-min preventive stop at [100, 118), and 0.15 probability of a 40-min breakdown starting 40 min after the onset. None of these values is estimated from a real plant.

## 6. Notes
Reference completions (79/79/69) differ from native OIP dispatches (78/78/68) by one job per scenario because of transport, finite buffers and inspection. Keep both sets in `dataset.json`.

*Machine-readable version: `dataset.json`. AI assistance: drafted with Claude; verified by hand and in `E4_E5_Validation.xlsx`.*
