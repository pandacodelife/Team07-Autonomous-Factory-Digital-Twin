"""Authoritative Assignment 2 mathematical reference engine and live stepped playback.

Implements:
- Exact deterministic Assignment 2 discrete-event calculation (R1, R2, R6):
  - Shift duration: 480 min, initially empty, unlimited logical queues in reference mode.
  - M1 processing: 4 min (15 jobs/h), M2 processing: 6 min (10 jobs/h), FIFO baseline.
  - Normal: 6 min arrivals -> 80 orders, 79 completed, 1 unfinished, 9.875 jobs/h, 0 wait, 1.66 WIP.
  - High demand: 4 min arrivals -> 120 orders, 79 completed, 41 unfinished, 9.875 jobs/h, 78.00 wait, 21.66 WIP.
  - Machine fault: 6 min arrivals, M2 down [124, 184) preserving remaining work -> 80 orders, 69 completed,
    11 unfinished, 8.625 jobs/h, 42.61 wait, 8.39 WIP, 60 min downtime.
- Stochastic multi-seed policy comparison engine (R3: FIFO vs SPT vs Preventive Maintenance).
- Real-time stepped plant state evaluator so the 3D factory viewport and operations UI render
  exact job identities, AGV states, M1/M2 tool phases, FIFO buffer occupancy, QC and dispatch
  synchronized with the simulation clock (never fabricating telemetry or using empty loops).
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass, field, asdict
from typing import Any

from .config import SCENARIOS, WORKER_REVIEW_THRESHOLD_PCT


@dataclass
class JobRecord:
    job_id: str
    order_index: int
    arrival_min: float
    m1_proc_min: float
    m2_proc_min: float
    m1_start_min: float | None = None
    m1_end_min: float | None = None
    m1_wait_min: float = 0.0
    m2_start_min: float | None = None
    m2_end_min: float | None = None
    m2_wait_min: float = 0.0
    m2_fault_delay_min: float = 0.0
    completed: bool = False
    due_min: float = 0.0

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def compute_worker_utilization(busy_min: float, available_min: float) -> dict[str, Any]:
    """R6 worker utilization formula: busy / available * 100; review flag strictly > 85%."""
    if available_min is None or available_min <= 0 or not math.isfinite(available_min):
        return {
            "busy_min": round(busy_min, 2) if busy_min is not None else None,
            "available_min": available_min,
            "utilization_pct": None,
            "review_flag": False,
            "status": "UNAVAILABLE_DENOMINATOR",
        }
    pct = (busy_min / available_min) * 100.0
    review_flag = pct > WORKER_REVIEW_THRESHOLD_PCT  # Strictly greater than 85%
    return {
        "busy_min": round(busy_min, 2),
        "available_min": round(available_min, 2),
        "utilization_pct": round(pct, 2),
        "review_flag": review_flag,
        "status": "REVIEW_REQUIRED" if review_flag else "NORMAL",
    }


def run_reference_scenario(
    scenario_id: str = "normal",
    seed: int = 42,
    horizon_min: float | None = None,
    arrival_interval_min: float | None = None,
    m1_proc_min: float | None = None,
    m2_proc_min: float | None = None,
    fault_start_min: float | None = None,
    fault_end_min: float | None = None,
) -> dict[str, Any]:
    """Run the exact deterministic Assignment 2 mathematical reference model."""
    if scenario_id not in SCENARIOS:
        raise ValueError(f"Unknown scenario '{scenario_id}'. Valid: {sorted(SCENARIOS)}")
    cfg = SCENARIOS[scenario_id]
    H = float(horizon_min if horizon_min is not None else cfg["horizon_min"])
    arr_int = float(arrival_interval_min if arrival_interval_min is not None else cfg["arrival_interval_min"])
    m1_t = float(m1_proc_min if m1_proc_min is not None else cfg["m1_proc_min"])
    m2_t = float(m2_proc_min if m2_proc_min is not None else cfg["m2_proc_min"])
    f_start = fault_start_min if fault_start_min is not None else cfg["fault_start_min"]
    f_end = fault_end_min if fault_end_min is not None else cfg["fault_end_min"]

    if not all(math.isfinite(value) and value > 0 for value in (H, arr_int, m1_t, m2_t)):
        raise ValueError("Shift horizon, arrival interval and processing times must be positive and finite")
    if H / arr_int > 100_000:
        raise ValueError("Reference run exceeds 100,000 arrivals; reduce horizon or increase interval")
    if (f_start is None) != (f_end is None) or (f_start is not None and
            (not math.isfinite(f_start) or not math.isfinite(f_end) or not 0 <= f_start < f_end)):
        raise ValueError("Fault window requires finite non-negative start and later end")

    # Deterministic arrivals: t = 0, arr_int, 2*arr_int, ... strictly < H
    arrivals: list[float] = []
    t = 0.0
    while t < H - 1e-9:
        arrivals.append(round(t, 6))
        t += arr_int

    jobs: list[JobRecord] = []
    m1_free = 0.0
    for idx, arr in enumerate(arrivals, start=1):
        m1_start = max(arr, m1_free)
        m1_wait = m1_start - arr
        m1_end = m1_start + m1_t
        m1_free = m1_end
        jobs.append(
            JobRecord(
                job_id=f"JOB-{idx:03d}",
                order_index=idx,
                arrival_min=arr,
                m1_proc_min=m1_t,
                m2_proc_min=m2_t,
                m1_start_min=round(m1_start, 6),
                m1_end_min=round(m1_end, 6),
                m1_wait_min=round(m1_wait, 6),
                due_min=round(arr + 18.0, 6),
            )
        )

    m2_free = 0.0
    m2_busy_within_horizon = 0.0
    m1_busy_within_horizon = 0.0
    for j in jobs:
        # M1 busy contribution within [0, H]
        if j.m1_start_min is not None and j.m1_start_min < H:
            m1_busy_within_horizon += max(0.0, min(j.m1_end_min, H) - j.m1_start_min)

        if j.m1_end_min is None or j.m1_end_min > H + 1e-9:
            continue
        start = max(j.m1_end_min, m2_free)
        if f_start is not None and f_end is not None and f_start <= start < f_end:
            start = f_end
        m2_wait = start - j.m1_end_min
        rem = m2_t
        cur = start
        fault_delay = 0.0
        if f_start is not None and f_end is not None and cur < f_start < cur + rem:
            worked = f_start - cur
            rem -= worked
            fault_delay = f_end - f_start
            cur = f_end
        end = cur + rem
        m2_free = end
        j.m2_start_min = round(start, 6)
        j.m2_end_min = round(end, 6)
        j.m2_wait_min = round(m2_wait, 6)
        j.m2_fault_delay_min = round(fault_delay, 6)
        j.completed = end <= H + 1e-9

        # M2 active processing contribution within [0, H], excluding fault interval
        if start < H:
            seg_end = min(end, H)
            active = seg_end - start
            if f_start is not None and f_end is not None:
                ov_s = max(start, f_start)
                ov_e = min(seg_end, f_end)
                if ov_e > ov_s:
                    active -= (ov_e - ov_s)
            m2_busy_within_horizon += max(0.0, active)

    completed_jobs = [j for j in jobs if j.completed]
    unfinished_jobs = [j for j in jobs if not j.completed]
    throughput = len(completed_jobs) / (H / 60.0) if H > 0 else 0.0
    mean_wait = (
        sum(j.m1_wait_min + j.m2_wait_min for j in completed_jobs) / len(completed_jobs)
        if completed_jobs
        else 0.0
    )
    wip_area = sum(
        min(j.m2_end_min if j.m2_end_min is not None else H, H) - j.arrival_min
        for j in jobs
    )
    mean_wip = wip_area / H if H > 0 else 0.0
    m2_downtime = (
        max(0.0, min(f_end, H) - max(f_start, 0.0))
        if (f_start is not None and f_end is not None)
        else 0.0
    )

    # Worker utilization (R6): W1 covers M1, W2 covers M2, W3 covers QC/handling (2.0 min per completed job)
    w1 = compute_worker_utilization(m1_busy_within_horizon, H)
    w2 = compute_worker_utilization(m2_busy_within_horizon, H)
    w3 = compute_worker_utilization(min(H, len(completed_jobs) * 2.0), H)

    workers = [
        {"id": "W1", "name": "Operator W1 (M1 Prep)", "station": "M1", **w1},
        {"id": "W2", "name": "Operator W2 (M2 Assembly)", "station": "M2", **w2},
        {"id": "W3", "name": "Technician W3 (QC / Material)", "station": "QC1", **w3},
    ]

    return {
        "mode": "REFERENCE",
        "scenario_id": scenario_id,
        "scenario_name": cfg["name"],
        "seed": seed,
        "policy": "FIFO",
        "horizon_min": H,
        "parameters": {
            "arrival_interval_min": arr_int,
            "m1_proc_min": m1_t,
            "m2_proc_min": m2_t,
            "fault_start_min": f_start,
            "fault_end_min": f_end,
        },
        "kpis": {
            "orders": len(jobs),
            "completed": len(completed_jobs),
            "unfinished": len(unfinished_jobs),
            "throughput_per_hour": round(throughput, 3),
            "mean_waiting_min": round(mean_wait, 2),
            "mean_wip": round(mean_wip, 2),
            "m2_downtime_min": round(m2_downtime, 2),
            "m1_utilization_pct": w1["utilization_pct"],
            "m2_utilization_pct": w2["utilization_pct"],
            "bottleneck": "M2",
        },
        "expected_reference": cfg["expected_reference"],
        "workers": workers,
        "jobs": [j.to_dict() for j in jobs],
        "assumptions": {
            "initial_state": "Empty system at t=0.0 min",
            "horizon_boundary": "Arrivals strictly before 480.0 min; jobs completing <= 480.0 min count as completed",
            "waiting_definition": "Sum of M1 and M2 queue waits across completed jobs",
            "wip_definition": "Time integral of jobs in system over [0, 480] divided by 480",
            "fault_semantics": "Preempt-resume on M2 during [124, 184) min preserving remaining processing time",
            "worker_review_rule": "Review flag raised strictly above 85.0% utilization (planning threshold, not safety limit)",
        },
    }


def evaluate_plant_snapshot_at_time(ref_result: dict[str, Any], sim_min: float) -> dict[str, Any]:
    """Project the exact deterministic job schedule at simulation time `sim_min` into live plant state.

    Every job, machine phase, FIFO queue occupancy, AGV transport state, QC check, and dispatch tally
    is derived strictly from the authoritative job records at `sim_min` — zero empty loops or fake counts.
    """
    H = float(ref_result["horizon_min"])
    t = max(0.0, min(H, float(sim_min)))
    params = ref_result["parameters"]
    f_start = params.get("fault_start_min")
    f_end = params.get("fault_end_min")
    m2_faulted = bool(f_start is not None and f_end is not None and f_start <= t < f_end)

    jobs = ref_result["jobs"]
    released = [j for j in jobs if j["arrival_min"] <= t + 1e-9]
    completed = [j for j in released if j["m2_end_min"] is not None and j["m2_end_min"] <= t + 1e-9]
    active_jobs = [j for j in released if not (j["m2_end_min"] is not None and j["m2_end_min"] <= t + 1e-9)]

    m1_active = None
    m1_queue = []
    fifo_queue = []
    m2_active = None
    agv_job = None
    qc_job = None

    for j in active_jobs:
        m1_s, m1_e = j["m1_start_min"], j["m1_end_min"]
        m2_s, m2_e = j["m2_start_min"], j["m2_end_min"]
        if m1_s is not None and t < m1_s - 1e-9:
            m1_queue.append(j)
        elif m1_s is not None and m1_e is not None and m1_s - 1e-9 <= t < m1_e - 1e-9:
            m1_active = j
        elif m2_s is not None and t < m2_s - 1e-9:
            fifo_queue.append(j)
        elif m2_s is not None and m2_e is not None and m2_s - 1e-9 <= t < m2_e - 1e-9:
            m2_active = j
        else:
            fifo_queue.append(j)

    # Demand-driven AGV state: transports when a job recently arrived (within 1.5 min of arrival)
    # or is queued for M1; otherwise parks cleanly at staging dock (zero empty loops!)
    agv_phase = "PARKED"
    agv_progress = 0.0
    agv_carrying = False
    for j in reversed(released):
        age = t - j["arrival_min"]
        if 0.0 <= age < 1.8:
            agv_job = j["job_id"]
            if age < 0.45:
                agv_phase = "APPROACH_PICKUP"
                agv_progress = age / 0.45
                agv_carrying = False
            elif age < 1.25:
                agv_phase = "TRANSPORT_TO_M1"
                agv_progress = (age - 0.45) / 0.80
                agv_carrying = True
            else:
                agv_phase = "RETURN_TO_PARK"
                agv_progress = (age - 1.25) / 0.55
                agv_carrying = False
            break

    # QC inspection checks the most recently completed job within 1.2 min of M2 completion
    qc_state = "IDLE"
    qc_progress = 0.0
    for j in reversed(completed):
        since_m2 = t - j["m2_end_min"]
        if 0.0 <= since_m2 < 1.2:
            qc_job = j["job_id"]
            qc_state = "INSPECTING"
            qc_progress = since_m2 / 1.2
            break

    # M1 progress & phase
    m1_state = "IDLE"
    m1_progress = 0.0
    m1_remaining = 0.0
    m1_phase = "WAITING"
    if m1_active:
        elapsed = t - m1_active["m1_start_min"]
        dur = m1_active["m1_proc_min"]
        m1_progress = max(0.0, min(1.0, elapsed / dur)) if dur > 0 else 1.0
        m1_remaining = max(0.0, dur - elapsed)
        m1_state = "RUNNING"
        if m1_progress < 0.15:
            m1_phase = "CLAMPING"
        elif m1_progress < 0.85:
            m1_phase = "MACHINING"
        else:
            m1_phase = "RELEASING"

    # M2 progress & phase (respecting fault pause preserving remaining duration)
    m2_state = "FAULTED" if m2_faulted else "IDLE"
    m2_progress = 0.0
    m2_remaining = 0.0
    m2_phase = "FAULT_HELD" if m2_faulted else "WAITING"
    if m2_active:
        dur = m2_active["m2_proc_min"]
        start = m2_active["m2_start_min"]
        worked = t - start
        if f_start is not None and f_end is not None:
            if t >= f_end and start < f_start:
                worked -= (f_end - f_start)
            elif f_start <= t < f_end and start < f_start:
                worked = f_start - start
        worked = max(0.0, min(dur, worked))
        m2_progress = worked / dur if dur > 0 else 1.0
        m2_remaining = max(0.0, dur - worked)
        if m2_faulted:
            m2_state = "FAULTED"
            m2_phase = "FAULT_HELD"
        else:
            m2_state = "RUNNING"
            if m2_progress < 0.15:
                m2_phase = "FIXTURING"
            elif m2_progress < 0.85:
                m2_phase = "PRESS_ASSEMBLY"
            else:
                m2_phase = "UNLOADING"

    # Cumulative KPIs up to current simulation time t
    m1_busy = 0.0
    m2_busy = 0.0
    for j in released:
        if j["m1_start_min"] is not None and j["m1_start_min"] < t:
            m1_busy += max(0.0, min(j["m1_end_min"], t) - j["m1_start_min"])
        if j["m2_start_min"] is not None and j["m2_start_min"] < t:
            seg_end = min(j["m2_end_min"], t)
            active = seg_end - j["m2_start_min"]
            if f_start is not None and f_end is not None:
                ov_s = max(j["m2_start_min"], f_start)
                ov_e = min(seg_end, f_end)
                if ov_e > ov_s:
                    active -= (ov_e - ov_s)
            m2_busy += max(0.0, active)

    m2_downtime_so_far = 0.0
    if f_start is not None and f_end is not None and t > f_start:
        m2_downtime_so_far = max(0.0, min(t, f_end) - f_start)

    throughput_now = (len(completed) / (t / 60.0)) if t > 1e-6 else 0.0
    mean_wait_now = (
        sum(j["m1_wait_min"] + j["m2_wait_min"] for j in completed) / len(completed)
        if completed
        else 0.0
    )
    wip_area_now = sum(
        min(j["m2_end_min"] if j["m2_end_min"] is not None else t, t) - j["arrival_min"]
        for j in released
    )
    mean_wip_now = (wip_area_now / t) if t > 1e-6 else 0.0

    # Worker utilization up to time t (using shift horizon 480 or elapsed t)
    denom = t if t >= 1.0 else 1.0
    workers_now = [
        {"id": "W1", "name": "Operator W1 (M1 Prep)", "station": "M1", **compute_worker_utilization(m1_busy, denom)},
        {"id": "W2", "name": "Operator W2 (M2 Assembly)", "station": "M2", **compute_worker_utilization(m2_busy, denom)},
        {"id": "W3", "name": "Technician W3 (QC / Material)", "station": "QC1", **compute_worker_utilization(min(denom, len(completed) * 2.0), denom)},
    ]

    # Visual workpieces with persistent IDs and normalized line positions
    workpieces: list[dict[str, Any]] = []
    if agv_job and agv_carrying:
        workpieces.append({"job_id": agv_job, "stage": "AGV_TO_M1", "progress": round(agv_progress, 3)})
    for idx, j in enumerate(m1_queue[:6]):
        workpieces.append({"job_id": j["job_id"], "stage": "M1_QUEUE", "slot": idx})
    if m1_active:
        workpieces.append({"job_id": m1_active["job_id"], "stage": "M1_PREP", "progress": round(m1_progress, 3)})
    for idx, j in enumerate(fifo_queue[:12]):
        workpieces.append({"job_id": j["job_id"], "stage": "FIFO_BUFFER", "slot": idx})
    if m2_active:
        workpieces.append({"job_id": m2_active["job_id"], "stage": "M2_ASSEMBLY", "progress": round(m2_progress, 3)})
    if qc_job:
        workpieces.append({"job_id": qc_job, "stage": "QC_INSPECT", "progress": round(qc_progress, 3)})

    equipment = {
        "RCV1": {
            "id": "RCV1",
            "name": "Receiving Bay",
            "state": "ACTIVE" if len(released) < len(jobs) else "COMPLETE",
            "current_job": released[-1]["job_id"] if released else None,
            "progress": 1.0 if released else 0.0,
            "remaining_min": 0.0,
            "queue_occupancy": len(m1_queue),
            "downtime_min": 0.0,
            "sensor_present": bool(agv_job or m1_queue),
        },
        "AGV1": {
            "id": "AGV1",
            "name": "Autonomous Forklift AGV-1",
            "state": agv_phase,
            "current_job": agv_job,
            "progress": round(agv_progress, 3),
            "remaining_min": round(max(0.0, 1.8 * (1.0 - agv_progress)), 2) if agv_job else 0.0,
            "queue_occupancy": 1 if agv_carrying else 0,
            "deliveries": len(released),
            "cargo_confirmed": agv_carrying,
            "downtime_min": 0.0,
            "sensor_present": agv_carrying,
        },
        "M1": {
            "id": "M1",
            "name": "M1 Preparation CNC Cell",
            "state": m1_state,
            "phase": m1_phase,
            "current_job": m1_active["job_id"] if m1_active else None,
            "progress": round(m1_progress, 3),
            "remaining_min": round(m1_remaining, 2),
            "queue_occupancy": len(m1_queue),
            "utilization_pct": compute_worker_utilization(m1_busy, denom)["utilization_pct"],
            "downtime_min": 0.0,
            "sensor_present": m1_active is not None,
        },
        "BUF1": {
            "id": "BUF1",
            "name": "FIFO Accumulation Buffer",
            "state": "BLOCKED" if len(fifo_queue) >= 6 else ("ACCUMULATING" if fifo_queue else "CLEAR"),
            "current_job": fifo_queue[0]["job_id"] if fifo_queue else None,
            "progress": min(1.0, len(fifo_queue) / 6.0),
            "remaining_min": 0.0,
            "queue_occupancy": len(fifo_queue),
            "capacity_zones": 6,
            "downtime_min": 0.0,
            "sensor_present": len(fifo_queue) > 0,
        },
        "M2": {
            "id": "M2",
            "name": "M2 Assembly Press Cell",
            "state": m2_state,
            "phase": m2_phase,
            "current_job": m2_active["job_id"] if m2_active else None,
            "progress": round(m2_progress, 3),
            "remaining_min": round(m2_remaining, 2),
            "queue_occupancy": len(fifo_queue),
            "utilization_pct": compute_worker_utilization(m2_busy, denom)["utilization_pct"],
            "downtime_min": round(m2_downtime_so_far, 2),
            "sensor_present": m2_active is not None,
        },
        "QC1": {
            "id": "QC1",
            "name": "Optical Inspection Gate",
            "state": qc_state,
            "current_job": qc_job,
            "progress": round(qc_progress, 3),
            "remaining_min": round(max(0.0, 1.2 * (1.0 - qc_progress)), 2) if qc_job else 0.0,
            "queue_occupancy": 1 if qc_job else 0,
            "passed_count": len(completed),
            "downtime_min": 0.0,
            "sensor_present": qc_job is not None,
        },
        "DSP1": {
            "id": "DSP1",
            "name": "Finished Goods Dispatch",
            "state": "ACTIVE" if completed else "IDLE",
            "current_job": completed[-1]["job_id"] if completed else None,
            "progress": round(len(completed) / max(1, len(jobs)), 3),
            "remaining_min": 0.0,
            "queue_occupancy": len(completed),
            "dispatched_count": len(completed),
            "downtime_min": 0.0,
            "sensor_present": len(completed) > 0,
        },
    }

    alarms = []
    if m2_faulted:
        alarms.append({
            "id": "ALM-M2-FAULT",
            "severity": "CRITICAL",
            "equipment_id": "M2",
            "message": f"M2 Assembly unplanned fault active ({f_start:.0f}-{f_end:.0f} min); active job progress preserved.",
            "sim_min": round(t, 2),
        })
    if len(fifo_queue) >= 6:
        alarms.append({
            "id": "ALM-BUF1-HIGH",
            "severity": "WARNING",
            "equipment_id": "BUF1",
            "message": f"FIFO buffer backlog elevated ({len(fifo_queue)} jobs waiting for M2 bottleneck).",
            "sim_min": round(t, 2),
        })
    for w in workers_now:
        if w["review_flag"]:
            alarms.append({
                "id": f"ALM-WRK-{w['id']}",
                "severity": "WARNING",
                "equipment_id": w["station"],
                "message": f"{w['name']} utilization {w['utilization_pct']:.1f}% exceeds 85% planning review threshold.",
                "sim_min": round(t, 2),
            })

    return {
        "sim_min": round(t, 3),
        "horizon_min": H,
        "orders_released": len(released),
        "orders_total_shift": len(jobs),
        "completed": len(completed),
        "unfinished": len(released) - len(completed),
        "wip_current": len(active_jobs),
        "fifo_backlog": len(fifo_queue),
        "throughput_per_hour": round(throughput_now, 3),
        "mean_waiting_min": round(mean_wait_now, 2),
        "mean_wip": round(mean_wip_now, 2),
        "m2_downtime_min": round(m2_downtime_so_far, 2),
        "m2_faulted": m2_faulted,
        "equipment": equipment,
        "workers": workers_now,
        "workpieces": workpieces,
        "alarms": alarms,
        "conservation_ok": len(released) == (len(completed) + len(active_jobs)),
    }


def run_stochastic_policy_trial(
    policy: str,
    seed: int,
    horizon_min: float = 480.0,
    arrival_interval_min: float = 5.5,
) -> dict[str, Any]:
    """Paired-seed stochastic trial for R3 policy comparison.

    Policies:
    - FIFO: First-in-first-out with reactive M2 repair (60 min unplanned downtime on breakdown).
    - SPT_PM: Shortest Processing Time ordering at M2 + scheduled short preventive maintenance (18 min)
      that reduces unplanned breakdown probability from 0.70 to 0.15 on the exact same job arrival stream.
    """
    if policy not in {"FIFO", "SPT_PM"}:
        raise ValueError(f"Unknown policy {policy!r}")
    if not math.isfinite(horizon_min) or not 0 < horizon_min <= 200_000:
        raise ValueError("Stochastic horizon must be finite and between 0 and 200,000 minutes")
    if not math.isfinite(arrival_interval_min) or arrival_interval_min <= 0:
        raise ValueError("Arrival interval must be positive and finite")
    rng = random.Random(seed)
    # Generate identical exogenous job stream for a given seed
    arrivals: list[tuple[float, float, float]] = []
    t = 0.0
    while t < horizon_min - 1e-9:
        m1_dur = max(2.5, rng.gauss(4.0, 0.45))
        m2_dur = max(3.5, rng.gauss(6.0, 0.95))
        arrivals.append((t, m1_dur, m2_dur))
        t += max(2.0, rng.expovariate(1.0 / arrival_interval_min))

    # Shared exogenous failure draw (same seed -> identical failure propensity)
    failure_draw = rng.random()
    failure_onset = rng.uniform(110.0, 220.0)

    # M1 FIFO processing
    m1_free = 0.0
    ready_for_m2: list[dict[str, Any]] = []
    for idx, (arr, m1_d, m2_d) in enumerate(arrivals, start=1):
        m1_s = max(arr, m1_free)
        m1_e = m1_s + m1_d
        m1_free = m1_e
        ready_for_m2.append({
            "id": idx, "arr": arr, "m1_wait": m1_s - arr, "m1_end": m1_e, "m2_dur": m2_d
        })

    # Determine M2 downtime windows by policy
    downtime_windows: list[tuple[float, float]] = []
    if policy == "FIFO":
        if failure_draw < 0.70:
            downtime_windows.append((failure_onset, failure_onset + 60.0))
    elif policy == "SPT_PM":
        # Short planned preventive inspection [100, 118) reduces unplanned breakdown chance
        downtime_windows.append((100.0, 118.0))
        if failure_draw < 0.15:
            downtime_windows.append((failure_onset + 40.0, failure_onset + 80.0))
    else:
        raise ValueError(f"Unsupported policy '{policy}'. Use 'FIFO' or 'SPT_PM'.")

    downtime_windows.sort()
    total_downtime = sum(
        max(0.0, min(e, horizon_min) - max(s, 0.0)) for s, e in downtime_windows
    )

    # Event-driven M2 scheduling (FIFO vs SPT on available queue)
    pending = sorted(ready_for_m2, key=lambda x: x["m1_end"])
    m2_free = 0.0
    completed = 0
    waits: list[float] = []
    remaining = list(pending)

    while remaining:
        # Find jobs already waiting at m2_free
        avail = [j for j in remaining if j["m1_end"] <= m2_free + 1e-9]
        if not avail:
            m2_free = remaining[0]["m1_end"]
            avail = [remaining[0]]
        if policy == "SPT_PM":
            chosen = min(avail, key=lambda x: (x["m2_dur"], x["m1_end"]))
        else:
            chosen = avail[0]
        remaining.remove(chosen)

        start = max(chosen["m1_end"], m2_free)
        for ds, de in downtime_windows:
            if ds <= start < de:
                start = de
        rem = chosen["m2_dur"]
        cur = start
        for ds, de in downtime_windows:
            if cur < ds < cur + rem:
                rem -= (ds - cur)
                cur = de
        end = cur + rem
        m2_free = end
        if end <= horizon_min + 1e-9:
            completed += 1
            waits.append(chosen["m1_wait"] + (start - chosen["m1_end"]))

    return {
        "policy": policy,
        "seed": seed,
        "orders": len(arrivals),
        "completed": completed,
        "unfinished": len(arrivals) - completed,
        "throughput_per_hour": round(completed / (horizon_min / 60.0), 3),
        "mean_waiting_min": round(sum(waits) / len(waits), 2) if waits else 0.0,
        "m2_downtime_min": round(total_downtime, 2),
    }
