# Team07 Autonomous Factory Digital Twin — Native OIP Release

A self-contained, native **Open Industry Project (OIP)** digital twin of the Team07 automated manufacturing facility producing the **TA-700 Servo Actuator Housing Assembly** (`team07.workpiece-raw` → `team07.workpiece-machined` + `team07.actuator-cover`).

No external Python server, FastAPI backend, database, internet connection, or AI service is required to open, run, edit, or test these archives.

---

## 1. Release Contents

```text
Team07_OIP/
  native/
    Team07-normal.oip              # Scenario 1: Normal (6 min order interval, 80 orders / 480 min)
    Team07-high-demand.oip         # Scenario 2: High Demand (4 min order interval, 120 orders / 480 min)
    Team07-machine-fault.oip       # Scenario 3: Machine Fault (6 min arrivals, M2 outage min 124–184)
    Team07-AGV-commissioning.oip   # Isolated AGV-01 & AGV-02 commissioning scene (Gate C)
  editable/
    shared_parts/                  # Single authoritative source for all 13 custom OIP Part SDK packages
    Team07-normal/                 # Unpacked Format-7 editable folder (git / VS Code / OIP Desktop)
    Team07-high-demand/
    Team07-machine-fault/
    Team07-AGV-commissioning/
  engineering/
    README.md                      # This guide
    FACTORY_LAYOUT.md              # Master coordinate system, plan diagram & mechanical clearances
    EQUIPMENT_AND_INTERFACES.csv   # Complete 129-part scene & interface register
    PLC_TAG_MAP.csv                # Complete 183-tag IEC 61131-3 I/O & telemetry map (137 wired tags)
    ASSUMPTIONS_AND_LIMITATIONS.md # Explicit modeling boundaries & verification scope
    ASSET_LICENSES.md              # MIT license attribution for OIP first-party assets & custom parts
    VERIFICATION.md                # Full Gate A–K verification report with measured 480-min shift KPIs
    evidence/                      # Genuine rendered 3D viewport captures from this release
```

---

## 2. How to Open & Run in Open Industry Project

