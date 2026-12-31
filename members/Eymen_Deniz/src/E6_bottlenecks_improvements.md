# E6 — Bottlenecks and Process Improvements

Evidence base: `E5_scenarios_experiments.md` and `E4_E5_Validation.xlsx`. Predictions marked † are verified by two independent methods (workbook timelines and a script; the two-server case by hand formula) and depend on the assumptions stated in E5. The faster-M2 (5 min) predictions were also checked in the team's simulation on 2026-12-30 (`members/Alaa_Nassief/tests/test_eymen_cases.py`). The second-station and release-control predictions have not been run there.

## 1. Constraint analysis
- **Binding constraint: M2** (6 min, 10 jobs/h) in every scenario. M1 (15 jobs/h) is not binding: 66.7 % busy at normal demand.
- M2 has **no spare capacity** at normal demand (utilization 1.00 → 99.2 % measured), so lost M2 time is lost output: 1 job per 6 min of downtime.
- Under high demand M1 shows 100 % busy only because arrivals keep it fed; it is the **next** constraint once M2 is improved (15 jobs/h).
- Larger buffers do not raise throughput (an upstream queue just holds more waiting jobs).

## 2. Prioritized improvements
| # | Improvement | Output | Waiting | WIP | Downtime | Workload | Evidence |
|---|---|---|---|---|---|---|---|
| 1 | **Increase M2 capacity** (cycle 6 → 5 min, or a second M2 station) | High demand: 79 → 95 (faster cycle) or 118 (second station)†; normal demand: no change; fault: 69 → 79† | High: 78 → 47 / 0 min† | High: 21.7 → 13.8 / 2.5† | Outage becomes recoverable† | W2 relief: ~74 % per operator with two stations† | Sensitivity table, E5 §3 |
| 2 | **Protect M2 availability** (preventive maintenance, spares, fast repair) | +5.2 jobs mean (+7.6 %, CI 1.6–8.8) under the combined SPT+PM policy | −29 min mean waiting in the trials | not reported | 36 → 22 min (includes planned stops) | not reported | Paired experiment; assumptions not from a plant |
| 3 | **Control order release / quote lead time** (release at about M2's pace, 1 job per 6 min) | No change (still 79) | Released jobs ~0 min instead of 78 min† | 21.7 → ~1.7† | none | none | Normal scenario already gives 79 with 0 waiting; backlog moves outside the line (as in the native model) |
| 4 | **Rebalance workload** (rotation or a second operator at M2) | none directly | none | none | none | W2 above the 85 % flag in all scenarios; W1 100 % in High | Table 26 / workbook |

## 3. Recommendation
1. **First: improve M2** (option 1). It is the only lever that raises output under high demand and the only one that makes the line robust to an outage. Check M1 next, since it saturates at 15 jobs/h.
2. **Second: M2 maintenance** (option 2), cheap and compatible with option 1, but run the 2×2 factorial before claiming which part (dispatch vs maintenance) is responsible.
3. **Third: release control** (option 3) if capacity cannot be added: it cannot raise output but removes 78 minutes of in-line waiting and keeps WIP low. Unreleased orders still wait, so promised delivery dates must reflect 10 jobs/h.
4. Do **not** spend on M1 speed or bigger buffers first.

## 4. Trade-offs and limits
- Options 1 and 4 add cost (machine, operator); the model has no cost data, so ROI is not estimated.
- Fault-case gains assume the outage keeps its 60-min length and, for two stations, hits both.
- All figures come from a deterministic/assumed model, not field data; calibrate before field use (see E7).

*AI assistance: drafted with Claude; the author must verify each recommendation against the simulation outputs. Log in AI_LOG.md.*
