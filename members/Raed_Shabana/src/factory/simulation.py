"""FIFO reference-line simulator; chronological events and provisional summaries."""
from uuid import uuid4
from random import Random
from .scenarios import Scenario
from .workers import worker_usage


def run_simulation(scenario: Scenario):
    horizon = scenario.horizon_min
    fault_start, fault_end = scenario.fault_start_min, scenario.fault_end_min
    run_id = str(uuid4())
    pending = []
    jobs = []
    free = {"M1": 0, "M2": 0}
    intervals = {"M1": [], "M2": []}

    def emit(time, kind, job=None, machine=None):
        if time <= horizon:
            pending.append((time, kind, job, machine))

    if fault_start is not None:
        emit(fault_start, "fault_started", machine="M2")
        emit(fault_end, "fault_ended", machine="M2")

    rng = Random(scenario.seed)
    releases = (base + rng.randint(0, scenario.arrival_jitter_min)
                for base in range(0, horizon, scenario.arrival_interval_min))
    for index, release in enumerate((t for t in releases if t < horizon), 1):
        job = f"J{index:04d}"
        emit(release, "job_arrived", job)
        ready = release
        operations = []
        for machine, duration in (("M1", scenario.m1_min), ("M2", scenario.m2_min)):
            emit(ready, "queue_entered", job, machine)
            start = max(ready, free[machine])
            if machine == "M2" and fault_start is not None and fault_start <= start < fault_end:
                start = fault_end
            end = start + duration
            segments = [(start, end)]
            if machine == "M2" and fault_start is not None and start < fault_start < end:
                end += fault_end - fault_start
                segments = [(start, fault_start), (fault_end, end)]
                emit(fault_start, "operation_paused", job, machine)
                emit(fault_end, "operation_resumed", job, machine)
            emit(start, "operation_started", job, machine)
            emit(end, "operation_finished", job, machine)
            intervals[machine].extend((a, b, job) for a, b in segments)
            operations.append({"machine_id": machine, "ready_min": ready,
                               "start_min": start, "end_min": end})
            ready = free[machine] = end
        emit(ready, "job_completed", job)
        jobs.append({"job_id": job, "release_min": release, "completion_min": ready,
                     "operations": operations})

    # At equal times, finishes precede transfers, faults precede new starts.
    priority = {"operation_finished": 0, "job_completed": 1, "operation_paused": 2,
                "fault_started": 3, "fault_ended": 4, "job_arrived": 5,
                "queue_entered": 6, "operation_resumed": 7, "operation_started": 8}
    pending.sort(key=lambda item: (item[0], priority[item[1]]))
    events = [{"run_id": run_id, "event_id": f"{run_id}:{i}", "time_min": time,
               "sequence": i, "event_type": kind, "job_id": job,
               "resource_id": machine, "state_version": i}
              for i, (time, kind, job, machine) in enumerate(pending, 1)]
    completed = [j for j in jobs if j["completion_min"] <= horizon]
    unfinished = len(jobs) - len(completed)
    wip_area = sum(min(j["completion_min"], horizon) - j["release_min"] for j in jobs)
    waits = [sum(o["start_min"] - o["ready_min"] for o in j["operations"]) for j in completed]
    machines = []
    for machine in free:
        active = next((job for a, b, job in intervals[machine] if a <= horizon < b), None)
        # A paused operation remains assigned even when processing is suspended.
        paused = next((j["job_id"] for j in jobs for o in j["operations"]
                       if o["machine_id"] == machine and o["start_min"] <= horizon < o["end_min"]), None)
        faulted = (machine == "M2" and fault_start is not None and fault_start <= horizon < fault_end)
        busy = sum(max(0, min(b, horizon) - a) for a, b, _ in intervals[machine])
        queued = sum(o["ready_min"] <= horizon < o["start_min"] for j in jobs
                     for o in j["operations"] if o["machine_id"] == machine)
        machines.append({"machine_id": machine, "status": "fault" if faulted else "busy" if active else "idle",
                         "job_id": active or paused, "queue_size": queued, "busy_min": busy,
                         "downtime_min": (fault_end - fault_start) if machine == "M2" and fault_start is not None else 0})
    summary = {"orders": len(jobs), "completed": len(completed), "unfinished": unfinished,
               "throughput_per_hour": len(completed) * 60 / horizon,
               "mean_wait_min": sum(waits) / len(waits) if waits else None,
               "mean_wip": wip_area / horizon}
    return {"run_id": run_id, "scenario": scenario.to_dict(), "status": "completed",
            "summary": summary, "events": events,
            "state": {"run_id": run_id, "time_min": horizon, "state_version": len(events),
                      "machines": machines, "workers": worker_usage(machines, horizon) if scenario.dedicated_workers else []}}
