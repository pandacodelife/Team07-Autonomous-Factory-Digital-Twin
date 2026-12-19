# Shared tests

From the repository root:

```powershell
python -m pip install -r requirements.txt
python -m pytest -q
```

Node.js is required for the renderer tests. The suite uses temporary database and dataset directories.

| Test module | Scope |
| --- | --- |
| `test_academic_r1_r8.py` | Reference results, policy comparison, repeatability, command validation, workers |
| `test_runtime_api.py` | HTTP API, state transitions, persistence and exports |
| `test_live_link.py` | Local mocked OIP service and tag controls |
| `test_datasets.py` | Three public benchmark datasets |
| `test_renderer_logic.py` | Canvas fallback and animation continuity |
| `test_shared_release.py` | Independent capacity oracle, catalog, policy experiment, native containers and virtual-only configuration |

## 2026-12-13 — Shared release verification

- Status: 22 passed, 0 failed.
- Implemented: 17 integrated application tests and five shared checks.
- Tests: reference calculations, policy reproducibility, API, virtual command validation, dataset processing, rendering fallback, native container integrity.
- Blockers: native desktop Live Link, timed soak and full keyboard evaluation are not covered by this suite.
- Next: rerun in the final Windows checkout.

 Re-run after installing dependencies. Windows operation was reported successful by Raed. Native scripted tests are documented in [factory verification](../factory/engineering/VERIFICATION.md).

## 2026-12-19 — A5/A6 regression checks

- `test_a5_validator_regressions.py`: audit rollover, tamper detection, state versions, timestamps and invalid step values.
- `test_a5_runtime_regressions.py`: HTTP rejection audit and unchanged state, manual fault clock hold and recovery.
- `test_a6_kpi_integration.py`: independent event-based KPI agreement across reference scenarios, fault boundaries, run reset and live-mode separation.
- Shared suite: 77 passed. Selected Alaa tests: 51 passed and 10 subtests passed, including the five known-issue cases with expected-failure decorators removed **only in temporary test copies**. Alaa's tracked tests are unchanged; their decorators need to be removed by their owner after review.
- JavaScript syntax check: `node --check src/frontend/app.js` passed.
- Not verified here: Windows desktop operation, browser visual walkthrough, real OIP Live Link telemetry.
