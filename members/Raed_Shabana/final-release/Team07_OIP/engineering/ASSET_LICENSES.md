# Asset Licenses and Attribution

This Team07 Open Industry Project (OIP) release uses only:

1. **First-party Open Industry Project (OIP) catalog parts and embedded assets** (MIT License)
2. **Original procedural Team07 custom Part SDK packages** authored specifically for this project (no external third-party 3D models, textures, images, or runtime downloads)

## 1. Open Industry Project First-Party Assets

All embedded built-in `oip.*` part packages (`oip.agv`, `oip.roller-conveyor`, `oip.diffuse-sensor`, `oip.box-spawner`, `oip.despawner`, `oip.rack`, `oip.barcode-scanner`, `oip.light-curtain`, `oip.vision-camera`, `oip.shape`, `oip.six-axis-robot`, `oip.stretch-wrapper`, `oip.push-button`, `oip.stack-light`, `oip.fence`, `oip.safety-gate`, `oip.guard-rail`, `oip.floor-marking`, `oip.bollards`, `oip.platform`, `oip.stairs`, `oip.box`) and their embedded GLB/texture assets (such as `AGV.glb`, `SixAxisRobot.glb`, and dock trailer / hall architecture modules) are sourced directly from the official Open Industry Project repository:

- **Source:** `https://github.com/Open-Industry-Project/Open-Industry-Project`
- **Pinned Reference Commit:** `c1bbf28663c9bf121e67df4fae5ca98851daeac6` (2026-12-10)
- **Author / Owner:** Automation Standard LLC and Contributors
- **License:** MIT License

```text
The MIT License (MIT)

Copyright (c) 2024-present, Automation Standard LLC and Contributors

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in
all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN
THE SOFTWARE.
```

## 2. Team07 Custom Part SDK Packages

All thirteen `team07.*` packages are authored purely with procedural OIP Part SDK rig geometry (primitives, frames, joints, zones, grippers, lamps, labels) and deterministic JavaScript behaviors under `editable/shared_parts/`:

- `team07.workpiece-raw` — TA-700 Raw Housing on Palletized CNC Fixture
- `team07.workpiece-machined` — TA-700 Machined Housing on Fixture (with native `assembly` slot)
- `team07.actuator-cover` — TA-700 Anodized Actuator Top Cover
- `team07.m1-machining-cell` — M1 CNC Machining Cell
- `team07.cover-magazine` — M2 Cover Feeder Magazine
- `team07.m2-gantry` — M2 Precision Assembly Gantry
- `team07.m2-assembly-press` — M2 Hydraulic Assembly Press
- `team07.qc-tunnel` — QC Optical Verification Tunnel
- `team07.operator-console` — Operator HMI Console
- `team07.control-cabinet` — Industrial PLC & Cell Drive Control Cabinet
- `team07.shipping-pallet` — TA-700 Export Shipping Pallet (ISO 6780 four-way fork pockets for stretch-wrapping & AGV-03 rack put-away)
- `team07.warehouse-stock-module` — Paired Wrapped Warehouse Stock Module (non-colliding static rack & dock staging stock)
- `team07.utility-bridge` — Overhead 480 V Busway, Cable Tray & Compressed Air Utility Bridge

No third-party models, proprietary textures, external CDN URLs, or AI-generated imagery are used anywhere in the scene or packages.
