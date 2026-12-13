from dataclasses import replace
import json
from factory.scenarios import SCENARIOS
from factory.simulation import run_simulation

run = run_simulation(replace(SCENARIOS["machine_fault"], dedicated_workers=True))
print(json.dumps(run["summary"], indent=2))
for e in [x for x in run["events"] if x["job_id"] == "J0002"]:
    print(e["time_min"], e["event_type"], e["job_id"], e["resource_id"])
print("total events:", len(run["events"]))
print(run["state"]["machines"])
for e in run["events"]:
    if e["event_type"] in ("fault_started", "fault_ended"):
        print(e["time_min"], e["event_type"], e["resource_id"])
print(run["state"]["workers"])
