"""A6: stable, JSON-ready interface to the KPI calculator for the backend and the dashboard.

Call kpi_report(events, horizon_min, run_id) and put the result straight into an API response.
The layout below is the contract. Change it only together with Raed, and raise SCHEMA_VERSION.
"""
from kpis import compute_kpis

SCHEMA_VERSION = "1.0"


def _r(value, digits=2):
    return None if value is None else round(value, digits)


def kpi_report(events, horizon_min, run_id=None):
    k = compute_kpis(events, horizon_min)
    machines = sorted(k["busy_min"])
    return {
        "schema_version": SCHEMA_VERSION,
        "run_id": run_id,
        "horizon_min": horizon_min,
        "summary": {
            "orders": k["orders"],
            "completed": k["completed"],
            "unfinished": k["unfinished"],
            "throughput_per_hour": _r(k["throughput_per_hour"], 3),
            "mean_cycle_min": _r(k["mean_cycle_min"]),
            "mean_wait_min": _r(k["mean_wait_min"]),
            "mean_wip": _r(k["mean_wip"]),
        },
        "machines": {
            m: {
                "busy_min": _r(k["busy_min"][m]),
                "utilization_percent": _r(k["utilization_percent"][m]),
                "utilization_of_available_percent": _r(k["utilization_of_available_percent"][m]),
                "downtime_min": _r(k["downtime_min"].get(m, 0)),
            }
            for m in machines
        },
        "workers": {
            m: {
                "busy_min": _r(w["busy_min"]),
                "utilization_percent": _r(w["utilization_percent"]),
                "review_required": w["review_required"],
            }
            for m, w in k["worker_summary"].items()
        },
        "jobs": k["job_summary"],
    }
