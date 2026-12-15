"""Independent KPI calculator: reads a list of simulation events, returns the KPIs.

Every formula follows the KPI cards in notes_A1.md. Times are in minutes.
"""


def _mean(values):
    return sum(values) / len(values) if values else None


def compute_kpis(events, horizon_min):
    """events: list of dicts with time_min, event_type, job_id, resource_id."""
    if horizon_min <= 0:
        raise ValueError("horizon_min must be greater than 0")
    arrived, completed = {}, {}
    queued_at = {}          # (job, machine) -> minute the job joined the queue
    wait_by_job = {}        # job -> total minutes waited in queues
    busy_since = {}         # machine -> minute its current working period began
    busy = {}               # machine -> total busy minutes
    fault_since = {}        # machine -> minute its current fault began
    downtime = {}           # machine -> total broken minutes

    for e in sorted(events, key=lambda e: (e["time_min"], e.get("sequence", 0))):
        t, kind = e["time_min"], e["event_type"]
        job, machine = e["job_id"], e["resource_id"]
        if kind == "job_arrived":
            arrived[job] = t
        elif kind == "job_completed":
            completed[job] = t
        elif kind == "queue_entered":
            queued_at[(job, machine)] = t
        elif kind == "operation_started":
            wait_by_job[job] = wait_by_job.get(job, 0) + t - queued_at[(job, machine)]
            busy_since[machine] = t
        elif kind in ("operation_finished", "operation_paused"):
            busy[machine] = busy.get(machine, 0) + t - busy_since.pop(machine)
        elif kind == "operation_resumed":
            busy_since[machine] = t
        elif kind == "fault_started":
            fault_since[machine] = t
        elif kind == "fault_ended":
            downtime[machine] = downtime.get(machine, 0) + t - fault_since.pop(machine)

    # Anything still open at the end of the shift counts until the end.
    for machine, start in busy_since.items():
        busy[machine] = busy.get(machine, 0) + horizon_min - start
    for machine, start in fault_since.items():
        downtime[machine] = downtime.get(machine, 0) + horizon_min - start

    done = [job for job in completed if job in arrived]
    wip_minutes = sum(completed.get(job, horizon_min) - start for job, start in arrived.items())
    return {
        "orders": len(arrived),
        "completed": len(done),
        "unfinished": len(arrived) - len(done),
        "throughput_per_hour": len(done) * 60 / horizon_min,
        "mean_cycle_min": _mean([completed[j] - arrived[j] for j in done]),
        "mean_wait_min": _mean([wait_by_job.get(j, 0) for j in done]),
        "mean_wip": wip_minutes / horizon_min,
        "busy_min": busy,
        "utilization_percent": {m: v / horizon_min * 100 for m, v in busy.items()},
        "utilization_of_available_percent": {
            m: (v / (horizon_min - downtime.get(m, 0)) * 100
                if horizon_min > downtime.get(m, 0) else None)
            for m, v in busy.items()
        },
        "downtime_min": downtime,
    }
