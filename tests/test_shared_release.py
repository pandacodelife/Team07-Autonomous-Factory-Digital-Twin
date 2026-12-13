"""Cross-check the shared catalog against independent calculations and the integrated source."""
from __future__ import annotations
import json
from pathlib import Path
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "src"
sys.path.insert(0, str(APP))
from backend.analytics import run_all_reference_scenarios, run_paired_policy_comparison
from backend.reference_engine import run_reference_scenario


def independent_completed(arrival_interval, fault=False):
    """Independent deterministic two-machine finish-time oracle."""
    m1_end = m2_end = 0
    completed = 0
    for arrival in range(0, 480, arrival_interval):
        m1_end = max(m1_end, arrival) + 4
        start = max(m1_end, m2_end)
        if fault and 124 <= start < 184:
            start = 184
        m2_end = start + 6
        if fault and start < 124 < m2_end:
            m2_end += 60
        completed += m2_end <= 480
    return completed


def test_independent_capacity_oracle():
    for scenario, interval, fault in [("normal", 6, False), ("high_demand", 4, False), ("machine_fault", 6, True)]:
        actual = run_reference_scenario(scenario, seed=42)["kpis"]
        assert actual["completed"] == independent_completed(interval, fault)
        assert actual["orders"] == len(range(0, 480, interval))
        assert actual["completed"] + actual["unfinished"] == actual["orders"]
        assert actual["throughput_per_hour"] == actual["completed"] / 8


def test_shared_catalog_matches_engine():
    data = json.loads((ROOT / "src/dataset.json").read_text(encoding="utf-8"))
    assert data["status"] == "reference_fixture_catalog"
    assert data["time_unit"] == "minute"
    measured = run_all_reference_scenarios(42)["scenarios"]
    for entry in data["records"]["runs"]:
        actual = measured[entry["scenario_id"]]
        assert entry["mode"] == "REFERENCE"
        assert entry["seed"] == 42
        assert entry["kpis"] == actual["kpis"]
        assert len(entry["jobs"]) == actual["kpis"]["orders"]
    assert {r["scenario_id"] for r in data["records"]["runs"]} == set(measured)


def test_paired_experiment_reproduces():
    data = json.loads((ROOT / "src/dataset.json").read_text(encoding="utf-8"))
    saved = data["records"]["decisions"][0]["result"]
    fresh = run_paired_policy_comparison(saved["seeds"])
    assert len(set(saved["seeds"])) >= 10
    assert saved == fresh
    runs = fresh["paired_runs"]
    assert abs(sum(r["delta_completed"] for r in runs) / len(runs) - fresh["paired_delta_spt_pm_minus_fifo"]["completed_mean_delta"]) < 0.011


def test_native_projects_present_and_readable():
    # Container integrity only: does not claim native physics or desktop verification.
    for name in ("normal", "high-demand", "machine-fault", "AGV-commissioning"):
        project = ROOT / "factory" / "native" / f"Team07-{name}.oip"
        assert project.is_file()
        with zipfile.ZipFile(project) as archive:
            assert archive.testzip() is None
            assert archive.namelist()


def test_virtual_only_configuration():
    from backend.config import API_HOST
    assert API_HOST == "127.0.0.1"
    settings = (APP / "config/settings.example.toml").read_text(encoding="utf-8")
    assert 'physical_control_enabled = false' in settings
