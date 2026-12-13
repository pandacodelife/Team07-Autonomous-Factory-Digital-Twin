# Team07 Autonomous Factory — Master Layout & Spatial Alignment

## 1. Master Coordinate System

- **Frame:** Right-handed Cartesian, `+Y` up (gravity along `-Y`), `+X` East (main production flow), `+Z` South (operator walkway & control side), `-Z` North (component supply & logistics).
- **Units:** Metres (`m`), radians (`rad`, degrees in AGV waypoint grids), `m/s`, seconds (`s`).
- **Floor datum:** `y = 0.000 m`.
- **Main production deck elevation:** `DECK_Y = 0.800 m` across all 11 main line zones, Receiving Staging Stand (`conv_rec`), Quarantine Spur (`conv_rej`), and Shipping Dispatch Dock (`conv_disp`).
- **Conveyor lane clear width:** `LANE_W = 1.120 m` (guard inner faces at `±0.570 m`, giving `60 mm` lateral clearance per side of the `1.020 m` palletized carrier for square travel).
- **Building shell:** `50 m × 30 m` (`lengthSections = 5`, `widthSections = 3`) centered at `[0.0, 0.0, +2.0]`, `columnSpacing = 1`, placing all 8 interior steel columns at `X ∈ {-15, -5, +5, +15}`, `Z ∈ {-3.0, +7.0}`, with West (`cell 10`, open leaf `'10:0'`) and East (`cell 13`, open leaf `'13:1'`) semi-trailer `dock_door` bays and a South `personnel_door` (`cell 6`) — verified `0` errors and `0` warnings via `npm run check-layout --strict`.

## 2. Scaled Plan Diagram (Top View, North = `-Z` Up, East = `+X` Right)

```text
          -20      -15       -10       -5        0         +5        +10       +15       +20  (X, m)
Z = -11.5 [RAW-01 Stocked Rack]                                                [FG-01 Stocked Rack]
Z = -8.8  [RAW-02 Stocked Rack]                                                [FG-02 Stocked Rack]
          ------------------------------------------------------------------------------------------
Z = -5.5  <T> [Stage] [conv_rec] <== AGV-01 ==+                   +== AGV-02 ==> [conv_disp -> disp_gate] <T>
                                              |                   |                 [scanner_disp @ +16.45]
Z = -3.40                       +=[LC]========|=== NORTH FENCE ===|==[cam_qc]=+
Z = -1.75                       |  [robot_m1] |                   |  [cover_mag]
Z =  0.00           AGV-01 =====+=> [Z01][Z02][B1][B2][B3][B4][B5][B6][Z09 M2][Z10 QC][Z11] ==> AGV-02
                                    ^lc_in/sc_in   [util_bridge]      ^robot_m2  ^sc_qc/lc_out
Z = +1.70                       |                                 |  [robot_m2]  [conv_rej]
Z = +2.90                       +================ SOUTH FENCE =[GATE]=+
                                                                        |
Z = +4.40         [AGV-01 Bay]   [Cab/M1Cab]   [Operator HMI]   [M2Cab] |  [AGV-02 Bay]
Z = +5.60                        ============= OPERATOR WALKWAY =============
Z = +6.55                        ========== PEDESTRIAN GUARD RAILS ==========
Z = +9.60                        [Viewing Gallery + Stairs]
Z = +10.15                                                      [AGV-03 Bay @ 14.6, 10.15] ===> SE Aisle
Z = +13.80                                            [spawner_pack] -> [wrapper_fg] == AGV-03 ==> [rack_fg_active FG-ACT (L1/L2)]
```

## 3. Production Line Station Chain (`Z = 0.000 m`, `Y = 0.800 m`, `yaw = 0°`)

| Zone | Part ID | Length (m) | X Start | X Center | X End | Seam Gap (m) | Sensor / Datum |
|---|---|---:|---:|---:|---:|---:|---|
| Receiving | `conv_rec` (`z = -5.50`) | `2.00` | `-17.50` | `-16.50` | `-15.50` | — | `PE_Rec` @ `x = -16.40` |
| Z01 | `conv_in` | `2.00` | `-11.00` | `-10.00` | `-9.00` | `0.000` | `PE_In` @ `x = -9.65`, `lc_in` @ `-9.50`, `scanner_in` @ `-9.30` |
| Z02 | `conv_m1` + `m1_cell` + `robot_m1` | `2.00` | `-9.00` | `-8.00` | `-7.00` | `0.000` | Stop blade @ `-7.35`, `robot_m1` @ `[-8.0, 0.55, -1.75]` (`+90°`) |
| Z03–Z08 | `conv_b1` .. `conv_b6` | `6 × 1.60` | `-7.00` | — | `+2.60` | `0.000` | `PE_B1..PE_B6`; overhead `util_bridge_w/e` @ `x = -3.0, +0.2` |
| Z09 | `conv_m2` + `m2_press` + `m2_gantry` + `robot_m2` | `2.00` | `+2.60` | `+3.60` | `+4.60` | `0.000` | Stop blade @ `+4.25`, `robot_m2` @ `[3.60, 0.55, +1.70]` (`-90°`) |
| Z10 | `conv_qc` + `qc_tunnel` + `cam_qc` | `2.00` | `+4.60` | `+5.60` | `+6.60` | `0.000` | Stop blade @ `+6.25`, `cam_qc` @ `[5.60, 0, -1.35]`, `scanner_qc` @ `+6.55` |
| Reject | `conv_rej` (`z = +1.65`, `-90°`) | `2.00` | `+4.90`..`+6.30` | `+5.60` | `z: +0.65..+2.65` | `0.050` | `PE_Quarantine` @ `z = +1.85` |
| Z11 | `conv_out` + `lc_out` | `2.00` | `+6.60` | `+7.60` | `+8.60` | `0.000` | `lc_out` @ `+6.80`, `PE_Out` @ `+8.12`, pick `x = +7.55` |
| Dispatch | `conv_disp` (`z = -5.50`) | `3.60` | `+13.40` | `+15.20` | `+17.00` | — | `PE_Disp_Landed` @ `+14.30`, `scanner_disp` @ `+16.45`, `disp_gate` @ `+17.40` |

