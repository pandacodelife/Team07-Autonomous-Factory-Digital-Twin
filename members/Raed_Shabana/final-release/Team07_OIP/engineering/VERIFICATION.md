# Team07 Open Industry Project — Verification Report

All automated schema, Structured Text compilation, signal wiring (`--strict`), physical layout (`--strict`), custom Part SDK validation (`check-part`), native OIP test suites (`test-project`), full 480-minute (`2880.0 s`) headless Jolt physics shifts, repeatability checks, and Chromium 3D visual inspections were executed directly against the final packed `.oip` archives on Linux (`Node.js v24.24.0`, `oip-ref` commit `c1bbf28663c9bf121e67df4fae5ca98851daeac6`).

---

## 1. Verified Native `.oip` Archives

| Deliverable Archive | Size (bytes) | SHA-256 Checksum | Parts | Built-In Copies | Authored Parts | Total Embedded Packages | Wired PLC Tags | Native Tests |
| :--- | ---: | :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `Team07-normal.oip` | 199,286 | `89f6f60ef979de335ebf7225346a076f5c0e7bdd9bc11359b5136608ea08724d` | 129 | 22 | 13 | 35 | 137 | 3 (`Gates D F G`, `Gate I Pause/Safety`, `Gate I Idle`) |
| `Team07-high-demand.oip` | 197,941 | `654122733cce72e97dfebe85159b34d7f6453c928a66e2e8ee0af00a0c383a15` | 129 | 22 | 13 | 35 | 137 | 1 (`Gate E High-Demand FIFO`) |
| `Team07-machine-fault.oip` | 198,015 | `390d5d7131f513a7cee34c44cac4cb2ec67bcb736ed6019c8e569126f07934d5` | 129 | 22 | 13 | 35 | 137 | 1 (`Gate H M2 Mid-Cycle Fault Hold`) |
| `Team07-AGV-commissioning.oip` | 66,368 | `44846240d0c634de62cb0691c43672c036300577d1f74ae300da4a89423504a1` | 15 | 6 | 3 | 9 | 24 | 2 (`Gate C Pick/Lift/Dispatch`, `Gate C Idle Hold`) |

