# Simulation data contracts

## Original member prototype

The original two-station model uses integer minutes, FIFO, an initially empty line and one job per machine. Arrivals occur before the horizon; completions at the horizon count. Scenario IDs: `normal`, `high_demand`, `machine_fault`. Seed, arrival jitter and dedicated workers are optional validated inputs.

Events include `run_id`, `event_id`, `time_min`, `sequence`, `event_type`, `job_id`, `resource_id`, `state_version`. Run results contain `scenario`, `summary`, `state`, `events`. The API exposes saved runs, replay by minute and CSV/JSON exports. The dedicated operator review threshold is strictly greater than 85%.

## Final integrated release

The release has a different API contract, exposed by `../../../src/backend/server.py` (relative to this file). `RuntimeManager` is the shared state authority for the browser and terminal clients. The reference model and native OIP mode are separate; disconnected OIP telemetry is not replaced by reference data.

| Interface | Contract |
|---|---|
| `/api/health` | Status, mode, simulation state, version, physical-control flag |
| `/api/state` | Current runtime snapshot, equipment and worker data |
| `/api/scenarios` | Reference scenario definitions |
| `/api/commands` | Virtual command, target, expected state version, parameters; accepted/rejected result |

Time is measured in simulation minutes, with wall-clock timestamps separately identified. No physical machine control path is part of the project.

See [architecture](../../../src/docs/ARCHITECTURE.md) and the final application's tests for exact field definitions.
