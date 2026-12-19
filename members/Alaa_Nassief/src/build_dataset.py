"""Builds src/dataset.json from the calculator, the policies and the team engine.

Run from the project folder (see the command in LOG.md). It stops with an error if a number
disagrees with the hand calculation or with the reference engine, so the file cannot drift.
"""
import json
import statistics
from pathlib import Path

from kpis import compute_kpis
from policies import schedule, mean_completion, maintenance_cost, completion_times
from backend.reference_engine import run_reference_scenario, run_stochastic_policy_trial
from factory.scenarios import SCENARIOS
from factory.simulation import run_simulation

CASE20 = """0 job_arrived J0001
0 queue_entered J0001 M1
0 operation_started J0001 M1
4 operation_finished J0001 M1
4 queue_entered J0001 M2
4 operation_started J0001 M2
6 job_arrived J0002
6 queue_entered J0002 M1
6 operation_started J0002 M1
10 operation_finished J0001 M2
10 operation_finished J0002 M1
10 job_completed J0001
10 queue_entered J0002 M2
10 operation_started J0002 M2
12 job_arrived J0003
12 queue_entered J0003 M1
12 operation_started J0003 M1
16 operation_finished J0002 M2
16 operation_finished J0003 M1
16 job_completed J0002
16 queue_entered J0003 M2
16 operation_started J0003 M2
18 job_arrived J0004
18 queue_entered J0004 M1
18 operation_started J0004 M1"""
FAULT = """0 job_arrived J1
0 queue_entered J1 M1
0 operation_started J1 M1
2 job_arrived J2
2 queue_entered J2 M1
4 operation_finished J1 M1
4 queue_entered J1 M2
4 operation_started J1 M2
4 operation_started J2 M1
8 fault_started - M2
8 operation_paused J1 M2
8 operation_finished J2 M1
8 queue_entered J2 M2
12 fault_ended - M2
12 operation_resumed J1 M2
14 operation_finished J1 M2
14 job_completed J1
14 operation_started J2 M2
20 operation_finished J2 M2
20 job_completed J2"""

def parse(text):
    out = []
    for n, line in enumerate(text.splitlines()):
        p = line.split()
        out.append({"time_min": int(p[0]), "sequence": n, "event_type": p[1],
                    "job_id": None if p[2] == "-" else p[2], "resource_id": p[3] if len(p) > 3 else None})
    return out

def r(v, d=2):
    return None if v is None else round(v, d)

def kpi_rows(run_id, k, source):
    rows = []
    def add(metric, value, unit, scope, definition):
        rows.append({"run_id": run_id, "metric": metric, "value": value, "unit": unit, "scope": scope,
                     "definition_id": definition})
    for m in ("orders", "completed", "unfinished"):
        add(m, k[m], "jobs", "case", "job_counts")
    add("throughput_per_hour", r(k["throughput_per_hour"], 3), "jobs/hour", "case", "throughput")
    add("mean_cycle_min", r(k["mean_cycle_min"]), "minute", "case", "cycle_time")
    add("mean_wait_min", r(k["mean_wait_min"]), "minute", "case", "waiting_time")
    add("mean_wip", r(k["mean_wip"]), "jobs", "case", "wip")
    for mach in sorted(k["busy_min"]):
        sc = f"machine:{mach}"
        add("busy_min", r(k["busy_min"][mach]), "minute", sc, "machine_utilization")
        add("utilization_percent", r(k["utilization_percent"][mach]), "percent", sc, "machine_utilization")
        add("utilization_of_available_percent", r(k["utilization_of_available_percent"][mach]), "percent", sc, "machine_utilization")
        add("downtime_min", r(k["downtime_min"].get(mach, 0)), "minute", sc, "downtime")
        add("worker_review_required", k["utilization_percent"][mach] > 85.0, "flag", f"worker:{mach}", "worker_utilization")
    for row in rows:
        row["source"] = source
    return rows

