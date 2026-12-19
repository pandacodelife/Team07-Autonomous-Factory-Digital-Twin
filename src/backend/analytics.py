"""Operational intelligence, bottleneck diagnostics, and R3 paired-seed policy comparison."""
from __future__ import annotations

import statistics
from typing import Any

from .reference_engine import run_reference_scenario, run_stochastic_policy_trial


def run_all_reference_scenarios(seed: int = 42) -> dict[str, Any]:
    """Run all three mandatory R1 academic scenarios and compare against Assignment 2 reference table."""
    results = {}
    for sid in ("normal", "high_demand", "machine_fault"):
        res = run_reference_scenario(sid, seed=seed)
        exp = res["expected_reference"]
        k = res["kpis"]
        checks = {
            "orders_match": k["orders"] == exp["orders"],
            "completed_match": k["completed"] == exp["completed"],
            "unfinished_match": k["unfinished"] == exp["unfinished"],
            "throughput_match": abs(k["throughput_per_hour"] - exp["throughput_per_hour"]) <= 0.005,
            "mean_waiting_match": abs(k["mean_waiting_min"] - exp["mean_waiting_min"]) <= 0.05,
            "mean_wip_match": abs(k["mean_wip"] - exp["mean_wip"]) <= 0.05,
            "downtime_match": abs(k["m2_downtime_min"] - exp["m2_downtime_min"]) <= 0.01,
        }
        results[sid] = {
            "scenario_id": sid,
            "scenario_name": res["scenario_name"],
            "kpis": k,
            "expected_reference": exp,
            "workers": res["workers"],
            "all_reference_checks_pass": all(checks.values()),
            "checks": checks,
        }
    return {"mode": "REFERENCE", "seed": seed, "scenarios": results}


def run_repeatability_check(scenario_id: str = "normal", seed: int = 42, runs: int = 3) -> dict[str, Any]:
    """R2 repeatability verification: 3 identical runs with same settings and seed."""
    outputs = [run_reference_scenario(scenario_id, seed=seed)["kpis"] for _ in range(runs)]
    identical = all(o == outputs[0] for o in outputs[1:])
    return {
        "requirement": "R2",
        "scenario_id": scenario_id,
        "seed": seed,
        "runs": runs,
        "identical": identical,
        "kpis_per_run": outputs,
    }


def run_paired_policy_comparison(
    seeds: list[int] | None = None,
    horizon_min: float = 480.0,
    arrival_interval_min: float = 5.5,
) -> dict[str, Any]:
    """R3 paired policy comparison across >= 10 shared seeds: FIFO (reactive) vs SPT_PM (SPT + Preventive Maintenance)."""
    seed_list = list(seeds) if seeds is not None else list(range(101, 111))  # 10 shared seeds
    if len(seed_list) < 10 or len(set(seed_list)) != len(seed_list):
        raise ValueError("R3 requires at least 10 distinct shared seeds per policy.")

    fifo_runs = [run_stochastic_policy_trial("FIFO", s, horizon_min, arrival_interval_min) for s in seed_list]
    spt_runs = [run_stochastic_policy_trial("SPT_PM", s, horizon_min, arrival_interval_min) for s in seed_list]

    def _summarize(runs: list[dict[str, Any]]) -> dict[str, Any]:
        comp = [r["completed"] for r in runs]
        tput = [r["throughput_per_hour"] for r in runs]
        wait = [r["mean_waiting_min"] for r in runs]
        down = [r["m2_downtime_min"] for r in runs]
        return {
            "completed_mean": round(statistics.mean(comp), 2),
            "completed_std": round(statistics.stdev(comp), 2),
            "throughput_mean": round(statistics.mean(tput), 3),
            "throughput_std": round(statistics.stdev(tput), 3),
            "waiting_mean_min": round(statistics.mean(wait), 2),
            "waiting_std_min": round(statistics.stdev(wait), 2),
            "downtime_mean_min": round(statistics.mean(down), 2),
            "downtime_std_min": round(statistics.stdev(down), 2),
        }

    paired_diffs = []
    for f, p in zip(fifo_runs, spt_runs):
        paired_diffs.append({
            "seed": f["seed"],
            "orders": f["orders"],
            "fifo_completed": f["completed"],
            "spt_pm_completed": p["completed"],
            "delta_completed": p["completed"] - f["completed"],
            "fifo_downtime_min": f["m2_downtime_min"],
            "spt_pm_downtime_min": p["m2_downtime_min"],
            "delta_downtime_min": round(p["m2_downtime_min"] - f["m2_downtime_min"], 2),
            "fifo_wait_min": f["mean_waiting_min"],
            "spt_pm_wait_min": p["mean_waiting_min"],
            "delta_wait_min": round(p["mean_waiting_min"] - f["mean_waiting_min"], 2),
        })

    delta_comp = [d["delta_completed"] for d in paired_diffs]
    delta_down = [d["delta_downtime_min"] for d in paired_diffs]
    delta_wait = [d["delta_wait_min"] for d in paired_diffs]

    return {
        "requirement": "R3",
        "seed_count": len(seed_list),
        "seeds": seed_list,
        "horizon_min": horizon_min,
        "arrival_interval_min": arrival_interval_min,
        "policies": {
            "FIFO": {"label": "FIFO + Reactive Repair", "summary": _summarize(fifo_runs)},
            "SPT_PM": {"label": "SPT + Scheduled Preventive Maintenance", "summary": _summarize(spt_runs)},
        },
        "paired_delta_spt_pm_minus_fifo": {
            "completed_mean_delta": round(statistics.mean(delta_comp), 2),
            "completed_std_delta": round(statistics.stdev(delta_comp), 2),
            "downtime_mean_delta_min": round(statistics.mean(delta_down), 2),
            "downtime_std_delta_min": round(statistics.stdev(delta_down), 2),
            "waiting_mean_delta_min": round(statistics.mean(delta_wait), 2),
            "spt_pm_wins_completed": sum(1 for x in delta_comp if x > 0),
        },
        "paired_runs": paired_diffs,
        "assumptions": (
            "Paired exogenous exponential arrivals (mean 5.5 min) and Gaussian processing times "
            "(M1~N(4.0,0.45), M2~N(6.0,0.95)). Reactive M2 fault probability 0.70 (60 min repair) "
            "vs scheduled 18 min preventive window reducing unplanned breakdown probability to 0.15."
        ),
    }


