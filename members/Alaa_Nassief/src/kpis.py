"""Independent KPI calculator: reads a list of simulation events, returns the KPIs.

Every formula follows the KPI cards in notes_A1.md. Times are in minutes.
Events after the end of the shift are ignored. Events in an impossible order raise ValueError.
"""

WORKER_REVIEW_THRESHOLD_PERCENT = 85.0  # review flag when utilization is strictly above this
QC_MIN_PER_COMPLETED_JOB = 2.0  # E3: the QC and handling worker (W3) spends 2 min per completed job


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
        if t < 0:
            raise ValueError(f"{kind} has a negative time ({t})")
        if t > horizon_min:
            continue  # the shift is over: later events are not part of this run
        if kind == "job_arrived":
            arrived[job] = t  # a job arriving exactly at the check time counts, like in the team engine
        elif kind == "job_completed":
            completed[job] = t
        elif kind == "queue_entered":
            queued_at[(job, machine)] = t
        elif kind == "operation_started":
            if (job, machine) not in queued_at:
                raise ValueError(f"{job} started on {machine} at minute {t} without entering its queue")
            wait_by_job[job] = wait_by_job.get(job, 0) + t - queued_at[(job, machine)]
            busy_since[machine] = t
        elif kind in ("operation_finished", "operation_paused"):
            if machine not in busy_since:
                raise ValueError(f"{kind} on {machine} at minute {t} but no operation was running")
            busy[machine] = busy.get(machine, 0) + t - busy_since.pop(machine)
        elif kind == "operation_resumed":
            busy_since[machine] = t
        elif kind == "fault_started":
            fault_since[machine] = t
        elif kind == "fault_ended":
            if machine not in fault_since:
                raise ValueError(f"fault_ended on {machine} at minute {t} but no fault was active")
            downtime[machine] = downtime.get(machine, 0) + t - fault_since.pop(machine)

    # Anything still open at the end of the shift counts until the end.
    for machine, start in busy_since.items():
        busy[machine] = busy.get(machine, 0) + horizon_min - start
    for machine, start in fault_since.items():
        downtime[machine] = downtime.get(machine, 0) + horizon_min - start
    for machine in downtime:
        busy.setdefault(machine, 0)  # a machine that only had a fault still gets a row
        
    for job, finish in completed.items():
        if job in arrived and finish < arrived[job]:
            raise ValueError(f"{job} completed at minute {finish} before it arrived at minute {arrived[job]}")
    done = [job for job in completed if job in arrived]
    wip_minutes = sum(completed.get(job, horizon_min) - start for job, start in arrived.items())
    utilization = {m: v * 100 / horizon_min for m, v in busy.items()}

    # One row per job. Unfinished jobs have no finish time and no cycle time.
    job_summary = {}
    for job, arrival in arrived.items():
        finish = completed.get(job)
        job_summary[job] = {
            "arrival_min": arrival,
            "finish_min": finish,
            "cycle_min": None if finish is None else finish - arrival,
            "wait_min": wait_by_job.get(job, 0),
            "status": "completed" if finish is not None else "unfinished",
        }

    # One operator per machine (assumption in notes_A1.md). Review flag is strictly above 85%.
    worker_summary = {
        m: {
            "busy_min": busy[m],
            "utilization_percent": utilization[m],
            "review_required": utilization[m] > WORKER_REVIEW_THRESHOLD_PERCENT,
        }
        for m in busy
    }

    return {
        "orders": len(arrived),
        "completed": len(done),
        "unfinished": len(arrived) - len(done),
        "throughput_per_hour": len(done) * 60 / horizon_min,
        "mean_cycle_min": _mean([completed[j] - arrived[j] for j in done]),
        "mean_wait_min": _mean([wait_by_job.get(j, 0) for j in done]),
        "mean_wip": wip_minutes / horizon_min,
        "busy_min": busy,
        "utilization_percent": utilization,
        "utilization_of_available_percent": {
            m: (v / (horizon_min - downtime.get(m, 0)) * 100
                if horizon_min > downtime.get(m, 0) else None)
            for m, v in busy.items()
        },
        "downtime_min": downtime,
        "job_summary": job_summary,
        "worker_summary": worker_summary,
        # W3 (QC and handling), defined in E3: 2 min per completed job, over the whole shift.
        "qc_worker": {
            "busy_min": len(done) * QC_MIN_PER_COMPLETED_JOB,
            "utilization_percent": len(done) * QC_MIN_PER_COMPLETED_JOB * 100 / horizon_min,
            "review_required": len(done) * QC_MIN_PER_COMPLETED_JOB * 100 / horizon_min
            > WORKER_REVIEW_THRESHOLD_PERCENT,
        },
    }