# ---- reference inputs and hand-checked results
ev20, evF = parse(CASE20), parse(FAULT)
k20, kF = compute_kpis(ev20, 20), compute_kpis(evF, 20)
assert (k20["completed"], k20["unfinished"], k20["throughput_per_hour"], k20["mean_cycle_min"], k20["mean_wait_min"], k20["mean_wip"]) == (2, 2, 6.0, 10.0, 0.0, 1.5)
assert k20["busy_min"] == {"M1": 14, "M2": 16} and k20["downtime_min"] == {}
assert (kF["completed"], kF["throughput_per_hour"], kF["mean_cycle_min"], kF["mean_wait_min"], round(kF["mean_wip"], 6)) == (2, 6.0, 16.0, 4.0, 1.6)
assert kF["busy_min"] == {"M1": 8, "M2": 12} and kF["downtime_min"] == {"M2": 4} and kF["utilization_of_available_percent"]["M2"] == 75.0

reference_inputs = [
    {"input_id": "REF-20MIN", "description": "Hand-calculated 20-minute shift: 4 jobs, no queue, no fault. M1 takes 4 minutes, M2 takes 6 minutes.",
     "horizon_min": 20, "source": "notes_A1.md and tests/test_kpis.py (reviewed by Eymen)", "events": ev20},
    {"input_id": "REF-FAULT-20MIN", "description": "Hand-calculated 20-minute shift with a queue and a fault: J2 waits at both machines, M2 is broken from minute 8 to 12, J2 finishes exactly at minute 20.",
     "horizon_min": 20, "source": "tests/test_kpis.py (hand calculated by me)", "events": evF},
]
for sid in ("normal", "high_demand", "machine_fault"):
    sc = SCENARIOS[sid]
    cfg = run_reference_scenario(sid)["parameters"]
    reference_inputs.append({"input_id": f"SCEN-{sid}", "description": f"480-minute scenario '{sid}' (parameters only; events come from Raed's simulation).",
        "horizon_min": 480, "arrival_interval_min": cfg["arrival_interval_min"], "m1_min": cfg["m1_proc_min"], "m2_min": cfg["m2_proc_min"],
        "fault_start_min": cfg["fault_start_min"], "fault_end_min": cfg["fault_end_min"],
        "source": "Raed's dataset / backend.reference_engine scenarios"})

kpi_results = kpi_rows("REF-20MIN", k20, "calculator on the hand-made events; equals the hand calculation")
kpi_results += kpi_rows("REF-FAULT-20MIN", kF, "calculator on the hand-made events; equals the hand calculation")
for sid in ("normal", "high_demand", "machine_fault"):
    ev = run_simulation(SCENARIOS[sid])["events"]
    k = compute_kpis(ev, 480)
    shown = run_reference_scenario(sid)["kpis"]
    assert k["completed"] == shown["completed"] and abs(k["mean_wait_min"] - shown["mean_waiting_min"]) < 0.01
    assert abs(k["utilization_percent"]["M2"] - shown["m2_utilization_pct"]) < 0.01
    kpi_results += kpi_rows(f"SCEN-{sid}", k, "my calculator on Raed's simulation events; equals the reference engine numbers")

# ---- metric definitions
M = lambda i, name, formula, unit, unfinished, events: {"metric_id": i, "name": name, "formula": formula, "unit": unit,
    "unfinished_jobs": unfinished, "events_used": events}
