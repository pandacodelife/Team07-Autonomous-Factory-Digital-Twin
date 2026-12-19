"""Translate reference job schedules into the A6 event contract."""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

# A6 currently uses a sibling, top-level `kpis` import. Keep the original
# calculator as the single source, without editing another member's files.
_A6_SRC = Path(__file__).resolve().parents[2] / "members" / "Alaa_Nassief" / "src"
sys.path.insert(0, str(_A6_SRC))
try:
    from kpi_interface import kpi_report
finally:
    sys.path.remove(str(_A6_SRC))


def reference_events(reference: dict[str, Any]) -> list[dict[str, Any]]:
    events: list[dict[str, Any]] = []

    def emit(t, kind, job=None, resource=None):
        if t is not None:
            events.append({"time_min": t, "event_type": kind, "job_id": job,
                           "resource_id": resource, "sequence": len(events)})

    fault_start = reference["parameters"]["fault_start_min"]
    fault_end = reference["parameters"]["fault_end_min"]
    for j in reference["jobs"]:
        job = j["job_id"]
        emit(j["arrival_min"], "job_arrived", job)
        emit(j["arrival_min"], "queue_entered", job, "M1")
        emit(j["m1_start_min"], "operation_started", job, "M1")
        emit(j["m1_end_min"], "operation_finished", job, "M1")
        emit(j["m1_end_min"], "queue_entered", job, "M2")
        emit(j["m2_start_min"], "operation_started", job, "M2")
        if j["m2_fault_delay_min"] > 0:
            emit(fault_start, "operation_paused", job, "M2")
            emit(fault_end, "operation_resumed", job, "M2")
        emit(j["m2_end_min"], "operation_finished", job, "M2")
        emit(j["m2_end_min"], "job_completed", job)
    if fault_start is not None and fault_end is not None:
        emit(fault_start, "fault_started", resource="M2")
        emit(fault_end, "fault_ended", resource="M2")
    return sorted(events, key=lambda e: (e["time_min"], e["sequence"]))


def reference_kpi_report(reference, elapsed_min, run_id, *, events=None):
    """Return A6's unmodified schema for a positive reference-time window."""
    if elapsed_min <= 0:
        return None  # A6 requires a positive denominator.
    if events is None:
        events = reference_events(reference)
    return kpi_report(events, elapsed_min, run_id=run_id)
