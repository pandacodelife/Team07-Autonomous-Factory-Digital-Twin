# 3D Rendering Pipeline Repair Report

## Root Causes Fixed
1. **Black Viewport / Context Reuse Failure:** Previously, calling `canvas.getContext('2d')` on a `<canvas>` that had already attempted `getContext('webgl')` returned `null`. `FactoryViewport._freshCanvas()` now removes and replaces the `<canvas>` DOM element before initializing `Software2DBackend`.
2. **Static / Dynamic Buffer Separation:** Static plant architecture (floor, columns, trusses, enclosures, conveyor rails, cabinets) is compiled once into a `STATIC_DRAW` VBO (`>500` triangles); only moving parts (AGV, M1 spindle, FIFO workpieces, M2 ram, QC scan line, dispatch stack) update per frame via `DYNAMIC_DRAW`.
3. **Context Loss & Diagnostics:** Handles `webglcontextlost` (prevents default, falls back to clean Software 2D if unrecovered after 1.8 s) and `webglcontextrestored` (rebuilds shaders and VBOs). Exposes live backend, GPU vendor/renderer, FPS, frame time (ms), and triangle counts in the viewport status bar.
4. **Full Camera & Inspection Controls:** Orbit, Pan (Shift/Right-drag), Zoom (Wheel / `+`/`-`), Free Camera (`WASD`/`QE`), Presets (Isometric, Top, Front, Side, Fit Plant), Focus Selected, Grid/Labels/Sensors/Day-Night toggles, Quality Profiles (`Low`, `Balanced`, `High`), Maximize, and Fullscreen.

## Verification Status
- **JS Syntax (`node --check`):** PASS (`factory_renderer.js`, `app.js`).
- **Fresh-Canvas Fallback & Geometry Unit Test (`tests/test_renderer_logic.py`):** PASS (confirmed 2nd `<canvas>` created after simulated WebGL shader compile failure, `Software2D` backend active, `>500` static tris, `>100` dynamic tris, `>100` draw calls).
- **Native Windows GPU WebGL2 (HP Victus RTX 3050 Ti):** NOT RUN in this headless Linux build container; must be verified on target Windows laptop via `START.cmd`.


## Live Headless Chromium 156 Verification & Root-Cause Fixes (v2.1)

During real-browser visual inspection in Chromium 156 (`--use-gl=angle --use-angle=swiftshader --enable-webgl`), two graphics defects were caught and repaired before release:

1. **GLSL ES Shader Precision Mismatch (WebGL2 Link Failure -> Fixed):**
   - *Observed:* `WebGL init failed: Precisions of uniform 'uEye' differ between VERTEX and FRAGMENT shaders.` The clean fallback prevented a black viewport by switching automatically to `Software2D`, surfacing the exact link log.
   - *Root Cause:* Vertex shaders default to `highp float`, whereas the fragment shader declared `precision mediump float;`, causing strict ANGLE / GLSL ES linkers to reject shared `uniform vec3 uEye`.
   - *Fix:* Explicit `precision highp float;` added to both vertex and fragment shaders in `frontend/factory_renderer.js`.
2. **Software2D Painter's Algorithm Floor Clipping (Diagonal Split -> Fixed):**
   - *Observed:* In `Software2D` fallback mode, the two large floor-slab triangles sorted by centroid depth in front of rear walkways/markings.
   - *Fix:* Separated `Software2DBackend.draw()` into a ground pass (`maxY <= 0.025`, sorted by elevation) followed by a back-to-front elevated scene pass (`maxY > 0.025`).

### Measured Headless Chromium 156 Telemetry (`1440x900`)
- **WebGL2 (ANGLE / Vulkan 1.3.0 / SwiftShader):** `19 FPS`, `0.5 ms/frame`, `3660` triangles, `0` WebGL errors, `0` console errors.
- **Software2D Fallback (Fresh Canvas 2D):** `12 FPS`, `30.6 ms/frame`, `3798` triangles, `0` errors.
- **Verified Live Screenshots (`docs/screenshots/`):** 16 genuine `1440x900` PNG captures covering all camera presets, High Demand FIFO backlog, M2 Machine Fault, Night Shift + Sensors, Maximized viewport, Software2D fallback, Operations live telemetry trend chart, Academic R1-R8 + R3 10-seed chart + R4/R8 audit chain, Datasets, OIP Live Link & Diagnostics, and Rich Terminal UI.
- **Remaining Unverified Hardware Target:** Native Windows 11 / HP Victus RTX 3050 Ti GPU soak test remains `NOT RUN` inside the Linux container.
