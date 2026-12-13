# Engineering Assumptions and Limitations

This document explicitly discloses all engineering assumptions, modeling boundaries, and verification limitations for the **Team07 Autonomous Factory Digital Twin** (native OIP release).

## 1. Product & Process Modeling Boundaries

- **Selected industrial product:** `TA-700` Servo Actuator Housing Assembly carried on a reusable `1.22 m × 1.02 m` steel palletized CNC fixture (`team07.workpiece-raw`, `team07.workpiece-machined`, `team07.actuator-cover`).
- **M1 CNC Machining (`team07.m1-machining-cell`):**
  - **Physically implemented:** Carrier registration against an actuated solid stopper blade, opposing fixture clamping with `ctx.measured.joints` feedback, 2-axis linear spindle plunge/traverse, rotating arbor motion, pause-preserving 4-model-minute (`24.0 s`) machining cycle, and verified product state transformation (`ctx.mark('workZone', 'm1_machined', true)` + `ctx.become('workZone', 'team07.workpiece-machined')` swapping raw cast housing geometry to bright precision-machined billet aluminum with bore pocket).
  - **Not physically simulated:** Real metal chip removal, cutting forces, tool wear, or coolant fluid dynamics.
- **M2 Component Supply & Assembly (`team07.cover-magazine`, `team07.m2-gantry`, `team07.m2-assembly-press`):**
  - **Physically implemented:** Controlled pneumatic cover dispensing of real `team07.actuator-cover` cargo bodies onto a pick nest, typed vacuum/jaw gantry pick (`grip.takes`) with real `ctx.measured.grips` holding verification, overhead transport, seating into `team07.workpiece-machined`'s native OIP `assembly` slot (snapping base + cover into a single rigid assembled physics body carrying native `cover` and `assembled` marks), and a 4-post servo-hydraulic press stroke/dwell (`pressRam` joint feedback) applying `m2_assembled = true`.
  - **Not physically simulated:** Threaded fastener torqueing, press force-displacement deformation curves, or elastic sealing compression.
- **QC Inspection & Cell Robotics (`team07.qc-tunnel`, `oip.six-axis-robot`, `oip.barcode-scanner`, `oip.vision-camera`):**
  - **Physically implemented:** Discrete inspection zone verification of all three physical/process marks (`m1_machined`, native cover `assembled`, and `m2_assembled`), optical LED lighting and status lamps, pass marking (`qc_passed = true`), actuated pneumatic reject pusher onto the South Quarantine Spur (`conv_rej`), overhead line barcode scanners (`scanner_in`, `scanner_qc`, `scanner_disp`), QC camera (`cam_qc`), and two PLC-synchronized 6-axis pedestal robots (`robot_m1`, `robot_m2`) executing coordinated trajectories locked to `M1State` (`2..3`) and `M2State` (`20`) with `Robot*_Grip := FALSE` so main-line carrier flow remains strictly unperturbed.
  - **Not physically simulated:** Sub-millimetre CMM dimensional metrology or computer-vision pixel inspection (`cam_qc` provides overhead live-viewport camera geometry; `scanner_in` logs incoming carrier barcode scans on `RecScanCount`, while downstream `scanner_qc` and `scanner_disp` are wired overhead monitors reporting `0` incremented SKU re-scans after machining/dispatch).

## 2. Time Scale & Reference Model Relationship

- **Simulation time scale:** `6.0 OIP simulation seconds = 1.0 model minute` (preserving the Team07 V5 time scale):
  - Shift horizon: `480 model min = 2880.0 s`
  - M1 service: `4 model min = 24.0 s`
  - M2 service: `6 model min = 36.0 s`, defined as the **job-to-job cycle of the M2 station including physical part exchange** (assembled unit indexed out to QC + next machined housing indexed in from FIFO B6). The press seat/cure dwell (`pressHoldSec = 23.5 s`) keeps job-to-job cycle cadence aligned at `~36 s`.
  - Normal order interval: `6 model min = 36.0 s` (`80` orders)
  - High-demand order interval: `4 model min = 24.0 s` (`120` orders)
  - Machine-fault scheduled M2 outage: `124.0 .. 184.0 model min` (`744.0 .. 1104.0 s`, `60 model min = 360.0 s`)
