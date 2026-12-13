"""Shared configuration and constants for TEAM07 Autonomous Factory Digital Twin."""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CONFIG_DIR = PROJECT_ROOT / "config"
DATA_DIR = PROJECT_ROOT / "data"
FRONTEND_DIR = PROJECT_ROOT / "frontend"
OIP_DIR = PROJECT_ROOT / "oip"
DB_PATH = Path(os.environ.get("TEAM07_DB_PATH", str(DATA_DIR / "live" / "team07_runtime.db")))

API_HOST = "127.0.0.1"
API_PORT = int(os.environ.get("TEAM07_API_PORT", "8000"))

OIP_LIVE_LINK_URL = os.environ.get("TEAM07_OIP_URL", "http://127.0.0.1:5190")
OIP_TOKEN_ENV = "TEAM07_OIP_TOKEN"

# Authoritative Assignment 2 Reference Parameters
SHIFT_DURATION_MIN = 480.0
M1_PROC_MIN = 4.0
M2_PROC_MIN = 6.0
WORKER_REVIEW_THRESHOLD_PCT = 85.0  # Strictly > 85% triggers review flag

SCENARIOS: dict[str, dict[str, Any]] = {
    "normal": {
        "id": "normal",
        "name": "Normal Demand",
        "description": "480-minute shift, 6-minute arrival interval, M1=4 min, M2=6 min, FIFO, no faults.",
        "horizon_min": 480.0,
        "arrival_interval_min": 6.0,
        "m1_proc_min": 4.0,
        "m2_proc_min": 6.0,
        "policy": "FIFO",
        "fault_machine": None,
        "fault_start_min": None,
        "fault_end_min": None,
        "expected_reference": {
            "orders": 80,
            "completed": 79,
            "unfinished": 1,
            "throughput_per_hour": 9.875,
            "mean_waiting_min": 0.0,
            "mean_wip": 1.66,
            "m2_downtime_min": 0.0,
        },
    },
    "high_demand": {
        "id": "high_demand",
        "name": "High Demand",
        "description": "480-minute shift, 4-minute arrival interval (exceeds M2 10 jobs/h capacity), FIFO.",
        "horizon_min": 480.0,
        "arrival_interval_min": 4.0,
        "m1_proc_min": 4.0,
        "m2_proc_min": 6.0,
        "policy": "FIFO",
        "fault_machine": None,
        "fault_start_min": None,
        "fault_end_min": None,
        "expected_reference": {
            "orders": 120,
            "completed": 79,
            "unfinished": 41,
            "throughput_per_hour": 9.875,
            "mean_waiting_min": 78.0,
            "mean_wip": 21.66,
            "m2_downtime_min": 0.0,
        },
    },
    "machine_fault": {
        "id": "machine_fault",
        "name": "Machine Fault (M2)",
        "description": "480-minute shift, 6-minute arrivals, M2 unplanned fault minute 124 to 184 (remaining work preserved).",
        "horizon_min": 480.0,
        "arrival_interval_min": 6.0,
        "m1_proc_min": 4.0,
        "m2_proc_min": 6.0,
        "policy": "FIFO",
        "fault_machine": "M2",
        "fault_start_min": 124.0,
        "fault_end_min": 184.0,
        "expected_reference": {
            "orders": 80,
            "completed": 69,
            "unfinished": 11,
            "throughput_per_hour": 8.625,
            "mean_waiting_min": 42.61,
            "mean_wip": 8.39,
            "m2_downtime_min": 60.0,
        },
    },
}

DEFAULT_WORKERS: list[dict[str, Any]] = [
    {"id": "W1", "name": "Operator W1 (M1 Prep)", "station": "M1", "available_min": 480.0},
    {"id": "W2", "name": "Operator W2 (M2 Assembly)", "station": "M2", "available_min": 480.0},
    {"id": "W3", "name": "Technician W3 (QC / Material)", "station": "QC1", "available_min": 480.0},
]

# Equipment registry aligned to physical production flow:
# Receiving -> Material Staging -> AGV1 -> M1 Prep -> FIFO Buffer -> M2 Assembly -> QC1 -> Finished Goods -> Dispatch
EQUIPMENT_REGISTRY: list[dict[str, Any]] = [
    {"id": "RCV1", "name": "Receiving Bay", "stage": "Receiving", "type": "staging"},
    {"id": "AGV1", "name": "Autonomous Forklift AGV-1", "stage": "Material Transport", "type": "agv"},
    {"id": "M1", "name": "M1 Preparation CNC Cell", "stage": "M1 Preparation", "type": "machine", "nominal_min": 4.0, "capacity_per_h": 15.0},
    {"id": "BUF1", "name": "FIFO Accumulation Buffer", "stage": "FIFO Buffer", "type": "buffer", "capacity_zones": 6},
    {"id": "M2", "name": "M2 Assembly Press Cell", "stage": "M2 Assembly", "type": "machine", "nominal_min": 6.0, "capacity_per_h": 10.0},
    {"id": "QC1", "name": "Optical Inspection Gate", "stage": "Inspection", "type": "inspection"},
    {"id": "DSP1", "name": "Finished Goods Dispatch", "stage": "Dispatch", "type": "dispatch"},
]


def load_json_config(filename: str, default: Any) -> Any:
    path = CONFIG_DIR / filename
    if path.is_file():
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            return default
    return default