metric_definitions = [
    M("job_counts", "Orders, completed and unfinished jobs", "orders = jobs that arrived; completed = jobs with a job_completed event by the end of the shift; unfinished = orders - completed", "jobs", "reported separately", ["job_arrived", "job_completed"]),
    M("throughput", "Throughput", "completed jobs / horizon_min x 60", "jobs/hour", "not counted", ["job_completed"]),
    M("cycle_time", "Cycle time", "mean over completed jobs of (finish minute - arrival minute)", "minute", "not counted (no finish minute)", ["job_arrived", "job_completed"]),
    M("waiting_time", "Waiting time", "mean over completed jobs of the sum over both machines of (operation_started - queue_entered)", "minute", "not counted", ["queue_entered", "operation_started"]),
    M("wip", "Work in process (time-weighted average)", "sum over all jobs of (finish minute, or horizon_min if unfinished, - arrival minute) / horizon_min", "jobs", "counted until the end of the shift", ["job_arrived", "job_completed"]),
    M("machine_utilization", "Machine utilization", "official: busy minutes / horizon_min x 100. Extra: busy minutes / (horizon_min - downtime minutes) x 100 (utilization of available time). Paused minutes are not busy.", "percent", "work in progress at the end of the shift counts as busy until the end", ["operation_started", "operation_finished", "operation_paused", "operation_resumed"]),
    M("downtime", "Downtime", "sum of (fault_ended - fault_started) per machine; a fault still open at the end counts until the end", "minute", "an open fault counts until the end of the shift", ["fault_started", "fault_ended"]),
    M("worker_utilization", "Worker utilization and review flag", "worker busy minutes / horizon_min x 100, with one operator per machine; review required when strictly above 85%", "percent", "same as machine utilization", ["operation_started", "operation_finished", "operation_paused", "operation_resumed"]),
]

# ---- policies
policy_definitions = [
    {"policy_id": "FIFO", "name": "First in, first out", "source": "src/policies.py",
     "rule": "When M1 is free, start the waiting job that arrived first (ties: smaller job id). M2 works in the order jobs leave M1.",
     "availability_rule": "An operation is never split: if it would run into an unavailable period (fault, planned maintenance or absent operator) it waits until the period ends."},
    {"policy_id": "SPT", "name": "Shortest processing time", "source": "src/policies.py",
     "rule": "When M1 is free, start the waiting job with the shortest M1 time (ties: earlier arrival, then smaller job id). M2 works in the order jobs leave M1.",
     "availability_rule": "Same as FIFO."},
    {"policy_id": "FIFO_REACTIVE", "name": "FIFO with reactive repair (team engine)", "source": "backend/reference_engine.py run_stochastic_policy_trial",
     "rule": "FIFO order. An M2 breakdown (assumed chance 0.70 per shift) is repaired after it happens and lasts 60 minutes.",
     "assumptions": "The 0.70 chance and the 60-minute length are assumed in the engine code, not measured."},
    {"policy_id": "SPT_PM", "name": "SPT with planned maintenance (team engine)", "source": "backend/reference_engine.py run_stochastic_policy_trial",
     "rule": "Shortest processing time first at M2, plus an 18-minute planned maintenance from minute 100. A breakdown (assumed chance 0.15) lasts 40 minutes.",
     "assumptions": "The 0.15 chance and the 40-minute length are assumed in the engine code, not measured."},
]

# ---- experiments
seeds = list(range(101, 111))
rows = []
for s in seeds:
    f = run_stochastic_policy_trial("FIFO", s, horizon_min=480.0, arrival_interval_min=5.5)
    p = run_stochastic_policy_trial("SPT_PM", s, horizon_min=480.0, arrival_interval_min=5.5)
    assert f["orders"] == p["orders"]
    rows.append((f, p))
def desc(vals):
    return {"mean": r(statistics.mean(vals)), "sd": r(statistics.stdev(vals)), "min": r(min(vals)), "max": r(max(vals))}