## 4. South-East Export Stretch-Wrapping & Multi-Level Rack Put-Away Cell (`Z = +13.80 m`)

| Asset | Part ID | Pose (`[X, Y, Z], rotY`) | Key Mechanical & Fork Clearances |
|---|---|---|---|
| Export Pallet Conveyor | `conv_wrap` | `[7.80, 0.80, 13.80], 0°` | `3.40 × 1.32 m` (`X: 6.10..9.50`), `PE_Pack_In` @ `7.45`, `PE_Rack_Pick` @ `9.35` (`z = 13.083`) |
| Shipping Pallet | `team07.shipping-pallet` | Spawner `[6.80, 1.38, 13.80]` (`turn=90°`) | `1.22 × 0.72 × 1.02 m`, `62 kg`, ISO 6780 `0.0945 m` fork pockets |
| Rotary Stretch-Wrapper | `wrapper_fg` | `[7.80, 0.80, 13.80], -90°` | `inPos` eye downstream at `X = 8.33 m` centers `1.02 m` X-length pallet at `X = 7.82 m` (`28 rpm`, `liftSpeed 0.45 m/s`); calls `ctx.dress`, `ctx.join`, `ctx.mark('wrapped')` |
| Rack Forklift AGV | `agv_3` | Home `[14.60, 0.00, 10.15], 180°` | `maxLiftHeight = 3.60 m`, `forkEnter = 0.819 m`, `forkLift = 0.901 m`; 24-row put-away route |
| Active Pallet Rack | `rack_fg_active` (`FG-ACT`) | `[18.50, 0.00, 13.80], 0°` | `5.60 × 1.10 m` (2 bays `X = 17.10, 19.90`), Level 1 slab `1.62 m` (`over=1.691, place=1.665, withdraw=1.645`), Level 2 slab `3.22 m` (`over=3.291, place=3.265, withdraw=3.245`), Level 3 reserve static stock (`4.82 m`) |

## 5. Workpiece, Fork Pocket & Photoeye Alignment

- **Main-Line Carrier (`team07.workpiece-raw` / `team07.workpiece-machined`):** `1.220 m × 1.020 m × 0.420 m` (assembled `0.520 m`), `48 kg` raw / `46 kg` machined / `50.5 kg` assembled, ISO 6780 `0.0945 m` fork pockets.
- **AGV fork alignment (`forkSpread = 0.460 m`, `bladeWidth = 0.110 m`, `bladeThickness = 0.051 m`, `tineRise = 0.003 m`):**
  - Deck enter/lift/place/withdraw: `0.819 m` / `0.901 m` / `0.845 m` / `0.819 m` (`2.20..2.50 m` reverse backout `<= 3.5 m reverseRange`).
  - Rack shelf L1/L2 beam-lip clearance (`beamTop = 1.630 / 3.230 m`): `forkOver` holds load underside `+20.5 mm` above lip beam, `forkPlace` seats `+4.5 mm` above slab, `forkWithdraw` lowers blades `+18 mm` above lip beam and `-15.5 mm` below pocket ceiling before reversing straight out.
- **AGV zone isolation:** `AGV-01` (`X ∈ [-16.0, -11.5], Z ∈ [-5.5, 4.5]`), `AGV-02` (`X ∈ [+9.0, +14.0], Z ∈ [-5.5, 4.5]`), and `AGV-03` (`X ∈ [10.3, 20.5], Z ∈ [10.15, 13.80]`) operate in physically disjoint zones with zero intersecting routes.
- **M2 Gantry ↔ Cover Magazine ↔ Press alignment:** `cover_mag` `[+3.60, 0.80, -1.65]` → `m2_press` `[+3.60, 0.80, 0.00]` with overhead `m2_gantry` beam clearing `m2_press` crown (`> 150 mm`) and synchronized `robot_m2` (`M2State = 20`) entering strictly after `m2_gantry` parks clear.
