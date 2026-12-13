# Performance Optimization & Measurements

## Optimizations Implemented
- **Static/Dynamic VBO Split:** Eliminates per-frame CPU reconstruction of static factory hall geometry.
- **Quality Profiles (`Low`, `Balanced`, `High`):** Caps `devicePixelRatio` (`1.0`, `1.5`, `2.0`) without degrading scene geometry or simulation accuracy.
- **SQLite WAL Mode + Bounded History:** Atomic transactions with automatic retention cap (2,000 snapshots/run) prevent unbounded DB growth.
- **Decoupled Simulation Clock:** 10 Hz background simulation tick thread independent of HTTP request handling and 3D render loop.

## Measured Results (Linux Build Sandbox — Python 3.11.2)
- **Backend `/api/state` Latency (100 sequential requests via FastAPI TestClient):**
  - Mean: **1.69 ms**
  - Median (p50): **1.61 ms**
  - p95: **1.88 ms**
  - Max: **5.48 ms**
- **Full Automated Test Suite (16 tests including 3 dataset pipelines):** **2.21 s**
- **Live Clock Progression Check:** Confirmed monotonic advance (`0.212 -> 1.414 min` over `1.2 s` at `2x` speed).

## Pending Target Hardware Measurements (NOT RUN)
- HP Victus (Intel i7 12th Gen / NVIDIA RTX 3050 Ti) GPU FPS, frame-time consistency, VRAM, CPU/RAM, and 30-minute Windows soak test: **NOT RUN** (build environment is headless Linux without Windows or RTX 3050 Ti).