- **Physical factory vs. mathematical reference (`Ref*` tags):**
  - `FB_RefModel` computes the unlimited-queue, zero-transport-delay mathematical reference independently on `Ref*` tags and never drives physical machinery or actual KPI counters.
  - Because the physical factory includes finite 6-zone FIFO capacity, real AGV-01/AGV-02 travel and fork handling times (`~13 s` round-trip), conveyor transfer times, and M2 mechanical loading overhead, measured physical throughput, WIP, and unfinished counts differ slightly from the zero-transport theoretical reference and are reported directly in `VERIFICATION.md`.

## 3. AGV, Storage, Stretch-Wrapping, and Safety Control Boundaries

- **South-East Stretch-Wrapping & Active Multi-Level Rack Put-Away (`wrapper_fg` + `AGV-03` + `rack_fg_active`):**
  - `spawner_pack`, `conv_wrap`, `wrapper_fg`, and `agv_3` run an independent downstream export palletizing loop separated from main-line `Spawned` / `DispatchCount` WIP conservation (`team07.shipping-pallet` cargo bodies tracked via `WrappedCount`, `RackPutawayCount`, `AGV3Trips`, and `LiveShippingPalletsAtEnd`).
  - `wrapper_fg` uses OIP's rotary arm `ctx.dress`, `ctx.join('station')`, and `ctx.mark('station', 'wrapped', true)` lifecycle before `AGV-03` threads ISO 6780 pockets (`0.819 m`), lifts (`0.901 m`), and deposits all `4` pallets sequentially onto Level 1 (`1.62 m`) and Level 2 (`3.22 m`) of `rack_fg_active` (`RackPutawayCount = 4`), then parks cleanly so Jolt physics bodies stay strictly bounded over 480-minute runs.
- **Offline Warehouse Racking (`RAW-01/02`, `FG-01/02`, Level 3 `FG-ACT`) & Dock Staging:**
  - Reserve multi-bay storage racks and dock staging lanes are populated using non-colliding `team07.warehouse-stock-module` rigs (zero extra dynamic Jolt bodies) for visual plant realism and clean full-shift inventory separation.
- **AGV pause semantics:** The built-in `oip.agv` executes each accepted waypoint move to completion once triggered. Under PLC `CmdPause` or `SafetyGateOpen`, `FB_AgvMission` and the `AGV-03` sequential state machine allow an already accepted sub-move to finish safely without initiating the next waypoint; immediate mid-motion freeze is provided by OIP's native simulator Pause control.
- **Safety Interlocks & Light Curtains:** `maint_gate` (`SafetyGateOpen`) actively interlocks `LineEnable`. `lc_in` and `lc_out` light curtains provide live `LC_In_Clear` / `LC_Out_Clear` OSSD monitoring and active muting lamps (`LineEnable`) at the West and East conveyor portals without falsely tripping on automated AGV forks or carriers.
- **Virtual control disclaimer:** All PLC logic, safety gate interlocks, and emergency stop buttons are **virtual academic digital twin models only** — not a safety-rated industrial controller or specification for physical machinery.
- **Worker / staffing model:** No fake animated human workers or fabricated worker utilization metrics are included; operator workstation, green walkway, pedestrian guard rails, viewing gallery, and personnel exit door are modeled structurally.

## 4. Environment & Verification Limitations

- All build, schema, ST compilation, wiring, layout (`--strict`), headless Jolt WASM physics, full-shift scenario, repeatability, and headless Chromium 3D rendering checks were executed natively on Linux against the official Open Industry Project codebase (`c1bbf28663c9bf121e67df4fae5ca98851daeac6`, Node v24.24.0).
- **Windows desktop hardware gate (Gate K):** Direct 30-minute wall-clock Electron desktop stability testing on the target Windows laptop (HP Victus 16, Intel Core i7 12th Gen, RTX 3050 Ti) could not be executed in this remote Linux environment and is explicitly recorded as `NOT RUN` in `VERIFICATION.md`, along with exact reproduction steps for the local desktop installation.
- **Starting V5 audit:** Built cleanly from scratch per user instruction, preserving all external PLC telemetry and command tags documented in `PLC_TAG_MAP.csv`.