diffs = [p["completed"] - f["completed"] for f, p in rows]
sd = statistics.stdev(diffs); half = 2.262 * sd / (len(diffs) ** 0.5)
assert r(statistics.mean(diffs)) == 5.2 and r(sd) == 4.98
exp_a4 = {"experiment_id": "EXP-A4-FIFO-VS-SPT_PM", "source": "src/compare_policies.py; full per-seed data in src/experiment_A4.json; report in src/report_A4.md",
    "settings": {"seeds": seeds, "horizon_min": 480, "arrival_interval_min": 5.5, "policies": ["FIFO", "SPT_PM"], "paired": True},
    "results": {"completed_FIFO": desc([f["completed"] for f, _ in rows]), "completed_SPT_PM": desc([p["completed"] for _, p in rows]),
                "completed_difference": desc(diffs), "m2_downtime_FIFO": desc([f["m2_downtime_min"] for f, _ in rows]),
                "m2_downtime_SPT_PM": desc([p["m2_downtime_min"] for _, p in rows]),
                "seeds_where_SPT_PM_better": sum(d > 0 for d in diffs), "seeds_equal": sum(d == 0 for d in diffs), "seeds_where_SPT_PM_worse": sum(d < 0 for d in diffs),
                "rough_95_percent_interval_of_mean_difference": [r(statistics.mean(diffs) - half), r(statistics.mean(diffs) + half)]},
    "limitations": ["breakdown chances (0.70 and 0.15) and lengths (60 and 40 minutes) are assumed in the code", "SPT order and planned maintenance are changed together", "waiting time counts completed jobs only", "only 10 paired seeds"]}
JOBS = [{"id": "J1", "arrival": 0, "m1": 2, "m2": 3}, {"id": "J2", "arrival": 0, "m1": 2, "m2": 3}]
base = schedule(JOBS, "FIFO"); fault = schedule(JOBS, "FIFO", {"M2": [(3, 6)]})
assert mean_completion(base) == 6.5 and mean_completion(fault) == 10.5 and maintenance_cost(JOBS, "FIFO", "M2", 3, 3) == 4.0
exp_maint = {"experiment_id": "EXP-A3-MAINTENANCE-COST", "source": "src/policies.py and tests/test_policies_availability.py",
    "settings": {"policy": "FIFO", "jobs": JOBS, "planned_maintenance": {"machine": "M2", "start_min": 3, "duration_min": 3}},
    "results": {"mean_completion_without_maintenance_min": 6.5, "mean_completion_with_maintenance_min": 10.5, "maintenance_cost_min": 4.0,
                "schedule_without_maintenance": base, "schedule_with_maintenance": fault}}

# ---- decisions (shared Decision contract) and validation cases
D = lambda i, ver, action, status, reason: {"run_id": "RUNTIME-TEST", "decision_id": i, "time_min": 0.0, "expected_state_version": ver, "action": action, "status": status, "reason": reason}
decisions = [
    D("DEC-001", 0, "set_scenario", "rejected", "stale: older than the current state version 1; runtime state unchanged"),
    D("DEC-002", 1, "modbus_write", "rejected", "physical action is not allowed; simulator only; runtime state unchanged"),
    D("DEC-003", 1, "resume", "accepted", "valid command with the current state version; state version goes from 1 to 2"),
]
for d in decisions: d["source"] = "tests/test_runtime_rejections.py"
V = lambda i, comp, desc_, expected, test, status: {"case_id": i, "component": comp, "description": desc_, "expected": expected, "test": test, "status": status}
validation_cases = [
    V("VAL-01", "command_validator", "valid command", "accepted", "tests/test_validator_basic.py::test_valid_command_is_accepted", "passing"),
    V("VAL-02", "command_validator", "command with an old state version", "rejected", "tests/test_validator_basic.py::test_stale_command_is_rejected", "passing"),
    V("VAL-03", "command_validator", "start on a faulted machine", "rejected", "tests/test_validator_basic.py::test_start_on_faulted_machine_is_rejected", "passing"),
    V("VAL-04", "command_validator", "command id used twice", "rejected", "tests/test_validator_basic.py::test_duplicate_command_id_is_rejected", "passing"),
    V("VAL-05", "command_validator", "physical action (modbus_write)", "rejected", "tests/test_validator_basic.py::test_physical_action_is_rejected", "passing"),
    V("VAL-06", "command_validator", "audit chain after a few commands", "chain valid", "tests/test_validator_basic.py::test_audit_chain_is_valid_after_a_few_commands", "passing"),
    V("VAL-07", "runtime", "stale set_scenario, reset, inject_fault and resume", "rejected and state unchanged", "tests/test_runtime_rejections.py::test_stale_commands_are_rejected_and_change_nothing", "passing"),
    V("VAL-08", "runtime", "physical action", "rejected and state unchanged", "tests/test_runtime_rejections.py::test_physical_action_is_rejected_and_changes_nothing", "passing"),
    V("VAL-09", "runtime", "rejected command is recorded in the audit table", "recorded as not accepted", "tests/test_runtime_rejections.py::test_rejected_command_is_recorded_in_the_audit_table", "passing"),
    V("VAL-10", "runtime", "rejected and accepted commands name their run and state version", "run id and state version stored", "tests/test_runtime_traceability.py", "passing"),
    V("VAL-11", "runtime", "bad speed values (fast, 0, -3)", "rejected and state unchanged", "tests/test_runtime_rejections.py::test_bad_speed_is_rejected_not_crashed", "passing"),
    V("KP-01", "command_validator", "audit chain after more than 500 commands", "chain still valid", "tests/test_validator_known_issues.py::test_audit_chain_stays_valid_after_more_than_500_commands", "known problem, reported to Raed"),
    V("KP-02", "command_validator", "non-numeric expected state version", "rejected, not a crash", "tests/test_validator_known_issues.py::test_non_numeric_state_version_is_rejected_not_crashed", "known problem, reported to Raed"),
    V("KP-03", "command_validator", "non-numeric issue time", "rejected, not a crash", "tests/test_validator_known_issues.py::test_non_numeric_issue_time_is_rejected_not_crashed", "known problem, reported to Raed"),
    V("KP-04", "runtime", "simulation clock after a manual M2 fault", "clock stops", "tests/test_runtime_rejections.py::test_clock_stops_while_manual_fault_is_active", "known problem, reported to Raed"),
    V("KP-05", "runtime", "step command with non-numeric minutes", "rejected, not a crash", "tests/test_runtime_rejections.py::test_non_numeric_step_minutes_is_rejected_not_crashed", "known problem, reported to Raed"),
]

