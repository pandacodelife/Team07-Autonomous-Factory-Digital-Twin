# TEAM07 — Autonomous Factory Digital Twin (Final Academic Release)

Software-only virtual factory model and operational decision-support platform built for TEAM07's Industrial & Software Engineering submission.

## Quick Start (Windows)

```cmd
INSTALL.cmd
START.cmd
```

- **Web HMI (3D Factory + Operations + R1–R8 + Datasets):** `http://127.0.0.1:8000/`
- **Terminal Monitor:** launched automatically by `START.cmd` (or run `python terminal\tui.py --api http://127.0.0.1:8000`)
- **Automated Tests:** `RUN-TESTS.cmd`
- **Diagnostics:** `DOCTOR.cmd`
- **Evidence Export (CSV + JSON):** `EXPORT.cmd`
- **Stop Services:** `STOP.cmd`

## Operating Modes (Strictly Separated)
- **REFERENCE:** Authoritative Assignment 2 mathematical discrete-event model (480-min shift, M1=4 min, M2=6 min, FIFO, Normal / High Demand / Machine Fault) with live stepped playback driving the 3D factory line.
- **OIP LIVE:** Genuine Open Industry Project Live Link v1 client (`http://127.0.0.1:5190`, `Authorization: Bearer <TEAM07_OIP_TOKEN>`). Never fabricates telemetry when disconnected.
- **DATASET EXPERIMENT:** Reproducible offline analysis of three licensed CC BY 4.0 public industrial datasets (AI4I 2020, Beverage Bottling Line, Workers Assembly Durations).

## Engineering Documentation
See `docs/` for `ARCHITECTURE.md`, `SOURCE_AUDIT.md`, `ACADEMIC_REQUIREMENTS_TRACEABILITY.md`, `RENDERING_REPORT.md`, `PERFORMANCE_REPORT.md`, `TEST_RESULTS.md`, `DATA_SOURCES.md`, `LICENSES.md`, `WINDOWS_VERIFICATION.md`, `KNOWN_LIMITATIONS.md`, `CHANGELOG.md`, and `HANDOFF.md`.
