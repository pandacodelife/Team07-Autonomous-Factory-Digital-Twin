# Initial simulation data contract (Raed R1)

Source: Assignment 2, section 6, two-machine reference example. Inputs are assumed, not factory measurements.

- `scenario_id`, `factory_id`, `horizon_min`, `seed`, `policy`, processing durations and arrival interval identify each scenario.
- Time is integer minutes. Arrivals occur in `[0, horizon)`. Completions at the horizon count. FIFO, initially empty, one job per machine, unlimited queues.
- The first model has two machines (M1 then M2). M2 has an optional single fault interval; interrupted processing will resume after repair. No workers, transport or stochastic arrivals in this reference model. The seed is retained for future stochastic extensions.
- An event will contain `run_id`, `event_id`, `time_min`, `sequence`, `event_type`, `job_id`, `resource_id` and `state_version`. Job IDs are fictional. Each run ID is unique; identical runs may have different IDs but the event content and metrics should match.
- Run results will include scenario metadata, events and final machine/queue state. The analytics interface is provisional until agreed with Alaa and Eymen.

Run the initial input tests from the repository root using PowerShell:

```powershell
$env:PYTHONPATH = 'members/Raed_Shabana/src'
python -m unittest discover -s members/Raed_Shabana/tests -v
```