def generate_operational_recommendations(snapshot: dict[str, Any], scenario_id: str) -> list[dict[str, Any]]:
    """Deterministic, interpretable decision rules grounded strictly in current snapshot metrics."""
    recs: list[dict[str, Any]] = []
    eq = snapshot.get("equipment", {})
    m1 = eq.get("M1", {})
    m2 = eq.get("M2", {})
    buf = eq.get("BUF1", {})
    workers = snapshot.get("workers", [])

    # Bottleneck identification
    recs.append({
        "id": "REC-BOTTLENECK",
        "priority": "INFO",
        "title": "Primary capacity constraint: M2 Assembly (10 jobs/h vs M1 15 jobs/h)",
        "rationale": (
            f"M2 nominal cycle (6.0 min) limits line throughput to 10.0 jobs/h. "
            f"Current FIFO backlog ahead of M2: {buf.get('queue_occupancy', 0)} jobs."
        ),
        "traceable_inputs": {"m1_nom_min": 4.0, "m2_nom_min": 6.0, "fifo_backlog": buf.get("queue_occupancy", 0)},
    })

    if m2.get("state") == "FAULTED":
        recs.append({
            "id": "REC-M2-FAULT",
            "priority": "CRITICAL",
            "title": "M2 Assembly fault active — hold upstream release & preserve in-process work",
            "rationale": (
                f"M2 downtime has reached {m2.get('downtime_min', 0):.1f} min. "
                "Active job progress is preserved; clear fault before issuing resume."
            ),
            "traceable_inputs": {"m2_state": m2.get("state"), "m2_downtime_min": m2.get("downtime_min", 0)},
        })

    if buf.get("queue_occupancy", 0) >= 6:
        recs.append({
            "id": "REC-BACKLOG",
            "priority": "WARNING",
            "title": "FIFO accumulation exceeds 6-zone physical buffer threshold",
            "rationale": (
                f"Queue occupancy is {buf.get('queue_occupancy', 0)} jobs (scenario: {scenario_id}). "
                "Throttle order release or evaluate SPT + preventive maintenance policy."
            ),
            "traceable_inputs": {"queue_occupancy": buf.get("queue_occupancy", 0), "scenario_id": scenario_id},
        })

    for w in workers:
        if w.get("review_flag"):
            recs.append({
                "id": f"REC-WORKER-{w['id']}",
                "priority": "WARNING",
                "title": f"Review workload allocation for {w['name']} ({w['utilization_pct']:.1f}%)",
                "rationale": (
                    f"Measured utilization ({w['busy_min']:.1f}/{w['available_min']:.1f} min = {w['utilization_pct']:.1f}%) "
                    "exceeds the 85.0% planning review threshold (R6)."
                ),
                "traceable_inputs": {
                    "worker_id": w["id"],
                    "busy_min": w["busy_min"],
                    "available_min": w["available_min"],
                    "utilization_pct": w["utilization_pct"],
                },
            })

    return recs