**Exported Engineering Registers (`generate_registers.mjs`):**
- [EQUIPMENT_AND_INTERFACES.csv](file:///home/antigravity/Team07_OIP/engineering/EQUIPMENT_AND_INTERFACES.csv): `129` equipment instance rows (`0..128` mapped to scene parts, roles, coordinates, and interfaces)
- [PLC_TAG_MAP.csv](file:///home/antigravity/Team07_OIP/engineering/PLC_TAG_MAP.csv): `183` global PLC tag declarations across all `Main` ST GVL/tag tables (`137` bound to hardware/annotation signals)

---

## 2. Gate A–K Verification Matrix

| Gate | Scope | Status | Evidence Summary |
| :---: | :--- | :---: | :--- |
| **A** | Native OIP schema, asset embedding & package checksum | **PASS** | `validate-project --strict` passes with `0` errors / `0` warnings across all 4 `.oip` archives (`35` embedded packages on full plant, `9` on commissioning). |
| **B** | Custom Part SDK (`team07.*`) geometry, zones, joints & signals | **PASS** | `npm run check-part` passes (`✓`, `0` errors) across all 13 authored `team07.*` packages (`actuator-cover`, `control-cabinet`, `cover-magazine`, `m1-machining-cell`, `m2-assembly-press`, `m2-gantry`, `operator-console`, `qc-tunnel`, `shipping-pallet`, `utility-bridge`, `warehouse-stock-module`, `workpiece-machined`, `workpiece-raw`). |
| **C** | AGV physical pick, lift, fork travel, idle hold & dispatch | **PASS** | `Team07-AGV-commissioning.oip` (`2/2` tests passed): `AGV1Trips = 2`, `AGV2Trips = 1`, `DispatchCount = 1`, `0` faults, `0` dropped bodies; Idle hold keeps `Arrived = Spawned = AGV1Trips = AGV2Trips = 0`. |
| **D** | Receiving scan, M1 machining, 6-axis robot sync & billet swap | **PASS** | `Gates D F G` (`135 s`): `RecScanCount ≥ 1` at `15.00 s`, `Robot1_Cmd ≥ 1` at `16.27 s`, `m1_cell.headZ ≥ 0.35` at `17.45 s`, `team07.workpiece-machined` marked `m1_machined` at `35.45 s`, `M1Processed ≥ 1` at `40.48 s`. |
| **E** | High-demand 4-min arrivals, FIFO buildup & strict ordering | **PASS** | `Gate E` (`320 s`): `BufferCount ≥ 3` at `304.65 s`, `≥ 3` physical machined carriers queued in FIFO `[-7, 0.8, -0.7]..[2.6, 1.5, 0.7]` at `303.80 s`, `FifoOrderViolated = false` for the whole run. |
| **F** | M2 cover dispense, gantry pick, Robot2 sync, SE wrap & rack put-away | **PASS** | `Gates D F G` (`135 s`): `Gantry_Holding = true` (`55.90 s`), `assembled` (`58.07 s`), `Robot2_Cmd ≥ 1` (`60.05 s`), `pressRam ≥ 0.4` (`60.95 s`), `M2Processed ≥ 1` (`85.47 s`); SE loop `WrappedCount ≥ 1` & `shipping-pallet` marked `wrapped` (`11.97–11.98 s`), `RackPutawayCount ≥ 1` (`29.70 s`), physical pallet inside `[15.5, 1.5, 12.8]..[21.5, 2.6, 14.8]` (`27.47 s`). |
| **G** | QC optical verification, dispatch & quarantine reject spur | **PASS** | `Gates D F G`: `QCPassed ≥ 1` (`88.50 s`), `AGV2Trips ≥ 1` (`102.40 s`), `Completed ≥ 1` (`105.40 s`); Dedicated `12 s` Reject Test: `QCPassed = 0`, `QCRejected = 1`, `Completed = 0`, `DroppedFloorSamples = 0`. |
| **H** | Scheduled & injected M2 fault hold, FIFO protection & recovery | **PASS** | `Gate H` (`210 s`): `M2Fault = true` & `FactoryState = 3` & `lamp(m2_press.fault) = true` at `100 s`; `BufferCount ≥ 1` (`90.00 s`); recovery `M2Fault = false` (`145 s`), `M2Processed ≥ 2` (`171.32 s`), `Completed ≥ 2` (`191.18 s`); `FifoOrderViolated = false`, `0` drops. |
| **I** | Controls (`LinePause`, `SafetyGateOpen`, Stop/Resume, Idle hold) | **PASS** | `Gate I` (`60 s` & `15 s`): `FactoryState = 2` on `LinePause` (`25 s`), `LineEnable = false` when `SafetyGateOpen = true` (`34 s`), `FactoryState = 4` (`43 s`), resume `FactoryState = 1` (`50 s`); No-demand hold keeps `0` cargo & `agv_1.x ≈ -13.75`. |
| **J** | Deterministic repeatability (`3×`) & zero-warning strict layout | **PASS** | `check-wiring --strict` (`0/0`), `check-layout --strict` (`129` parts, `0/0`), and `3× 300 s` repeatability runs yield identical KPIs across all 3 iterations (`Completed = 6`, `RackPutawayCount = 4`). |
| **K** | 30-min Windows desktop Electron hardware soak test (HP Victus 16 / RTX 3050 Ti) | **NOT RUN** | Could not be run inside headless Linux VM (see Section 7 for desktop execution steps). |

---

## 3. OIP CLI Validation & Headless Test Logs

| Command | Target(s) | Result |
| :--- | :--- | :--- |
| `npm run check-part` | All `13` `team07.*` packages | `13/13` passed (`✓`), `0` errors |
| `validate-project --strict` | All `4` `.oip` archives | `4/4` valid (`129` parts / `35` pkgs on 3 full scenes; `15` parts / `9` pkgs on AGV scene), `0` errors, `0` warnings |
| `check-st` | All `4` editable projects | `5 program file(s) compile` (`×3`), `2 program file(s) compile` (`×1`) |
| `check-wiring --strict` | All `4` editable projects | `137 wired tag(s)` `0 error(s), 0 warning(s)` (`×3`); `24 wired tag(s)` `0 error(s), 0 warning(s)` (`×1`) |
| `check-layout --strict` | All `4` editable projects | `129 part(s)` `0 error(s), 0 warning(s)` (`×3`); `15 part(s)` `0 error(s), 0 warning(s)` (`×1`) |
| `test-project` (`Team07-normal`) | `3` `.test.json` specs (`135 s`, `60 s`, `15 s`) | `✓ all 3 test(s) passed`, `flow facts: none` (`9.0 s`, `2.6 s`, `708 ms` wall) |
| `test-project` (`Team07-high-demand`) | `Gate E` (`320 s`) | `✓ all 1 test(s) passed`, `flow facts: none` (`19.8 s` wall, `16.2x` real time) |
| `test-project` (`Team07-machine-fault`) | `Gate H` (`210 s`) | `✓ all 1 test(s) passed`, `flow facts: none` (`13.3 s` wall, `15.8x` real time) |
| `test-project` (`Team07-AGV-commissioning`) | `2` Gate C `.test.json` specs (`55 s`, `12 s`) | `✓ all 2 test(s) passed`, `flow facts: none` (`966 ms`, `103 ms` wall) |

---

## 4. Full 480-Minute (`2880 s`) Shift Simulation Results

Source: [shift_results.json](file:///home/antigravity/Team07_OIP/tools/shift_results.json) (captured `2026-12-11T14:11:12.705Z` directly from packed `.oip` archives via `run_full_shifts.mjs`).

| Metric | `Team07-normal.oip` | `Team07-high-demand.oip` | `Team07-machine-fault.oip` |
| :--- | ---: | ---: | ---: |
| Wall-Clock Run Time | `119.44 s` | `129.33 s` | `127.65 s` |
| Simulation Horizon | `2880 s` (`480 min`) | `2880 s` (`480 min`) | `2880 s` (`480 min`) |
| `Arrived` / `Spawned` / `DemandBacklog` | `80` / `80` / `0` | `120` / `88` / `32` | `80` / `77` / `3` |
| `M1Processed` / `M2Processed` | `79` / `78` | `85` / `79` | `75` / `68` |
| `QCPassed` / `QCRejected` | `78` / `0` | `78` / `0` | `68` / `0` |
| `Completed` / `DispatchCount` | `78` / `78` | `78` / `78` | `68` / `68` |
| `WipCount` / `BufferCount` / `UnfinishedOrders` | `2` / `0` / `2` | `10` / `6` / `42` | `9` / `6` / `12` |
| `ThroughputPerHr` | `9.743 / hr` | `9.743 / hr` | `8.494 / hr` |
| `MaxBuffer` / `MaxWip` / `AvgWip` | `1` / `3` / `2.89` | `6` / `10` / `8.70` | `6` / `10` / `7.54` |
| `M2DowntimeMin` | `0.00 min` | `0.00 min` | `59.94 min` |
| `AGV1Trips` / `AGV2Trips` / `AGV3Trips` | `80` / `78` / `4` | `87` / `78` / `4` | `76` / `68` / `4` |
| `RecScanCount` / `QCScanCount` / `DispScanCount` | `80` / `0` / `0` | `86` / `0` / `0` | `76` / `0` / `0` |
| **SE Cell `WrappedCount` / `RackPutawayCount`** | **`4` / `4`** | **`4` / `4`** | **`4` / `4`** |
| `FifoOrderViolated` / `AnyTransportOrFifoFault` | `false` / `false` | `false` / `false` | `false` / `false` |
| `AGV1Fault` / `AGV2Fault` / `AGV3Fault` / `BufferFault` | All `false` | All `false` | All `false` |
| Math Reference `RefOrders` / `RefFinished` / `RefUnfinished` | `80` / `79` / `1` | `120` / `79` / `41` | `80` / `69` / `11` |
| Math Reference `RefM2DownMin` / `RefAvgWip` | `0.00` / `1.68` | `0.00` / `21.66` | `59.95` / `8.53` |

---

## 5. Physical Conservation & Inventory Accounting (`t = 2880 s`)

| Conservation Check | `Team07-normal.oip` | `Team07-high-demand.oip` | `Team07-machine-fault.oip` |
| :--- | ---: | ---: | ---: |
| Main-Line Spawned vs Completed (`Spawned - Completed`) | `80 - 78 = 2` | `88 - 78 = 10` | `77 - 68 = 9` |
| Live Main-Line Carrier Bodies (`LiveCarriersAtEnd`) | `2` | `10` | `9` |
| PLC `WipCount` == Physical (`PlcWipMatchesPhysical`) | `true` (`2 = 2`) | `true` (`10 = 10`) | `true` (`9 = 9`) |
| `LiveCoversAtEnd` / `AssembledCoversAtEnd` | `0` / `1` | `0` / `1` | `0` / `1` |
| **SE Export `LiveShippingPalletsAtEnd` (`team07.shipping-pallet`)** | **`4`** | **`4`** | **`4`** |
| `OtherCargoRowsAtEnd` / `TotalLiveBodiesAtEnd` | `0` / `7` | `0` / `15` | `0` / `14` |
| Floor Drops Outside Envelope (`DroppedFloorSamples`) | `0` | `0` | `0` |
| `PhysicalConservationOK` | **`true`** | **`true`** | **`true`** |

---

## 6. Gate J Repeatability & Gate G Quarantine Reject Verification

- **Gate J Determinism (`3×` `Team07-normal.oip`, `300.0 s`):** All three consecutive runs produced bit-identical KPIs:
  `Arrived = 9`, `Spawned = 9`, `M1Processed = 8`, `M2Processed = 6`, `Completed = 6`, `AGV1Trips = 8`, `AGV2Trips = 6`, `AGV3Trips = 4`, `RackPutawayCount = 4`, `LiveCarriersAtEnd = 3`, `LiveShippingPalletsAtEnd = 4`.
- **Gate G Quarantine Reject (`12.0 s` on `Team07-normal.oip` with `CmdQcRejectPulse = true`):**
  `QCPassed = 0`, `QCRejected = 1`, `Completed = 0`, `DroppedFloorSamples = 0`, `LiveCarriersAtEnd = 1` (single rejected unit diverted onto `conv_rej`).

---

## 7. Gate K Windows Desktop Hardware Soak Test — **NOT RUN**

- **Target Hardware:** Windows 11 Desktop OIP Electron/Web App on HP Victus 16 (Intel Core i7 12th Gen, NVIDIA RTX 3050 Ti).
- **Status:** **`NOT RUN`** (no Windows GUI desktop hardware is available inside this headless Linux sandbox VM).
- **Manual Execution Steps on Target Windows Hardware:**
  1. Launch the desktop Open Industry Project application and open `native/Team07-normal.oip`.
  2. Reset & Start at `1×` (or `4×`) simulation speed and observe continuously for 30 minutes wall clock while panning between M1+Robot1, M2 Gantry+Press+Robot2, QC+Reject Spur, AGV-01/02 docks, and the SE Stretch-Wrapper + AGV-03 rack put-away cell.
  3. Confirm smooth interactive frame rate, zero WebGL context loss, live viewport annotation updates (`OPERATOR HMI`, `RECEIVING`, `M1`, `M2`, `QC READY`, `DISPATCH`, `FG-ACT`), and zero Jolt faults.

---

## 8. 3D Visual Evidence Screenshots (`evidence_manifest.json`)

Captured headlessly via `capture_evidence.mjs` in Chromium (`1280 × 800`, `capturedAt: 2026-12-11T19:13:39.050Z`, `0` browser console/page errors), and every PNG inspected directly.

| File | Scenario | Sim Time | Camera `[px, py, pz -> tx, ty, tz]` | Observed Live Telemetry |
| :--- | :--- | ---: | :--- | :--- |
| [01_overview_iso.png](file:///home/antigravity/Team07_OIP/engineering/evidence/01_overview_iso.png) | `Team07-normal` | `120.00 s` | `[23.5, 19.5, 25 -> 0, 1.2, 1.5]` | `FactoryState=1`, `Arrived=4`, `M1Processed=3`, `BufferCount=1`, `M2Processed=1`, `QCPassed=1`, `Completed=1`, `AGV1Trips=3`, `AGV2Trips=1`, `AGV3Trips=4`, `WrappedCount=4`, `RackPutawayCount=4` |
| [02_overview_top.png](file:///home/antigravity/Team07_OIP/engineering/evidence/02_overview_top.png) | `Team07-normal` | `120.00 s` | `[0, 44, 2.2 -> 0, 0.8, 2]` | Clean overhead full-hall plan view: 8 clear steel columns, docks, NW/NE/SE racks, walkways, robots, utility bridges, and SE cell |
| [03_agv1_receiving_carry.png](file:///home/antigravity/Team07_OIP/engineering/evidence/03_agv1_receiving_carry.png) | `Team07-normal` | `8.50 s` | `[-7.5, 4.8, 5.2 -> -15.5, 1.2, -4]` | `AGV1State=20`, `AGV1_Fork=true`, `Arrived=1`, `Spawned=1` (open West trailer dock & stocked `RAW-01/02` racks) |
| [04_m1_robot_machining_closeup.png](file:///home/antigravity/Team07_OIP/engineering/evidence/04_m1_robot_machining_closeup.png) | `Team07-normal` | `22.00 s` | `[-4.2, 3.5, 4.4 -> -8, 1.45, -0.4]` | `M1State=3`, `M1_Busy=true`, `M1_Clamped=true`, `M1_HeadDown=true`, `M1_Progress=23.06%`, `Robot1_Cmd=2`, `RecScanCount=1` |
| [05_m2_gantry_cover_pick.png](file:///home/antigravity/Team07_OIP/engineering/evidence/05_m2_gantry_cover_pick.png) | `Team07-normal` | `56.50 s` | `[7.4, 3.7, 4.2 -> 3.6, 1.45, -0.4]` | `M2State=16`, `Gantry_Holding=true`, overhead vision camera & utility bridge visible |
| [06_m2_robot_press_closeup.png](file:///home/antigravity/Team07_OIP/engineering/evidence/06_m2_robot_press_closeup.png) | `Team07-normal` | `62.50 s` | `[6.8, 3.2, 4.4 -> 3.6, 1.35, 0.3]` | `M2State=20`, `M2_HasCover=true`, `M2_RamDown=true`, `M2_Progress=6.38%`, `Robot2_Cmd=2` |
| [07_qc_outbound_dispatch.png](file:///home/antigravity/Team07_OIP/engineering/evidence/07_qc_outbound_dispatch.png) | `Team07-normal` | `98.00 s` | `[19.2, 6.2, 6.4 -> 10.5, 1.3, -2.5]` | `QCPassed=1`, `AGV2State=20`, `AGV2_Fork=true` carrying assembled unit across East lane |
| [08_se_stretch_wrapper_active.png](file:///home/antigravity/Team07_OIP/engineering/evidence/08_se_stretch_wrapper_active.png) | `Team07-normal` | `7.50 s` | `[11.8, 3.6, 10 -> 7.8, 1.35, 13.8]` | `Wrap_InPos=true`, `Wrap_Busy=true`, `Wrap_Done=false`, rotary arm actively wrapping strapped pallet; South exit door visible |
| [09_se_agv3_rack_putaway.png](file:///home/antigravity/Team07_OIP/engineering/evidence/09_se_agv3_rack_putaway.png) | `Team07-normal` | `27.00 s` | `[11.2, 3.9, 9 -> 17.8, 1.65, 13.6]` | `WrappedCount=1`, `Agv3State=10`, `AGV3Fault=false` lifting pallet cleanly into `FG-ACT` Bay W L1 |
| [10_high_demand_fifo_congestion.png](file:///home/antigravity/Team07_OIP/engineering/evidence/10_high_demand_fifo_congestion.png) | `Team07-high-demand` | `336.00 s` | `[4.8, 6.4, 8.2 -> -1.8, 1.1, 0]` | `Arrived=14`, `M1Processed=11`, `BufferCount=3`, `DemandBacklog=1`, `M2Processed=7`, `Completed=7`, `FifoOrderViolated=false` |
| [11_machine_fault_outage.png](file:///home/antigravity/Team07_OIP/engineering/evidence/11_machine_fault_outage.png) | `Team07-machine-fault` | `132.00 s` | `[6.5, 5.2, 7 -> 1.5, 1.2, 0]` | `FactoryState=3`, `M2Fault=true`, `BufferCount=2`, `M2DowntimeMin=7.83`, M2 fault annotation & red lamp active |
