#!/usr/bin/env python3
"""Generate reproducible OIP native project manifests and custom part definitions for TEAM07."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

OIP_ROOT = Path(__file__).resolve().parent
PLC_PATH = OIP_ROOT / "plc" / "team07_factory.st"

CUSTOM_PARTS = {
    "m1_cnc_station": {
        "id": "team07.m1_cnc_station",
        "version": "2.0.0",
        "displayName": "TEAM07 M1 CNC Preparation Cell",
        "dimensions_m": {"x": 3.4, "y": 2.85, "z": 2.2},
        "transfer_height_m": 0.80,
        "collision_boxes": [{"center": [0, 1.4, -0.4], "size": [3.4, 2.8, 2.2]}],
        "plc_bindings": {
            "inputs": ["Act_M1_Clamp", "Act_M1_SpindleRun"],
            "outputs": ["S_M1_Infeed", "S_M1_Clamped"],
        },
        "license": "MIT (Procedural engineering geometry authored for TEAM07)",
    },
    "m2_assembly_press": {
        "id": "team07.m2_assembly_press",
        "version": "2.0.0",
        "displayName": "TEAM07 M2 Hydraulic Assembly Press",
        "dimensions_m": {"x": 3.1, "y": 3.35, "z": 1.85},
        "transfer_height_m": 0.80,
        "collision_boxes": [{"center": [0, 1.65, 0], "size": [3.1, 3.3, 1.85]}],
        "plc_bindings": {
            "inputs": ["Act_M2_Clamp", "Act_M2_PressRun"],
            "outputs": ["S_M2_Infeed", "S_M2_Clamped"],
        },
        "license": "MIT (Procedural engineering geometry authored for TEAM07)",
    },
    "qc_inspection_gate": {
        "id": "team07.qc_inspection_gate",
        "version": "2.0.0",
        "displayName": "TEAM07 QC Optical Inspection Gate",
        "dimensions_m": {"x": 0.55, "y": 2.75, "z": 1.98},
        "transfer_height_m": 0.80,
        "collision_boxes": [{"center": [0, 1.35, 0], "size": [0.55, 2.75, 1.98]}],
        "plc_bindings": {
            "inputs": ["Act_QC_ScanEnable"],
            "outputs": ["S_QC_PartPresent"],
        },
        "license": "MIT (Procedural engineering geometry authored for TEAM07)",
    },
}

SCENARIO_DEFS = [
    ("Team07-AGV-commissioning", 0, "Single AGV commissioning test: no-demand park, physical cargo lift, delivery, withdrawal."),
    ("Team07-normal", 1, "Normal demand (6 min source arrival = 36 s OIP at 6 s/min scale, M1=24 s, M2=36 s)."),
    ("Team07-high_demand", 2, "High demand (4 min source arrival = 24 s OIP, FIFO buffer saturation & backlog propagation)."),
    ("Team07-machine_fault", 3, "M2 fault from 124 to 184 source min (744-1104 s OIP), preserving remaining M2 service time."),
]


def build() -> None:
    plc_text = PLC_PATH.read_text(encoding="utf-8")
    plc_sha = hashlib.sha256(plc_text.encode("utf-8")).hexdigest()

    for key, spec in CUSTOM_PARTS.items():
        pdir = OIP_ROOT / "custom_parts" / key
        pdir.mkdir(parents=True, exist_ok=True)
        (pdir / "manifest.json").write_text(json.dumps(spec, indent=2), encoding="utf-8")

    native_dir = OIP_ROOT / "native"
    native_dir.mkdir(parents=True, exist_ok=True)
    for name, scen_id, desc in SCENARIO_DEFS:
        proj = {
            "schema": "team07-oip-manifest/v2",
            "project_name": name,
            "scenario_id": scen_id,
            "description": desc,
            "time_scale_oip_sec_per_source_min": 6.0,
            "common_datum_m": {"conveyor_deck_y": 0.80, "line_centerline_z": -0.50},
            "plc_program": {"path": "../plc/team07_factory.st", "sha256": plc_sha},
            "custom_parts": list(CUSTOM_PARTS.keys()),
            "stations": [
                {"id": "RCV1", "pos_m": [-13.5, 0.0, 1.8]},
                {"id": "AGV1", "pos_m": [-11.8, 0.0, 2.2]},
                {"id": "M1",   "pos_m": [-5.5, 0.0, -0.5]},
                {"id": "BUF1", "pos_m": [0.0, 0.0, -0.5], "zones": 6, "zone_length_m": 1.1},
                {"id": "M2",   "pos_m": [5.5, 0.0, -0.5]},
                {"id": "QC1",  "pos_m": [10.2, 0.0, -0.5]},
                {"id": "DSP1", "pos_m": [13.8, 0.0, 1.4]},
            ],
            "live_link": {"endpoint": "http://127.0.0.1:5190", "auth": "Bearer env:TEAM07_OIP_TOKEN"},
        }
        (native_dir / f"{name}.oip.json").write_text(json.dumps(proj, indent=2), encoding="utf-8")
    print(f"Built {len(CUSTOM_PARTS)} custom parts and {len(SCENARIO_DEFS)} OIP project manifests (PLC SHA-256: {plc_sha[:16]}).")


if __name__ == "__main__":
    build()
