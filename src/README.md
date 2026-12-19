# Shared application source

- `backend/`: FastAPI server, runtime, reference engine, analytics, SQLite and virtual commands.
- `frontend/`: browser HMI and 3D renderer.
- `terminal/`: local terminal monitor.
- `config/`: factory scenarios, resource and tag configuration.
- `data/`: public datasets, licenses and experiment results.
- `dataset.json`: reproducible reference results and policy comparison.
- `oip/`: application-side OIP interface and virtual control definitions.
- `docs/`: architecture, verification and dashboard screenshots.

Native factory projects are in [factory/](../factory/). Run instructions are in the [repository README](../README.md).

## A5 and A6 integration

The command gate rejects invalid step durations, invalid timestamps, invalid or future state versions, and preserves audit verification across the 500-entry history window. A manually injected M2 fault holds the reference simulation clock until cleared; the scheduled fault scenario still advances simulation time to model its repair interval.

`GET /api/kpi/report` exposes the current run's A6 report with `run_id`, `mode`, `source`, `available`, and `report`. The report also appears in `GET /api/state` and the JSON evidence export. Its schema is unchanged from Alaa's `kpi_interface.py`; the adapter converts the reference job schedule to A6 events, including preemption and recovery when applicable. Keep the full repository checkout, including `members/Alaa_Nassief/src`, when launching the application.

The dashboard uses A6 for cumulative completed orders, throughput, mean WIP, mean wait and M2 downtime. Instantaneous WIP and FIFO backlog still come from the plant snapshot. At minute zero, the report is unavailable because its denominator must be positive. Before the first completion, A6 returns null mean wait (displayed as N/A). The reference worker panel retains the existing W1/W2/W3 model; A6 reports one operator per machine, so W3 has no A6 counterpart. In dataset experiment mode the state still represents reference playback; the A6 source is labelled accordingly. The A6 report is unavailable in OIP_LIVE until compatible live events are available, rather than reusing reference results.