### Browser (`openindustryproject.org/app`)
1. Open [openindustryproject.org/app](https://openindustryproject.org/app).
2. Open the **Project Menu** (top bar) → **Import Project (.oip)…**.
3. Select `native/Team07-normal.oip` (or `Team07-high-demand.oip`, `Team07-machine-fault.oip`, `Team07-AGV-commissioning.oip`).
4. Press **Play** (spacebar or top toolbar). The facility starts automatically in `RUNNING` mode (`FactoryState = 1`).

### OIP Desktop App (Windows / Linux)
- **Single-file import:** Double-click any `.oip` archive in `native/`, or use **File → Import Project (.oip)…**.
- **Editable folder sync:** Use **File → Open Project Folder…** and select any folder under `editable/` (e.g., `editable/Team07-normal`) for live two-way folder sync with VS Code and the Part Editor.

### Running Native Project Tests (CLI)
From an Open Industry Project checkout (`Node >= 24`):
```bash
npm run validate-project -- path/to/Team07_OIP/native/Team07-normal.oip --strict
npm run check-st -- path/to/Team07_OIP/editable/Team07-normal
npm run check-wiring -- path/to/Team07_OIP/editable/Team07-normal --strict
npm run check-layout -- path/to/Team07_OIP/editable/Team07-normal --strict
npm run test-project -- path/to/Team07_OIP/editable/Team07-normal
npm run test-project -- path/to/Team07_OIP/editable/Team07-high-demand
npm run test-project -- path/to/Team07_OIP/editable/Team07-machine-fault
npm run test-project -- path/to/Team07_OIP/editable/Team07-AGV-commissioning
```

---

## 3. Process Overview & Operator Controls

1. **Order Admission, NW Warehousing & Inbound AGV-01:** Deterministic orders (`6 min` Normal / `4 min` High Demand at `6 sim s = 1 model min`) enter `DemandBacklog` and admit one raw `TA-700` housing on a reusable palletized CNC fixture (`team07.workpiece-raw`) onto `conv_rec` beside open West truck dock bay `'10:0'` and stocked selective racks (`RAW-01`, `RAW-02`). `AGV-01` inserts its `460 mm`-spread forks into the ISO 6780 pockets, carries the load across `lc_in` / `scanner_in` (`RecScanCount`), lowers at `Z01`, releases, and reverses clear.
2. **M1 CNC Machining & Synchronized 6-Axis Robot (`4 model min = 24 s`):** `team07.m1-machining-cell` clamps, plunges its 2-axis spindle, marks `m1_machined = true`, and becomes `team07.workpiece-machined`, while pedestal `robot_m1` (`oip.six-axis-robot`) executes PLC-synchronized fixture tending moves (`M1State = 2..3`).
3. **Six-Zone ZPA FIFO Buffer (`Z03–Z08`) & Utility Bridges:** Six chained `FB_FifoZone` zones pass beneath dual overhead `team07.utility-bridge` busway portals while preserving strict FIFO order.
4. **M2 Component Assembly, Gantry, Press & 6-Axis Assist Robot (`6 model min = 36 s`):** `team07.cover-magazine` dispenses `team07.actuator-cover`; `team07.m2-gantry` places it into the native `assembly` slot (`assembled = true`); `team07.m2-assembly-press` strokes its ram (`m2_assembled = true`) in lockstep with pedestal `robot_m2` (`M2State = 20`).
5. **QC Optical Verification, Vision Camera & Quarantine Spur (`Z10`):** `team07.qc-tunnel` and `cam_qc` inspect `m1_machined`, `assembled`, and `m2_assembled`. Valid units pass `scanner_qc` & `lc_out` to `Z11`; invalid parts eject onto `conv_rej`.
6. **Outbound AGV-02 & East Shipping Dock (`Z11` → `conv_disp`):** `AGV-02` delivers QC-passed assemblies past `scanner_disp` to `disp_gate` (`Completed := DispatchCount`) beside open East truck dock `'13:1'` and stocked `FG-01` / `FG-02` racks.
7. **SE Rotary Stretch-Wrapping & Active `AGV-03` Multi-Level Rack Put-Away (`Z = +13.8 m`):** Export pallets (`team07.shipping-pallet`) enter `conv_wrap`, center under `wrapper_fg` (`oip.stretch-wrapper`, `Wrap_InPos`), receive physical wrap dressing (`ctx.dress`, `ctx.join`, `wrapped = true`), and are lifted by high-mast `agv_3` (`3.6 m` lift) onto Level 1 (`1.62 m`) and Level 2 (`3.22 m`) of active selective rack `rack_fg_active` (`FG-ACT`).
8. **Live Production Annotations:** Five floating KPI readouts (`ann_rec`, `ann_m1`, `ann_m2`, `ann_disp`, `ann_rack`) display real-time PLC counts in the 3D viewport.

### Operator Panel Controls (`op_console` + PLC Tags)
- **START** (`PB_Start` / `CmdStart`): Start or resume production from Stopped/Paused.
- **PAUSE** (`PB_Pause` / `CmdPause`): Toggle controlled hold (preserves M1/M2 remaining cycle time and in-process workpieces).
- **E-STOP** (`PB_EStopOK`, NC contact / `CmdStop`): Stop line (`FactoryState = 4`); release E-Stop and press START to resume.
- **FAULT** (`PB_FaultInject` / `CmdFaultInject` / `CmdReset`): Inject/clear manual M2 breakdown (pauses M2 mid-cycle, holds ram & progress, builds FIFO upstream, resumes cleanly without losing or duplicating the interrupted job).
- **Maintenance Gate** (`maint_gate` → `SafetyGateOpen`): Clicking/using the south safety gate opens it and interlocks line enable until closed.

---

## 4. Scenarios

All three archives share identical 3D geometry, custom parts, and PLC function blocks, differing only in `CFG_SCENARIO_MODE` (`plc/var_global.st`):

| Archive | `CFG_SCENARIO_MODE` | Order Interval | Scheduled M2 Outage | Shift Horizon |
|---|---:|---:|---|---:|
| `Team07-normal.oip` | `1` | `6 min` (`36 s`) | None | `480 min` (`2880 s`) |
| `Team07-high-demand.oip` | `2` | `4 min` (`24 s`) | None | `480 min` (`2880 s`) |
| `Team07-machine-fault.oip` | `3` | `6 min` (`36 s`) | Min `124–184` (`744–1104 s`) | `480 min` (`2880 s`) |

See `VERIFICATION.md` for measured full-shift results, repeatability checks, and Gate A–K status, and `ASSUMPTIONS_AND_LIMITATIONS.md` for explicit modeling and hardware verification boundaries.