dataset = {"owner": "Alaa Nassief", "status": "analytics_results", "time_unit": "minute",
    "provenance": [
        {"kind": "hand_calculation", "source": "src/notes_A1.md and tests/test_kpis.py: two 20-minute reference cases calculated by hand"},
        {"kind": "review", "source": "Eymen checked the hand-calculated reference numbers on 2026-12-15 (see TEAM_LOG.md)"},
        {"kind": "engine_output", "source": "backend/reference_engine.py run_reference_scenario and run_stochastic_policy_trial, run by me"},
        {"kind": "experiment", "source": "src/compare_policies.py and src/experiment_A4.json"},
        {"kind": "ai_assistance", "source": "Prepared with Claude (see AI_LOG.md); tests/test_dataset.py recalculates the KPI results from the stored events"}],
    "records": {"metric_definitions": metric_definitions, "reference_inputs": reference_inputs, "policy_definitions": policy_definitions,
        "experiments": [exp_a4, exp_maint], "kpi_results": kpi_results, "decisions": decisions, "validation_cases": validation_cases}}

def scalar(x): return x is None or isinstance(x, (str, int, float, bool))
def dump(o, lvl=0):
    pad = "  " * lvl
    if isinstance(o, dict):
        if not o: return "{}"
        if all(scalar(v) for v in o.values()) and len(o) <= 7: return json.dumps(o)
        return "{\n" + ",\n".join(f'{pad}  {json.dumps(k)}: {dump(v, lvl + 1)}' for k, v in o.items()) + f"\n{pad}}}"
    if isinstance(o, list):
        if not o: return "[]"
        if all(scalar(x) for x in o): return json.dumps(o)
        return "[\n" + ",\n".join(f'{pad}  {dump(x, lvl + 1)}' for x in o) + f"\n{pad}]"
    return json.dumps(o)

out = Path(__file__).with_name("dataset.json")
out.write_text(dump(dataset) + "\n", encoding="utf-8")
assert json.loads(out.read_text(encoding="utf-8")) == json.loads(json.dumps(dataset))
print("written", out.name, len(out.read_text(encoding="utf-8").splitlines()), "lines")

