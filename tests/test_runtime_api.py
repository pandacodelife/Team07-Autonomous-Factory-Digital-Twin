"""FastAPI Runtime API, State Machine, SQLite Persistence, and Export Tests."""
from __future__ import annotations

import csv
import io
from pathlib import Path

from fastapi.testclient import TestClient

from backend.database import RuntimeDatabase
from backend.runtime import RuntimeManager
from backend.server import create_app


def _make_client(tmp_path: Path) -> TestClient:
    db = RuntimeDatabase(db_path=tmp_path / "test_runtime.db")
    rt = RuntimeManager(db=db)
    app = create_app(runtime=rt)
    return TestClient(app)


def test_health_and_state(tmp_path: Path):
    with _make_client(tmp_path) as client:
        r = client.get("/api/health")
        assert r.status_code == 200
        body = r.json()
        assert body["status"] == "ok"
        assert body["physical_control_enabled"] is False
        assert body["bind_host"] == "127.0.0.1"

        st = client.get("/api/state").json()
        assert st["mode"] == "REFERENCE"
        assert st["plant"]["conservation_ok"] is True


def test_state_machine_and_command_validation(tmp_path: Path):
    with _make_client(tmp_path) as client:
        st0 = client.get("/api/state").json()
        v0 = st0["state_version"]

        # Pause
        r1 = client.post("/api/commands", json={"action": "pause", "expected_state_version": v0}).json()
        assert r1["decision"]["accepted"] is True
        assert r1["state"]["sim_state"] == "PAUSED"

        # Step +5 min while paused
        v1 = r1["state"]["state_version"]
        t1 = r1["state"]["sim_min"]
        r2 = client.post("/api/commands", json={"action": "step", "expected_state_version": v1, "params": {"minutes": 5.0}}).json()
        assert r2["decision"]["accepted"] is True
        assert r2["state"]["sim_min"] >= t1 + 4.9

        # Stale command rejected
        r3 = client.post("/api/commands", json={"action": "start", "expected_state_version": 0}).json()
        assert r3["decision"]["accepted"] is False
        assert r3["decision"]["reason_code"] == "STALE_STATE_VERSION"

        # Inject fault then try to resume -> blocked by fault interlock
        v2 = r2["state"]["state_version"]
        r4 = client.post("/api/commands", json={"action": "inject_fault", "target": "M2", "expected_state_version": v2}).json()
        assert r4["decision"]["accepted"] is True
        v3 = r4["state"]["state_version"]
        r5 = client.post("/api/commands", json={"action": "resume", "target": "M2", "expected_state_version": v3}).json()
        assert r5["decision"]["accepted"] is False
        assert r5["decision"]["reason_code"] == "FAULT_STATE_INTERLOCK"

        # Clear fault and reset
        r6 = client.post("/api/commands", json={"action": "clear_fault", "target": "M2", "expected_state_version": v3}).json()
        assert r6["decision"]["accepted"] is True
        r7 = client.post("/api/commands", json={"action": "reset", "expected_state_version": r6["state"]["state_version"]}).json()
        assert r7["state"]["sim_min"] == 0.0
        assert r7["state"]["sim_state"] == "READY"


def test_exports_csv_and_json(tmp_path: Path, isolate_dataset_outputs):
    with _make_client(tmp_path) as client:
        csv_resp = client.get("/api/export/report.csv")
        assert csv_resp.status_code == 200
        rows = list(csv.DictReader(io.StringIO(csv_resp.text)))
        assert len(rows) == 3
        assert {r["scenario_id"] for r in rows} == {"normal", "high_demand", "machine_fault"}
        assert all(r["matches_assignment2_reference"] == "True" for r in rows)

        json_resp = client.get("/api/export/report.json")
        assert json_resp.status_code == 200
        data = json_resp.json()
        assert data["academic_verification"]["r2_repeatability"]["identical"] is True
        assert data["academic_verification"]["r8_physical_control_paths"] == 0
