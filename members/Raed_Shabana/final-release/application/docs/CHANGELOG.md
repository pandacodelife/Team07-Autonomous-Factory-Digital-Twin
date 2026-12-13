# Changelog — TEAM07 Final Academic Release (v2.0.0-final)

## Repaired
- **3D Rendering Pipeline (`frontend/factory_renderer.js`):** Added WebGL2 -> WebGL1 initialization, static/dynamic VBO split, `webglcontextlost`/`webglcontextrestored` handling, and fresh `<canvas>` DOM node replacement before acquiring a Software 2D Canvas fallback context (verified via Node.js automated test).
- **Simulation Timing & State Machine (`backend/runtime.py`):** Decoupled simulation time, wall-clock time, and render frame time; implemented `READY/RUNNING/PAUSED/STOPPED/FAULTED/COMPLETED` with Start/Pause/Resume/Step/Reset/Speed controls and active default startup.
- **Physical Production Flow:** Replaced sinusoidal fake conveyor motion with state-driven `RCV1 -> AGV1 -> M1 -> BUF1 (6-zone FIFO) -> M2 -> QC1 -> DSP1` where every workpiece carries a persistent `JOB-XXX` ID and AGV parks cleanly when idle.

## Added
- **Authoritative Assignment 2 Reference Engine (`backend/reference_engine.py`):** Exact match to all 21 Assignment 2 reference KPIs across Normal, High Demand, and Machine Fault scenarios.
- **R3 Paired 10-Seed Policy Comparison (`backend/analytics.py`):** FIFO + Reactive Repair vs SPT + Scheduled Preventive Maintenance across 10 shared seeds.
- **R4/R8 Command Validation Gate (`backend/command_validator.py`):** Validates command ID uniqueness, state version freshness, expiry, fault interlocks, and blocks physical control paths with a verified SHA-256 audit chain.
- **Genuine OIP Live Link v1 Client (`backend/live_link.py`):** Loopback-only HTTP/SSE client (`127.0.0.1:5190`) with Bearer auth, variable discovery, freshness tracking, and allowlisted tag writes.
- **Real Public Dataset Integration (`backend/datasets.py`):** Downloaded, checksummed (SHA-256), profiled, normalized, and analyzed AI4I 2020 (UCI), Beverage Bottling Line (Zenodo 18146866), and Workers Assembly Durations (Zenodo 15340717).
- **Unified Industrial Web HMI (`frontend/index.html`, `app.css`, `app.js`) & Rich TUI (`terminal/tui.py`):** Removed all promotional banners and legacy V3–V15 clutter; verified WCAG AA >= 4.5:1 contrast across all text surfaces.
- **IEC 61131-3 ST PLC & OIP Manifests (`oip/`):** Structured Text controller with AGV Done low-then-high handshake and M2 fault progress preservation.


## v3.1 — Studio Industrial 3D Rendering, 6-DOF Robot Palletizer & 60 FPS Animation
- Upgraded `frontend/factory_renderer.js` to 12-float PBR-inspired vertex shading (metallic specular, Fresnel rim, grounded AO, concrete tile sheen, and 5 per-fragment overhead LED spotlight pools in Night Shift).
- Replaced M1 CNC closed box with an open-front recessed machining bay showing T-slot table, animated hydraulic vise jaws, X-Y gantry, spinning spindle + carbide cutter, and machining spark shimmer.
- Added an articulated 6-DOF industrial palletizing robot arm at QC1/DSP1 with task-synchronized twin-finger gripper kinematics (parks cleanly when idle; no decorative loops).
- Added 60 FPS dead-reckoning interpolation (`_stepAnimation`), yaw-oriented AGV forklift motion, animated conveyor rollers (freezing on `BLOCKED`/`FAULTED`), smooth FIFO slot sliding, and smooth camera preset easing.
- Added `test_animation_continuity_and_interlock` (17/17 pytest pass; zero NaN vertices; zero Chromium console/WebGL errors).
