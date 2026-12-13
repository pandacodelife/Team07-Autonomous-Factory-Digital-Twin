# System Architecture

## Single Authoritative Runtime Per Mode

```text
External Public Datasets (CC BY 4.0) --> backend/datasets.py --> data/processed/ & data/experiments/
                                                                          |
Native OIP + PLC (oip/plc/team07_factory.st) <--> Live Link v1 (127.0.0.1:5190)
                                                        |
                                                        v
                                        backend/runtime.py (RuntimeManager)
                                         ├── REFERENCE mode (reference_engine.py)
                                         ├── OIP_LIVE mode (live_link.py)
                                         ├── CommandValidator (R4/R8 + SHA-256 chain)
                                         ├── Analytics & R3 Policy Engine (analytics.py)
                                         └── SQLite WAL Persistence (database.py)
                                                        |
                                        backend/server.py (FastAPI 127.0.0.1:8000)
                                         ├── frontend/ (WebGL2/WebGL1 + Software2D HMI)
                                         └── terminal/tui.py (Rich Industrial TUI)
```

## Key Architectural Guarantees
1. **Zero Competing Simulation Engines:** Web HMI and Terminal UI read from the exact same `RuntimeManager` instance and SQLite WAL database.
2. **Explicit State Machine:** `READY`, `RUNNING`, `PAUSED`, `STOPPED`, `BLOCKED`, `FAULTED`, `RECOVERING`, `COMPLETED`.
3. **Timing Separation:** Simulation time (`sim_min`), wall-clock time (`wall_utc`), and rendering frame time (`frame_ms`) are strictly decoupled; production counts never depend on FPS.
4. **Honest Mode Isolation:** Disconnected `OIP_LIVE` returns `connected: false` and `plant: null`; it never falls back to synthetic or reference values.
5. **R8 Loopback & Virtual-Only Boundary:** Server binds strictly to `127.0.0.1:8000`; `CommandValidator` explicitly blocks physical industrial control actions.
