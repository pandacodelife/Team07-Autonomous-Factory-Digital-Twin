# Automated Test & Verification Results

**Environment:** Linux x86_64, Python 3.11.2, pytest 9.2.0, Node.js (syntax & DOM fallback checks).  
**Command:** `PYTHONPATH=. pytest tests -v`  
**Outcome:** **16 passed, 0 failed** (2.21 s).

| Suite / Test | Status | Evidence |
|---|---|---|
| `test_academic_r1_r8.py` (9 tests) | **PASS** | Exact match on all 3 Assignment 2 scenarios (Normal, High Demand, Machine Fault), 3/3 identical repeatability, 10-seed paired policy comparison (FIFO vs SPT_PM), R4 valid/duplicate/stale/fault/physical-block validation, R6 85% vs 90% boundary, job conservation. |
| `test_runtime_api.py` (3 tests) | **PASS** | `/api/health`, `/api/state`, state machine transitions, SQLite persistence, valid CSV & JSON exports. |
| `test_live_link.py` (2 tests) | **PASS** | Loopback enforcement, 401 auth rejection, `/v1/hello`, `/v1/variables`, SSE `/v1/stream` snapshot merging, allowlisted `/v1/write`, disallowed tag rejection, clean disconnect. |
| `test_datasets.py` (1 test) | **PASS** | SHA-256 verified raw files, normalized CSVs written, AI4I 2020 (10,000 rows, PR-AUC 0.3436), Bottling (59 daily / 265 hourly rows, 45.23% eff), Workers (1,819 cycles across 8 files). |
| `test_renderer_logic.py` (1 test) | **PASS** | Simulated WebGL shader failure -> fresh `<canvas>` node created -> `Software2D` fallback active with >500 static and >100 dynamic triangles. |
| Live `uvicorn` + `terminal/tui.py --once` | **PASS** | Live clock advanced `0.212 -> 1.414 min`; TUI rendered 2,025-char Rich snapshot cleanly. |
| WCAG AA Contrast Check (`app.css`) | **PASS** | All 9 foreground/background text pairs measured `6.88:1` to `15.38:1` (threshold `>= 4.5:1`). |
| Headless Chromium Screenshot Capture | **NOT RUN** | Headless Chromium timed out in container sandbox environment. |
| Native Windows OIP Desktop Import / PLC / Jolt Physics / 30-min Soak | **NOT RUN** | Linux build sandbox has no Windows OS, RTX 3050 Ti GPU, or installed OIP desktop binary. |


## Live Browser Rendering & Screenshot Suite (Chromium 156 CDP)
- **Status:** `PASS` (16/16 live `1440x900` screenshots captured, `0` JS console errors, `0` WebGL2 shader/link errors).
- **WebGL2 Renderer:** `PASS` (`ANGLE (Google, Vulkan 1.3.0 (SwiftShader Device (Subzero) (0x0000C0DE)), SwiftShader driver)`, `19 FPS`, `0.5 ms` frame time).
- **Software2D Fallback:** `PASS` (`12 FPS`, `30.6 ms`, zero floor-sorting artifacts).
- **R4/R8 Live UI Rejection Proof:** Confirmed `PHYSICAL_CONTROL_FORBIDDEN`, `STALE_STATE_VERSION`, and `FAULT_STATE_INTERLOCK` rejections live in the Academic R4 Audit Chain table.

## Shared repository verification — 13 December 2026

The reorganized source tree passed all 22 tests (17 application tests and five shared tests) on Linux. The current command is `python -m pytest -q` from the repository root. The prior native and browser measurements above are historical release evidence. Windows operation was reported successful by Raed; detailed native desktop soak and Live Link logs are not available.
