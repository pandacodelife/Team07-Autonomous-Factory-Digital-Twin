"""A3: two explainable job-ordering rules for the two-machine line, plus a feasibility check.

A job goes through M1 and then M2. Whenever M1 is free, the rule picks which waiting
job starts next. M2 then works on jobs in the order they leave M1.

FIFO: first in, first out. Pick the job that arrived first (ties: smaller job id).
SPT:  shortest processing time. Pick the waiting job with the shortest M1 time
      (ties: earlier arrival, then smaller job id).

Unavailable periods: there is one operator per machine, so a period when a machine is
broken, in planned maintenance or has no operator is one "unavailable" period.
An operation is never split. If it would run into an unavailable period it waits
until the period is over. An operation may end exactly when a period starts.
"""


def fifo_key(job):
    return (job["arrival"], job["id"])


def spt_key(job):
    return (job["m1"], job["arrival"], job["id"])


POLICIES = {"FIFO": fifo_key, "SPT": spt_key}


def earliest_start(windows, start, duration):
    """Earliest time >= start where an operation of this length touches no unavailable period."""
    moved = True
    while moved:
        moved = False
        for w_start, w_end in sorted(windows):
            if w_end <= w_start:
                continue  # an empty period blocks nothing
            if start < w_end and start + duration > w_start:
                start = w_end
                moved = True
    return start


def schedule(jobs, policy, unavailable=None):
    """Return a list of operations {job, machine, start, end} for the chosen policy.

    unavailable: optional {"M1": [(start, end), ...], "M2": [...]} periods with no work.
    """
    unavailable = unavailable or {}
    key = POLICIES[policy]
    waiting = sorted(jobs, key=lambda j: j["arrival"])
    by_id = {j["id"]: j for j in jobs}
    operations, order = [], []
    m1_free = 0
    pending = list(waiting)
    while pending:
        ready = [j for j in pending if j["arrival"] <= m1_free]
        if not ready:                       # M1 idle until the next job arrives
            m1_free = min(j["arrival"] for j in pending)
            continue
        job = min(ready, key=key)
        start = earliest_start(unavailable.get("M1", []), m1_free, job["m1"])
        if start > m1_free:                 # blocked by an unavailable period:
            m1_free = start                 # choose again when M1 can really start
            continue
        pending.remove(job)
        end = start + job["m1"]
        operations.append({"job": job["id"], "machine": "M1", "start": start, "end": end})
        order.append((job["id"], end))
        m1_free = end
    m2_free = 0
    for job_id, m1_end in order:
        start = earliest_start(unavailable.get("M2", []), max(m1_end, m2_free), by_id[job_id]["m2"])
        end = start + by_id[job_id]["m2"]
        operations.append({"job": job_id, "machine": "M2", "start": start, "end": end})
        m2_free = end
    return operations


def check_feasible(operations, jobs, unavailable=None):
    """Return a list of rule violations. An empty list means the schedule is feasible.

    Bad input (unknown job, missing field, end before start) is reported as a violation,
    it does not crash.
    """
    unavailable = unavailable or {}
    problems = []
    by_id = {j["id"]: j for j in jobs}
    for o in operations:
        missing = [f for f in ("job", "machine", "start", "end") if f not in o]
        if missing:
            problems.append(f"operation {o} is missing {', '.join(missing)}")
        elif o["job"] not in by_id:
            problems.append(f"{o['job']} on {o['machine']} is not one of the jobs")
        elif o["machine"] not in ("M1", "M2"):
            problems.append(f"{o['job']} is on an unknown machine {o['machine']}")
        elif o["end"] < o["start"]:
            problems.append(f"{o['job']} on {o['machine']} ends before it starts")
    if problems:
        return problems
    for machine in ("M1", "M2"):
        ops = sorted((o for o in operations if o["machine"] == machine), key=lambda o: o["start"])
        for first, second in zip(ops, ops[1:]):
            if second["start"] < first["end"]:
                problems.append(f"{machine}: {first['job']} and {second['job']} overlap")
    for o in operations:
        for w_start, w_end in unavailable.get(o["machine"], []):
            if w_end > w_start and o["start"] < w_end and o["end"] > w_start:
                problems.append(
                    f"{o['job']} on {o['machine']} runs during the unavailable period {w_start}-{w_end}"
                )
    for job in jobs:
        m1 = next((o for o in operations if o["job"] == job["id"] and o["machine"] == "M1"), None)
        m2 = next((o for o in operations if o["job"] == job["id"] and o["machine"] == "M2"), None)
        if m1 is None or m2 is None:
            problems.append(f"{job['id']} is missing its M1 or M2 operation")
            continue
        if m1["start"] < job["arrival"]:
            problems.append(f"{job['id']} starts before it arrives")
        if m2["start"] < m1["end"]:
            problems.append(f"{job['id']} starts on M2 before it finished on M1")
        if m1["end"] - m1["start"] != by_id[job["id"]]["m1"] or m2["end"] - m2["start"] != by_id[job["id"]]["m2"]:
            problems.append(f"{job['id']} has the wrong processing time")
    return problems


def completion_times(operations):
    return {o["job"]: o["end"] for o in operations if o["machine"] == "M2"}


def mean_completion(operations):
    times = completion_times(operations)
    if not times:
        return None  # nothing was scheduled, so there is no mean
    return sum(times.values()) / len(times)


def with_maintenance(unavailable, machine, start, duration):
    """Return a copy of the unavailable periods with one planned maintenance window added."""
    updated = {m: list(w) for m, w in (unavailable or {}).items()}
    updated.setdefault(machine, []).append((start, start + duration))
    return updated


def maintenance_cost(jobs, policy, machine, start, duration, unavailable=None):
    """Extra mean completion time (minutes) that one planned maintenance window causes."""
    base = mean_completion(schedule(jobs, policy, unavailable))
    with_it = mean_completion(schedule(jobs, policy, with_maintenance(unavailable, machine, start, duration)))
    if base is None or with_it is None:
        return None
    return with_it - base