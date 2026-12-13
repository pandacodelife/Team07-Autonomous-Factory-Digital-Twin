"""Academic Requirements R1-R8 Automated Verification Suite."""
from __future__ import annotations

import time
import pytest

from backend.analytics import (
    run_all_reference_scenarios,
    run_paired_policy_comparison,
    run_repeatability_check,
)
from backend.command_validator import CommandValidator
from backend.reference_engine import (
    compute_worker_utilization,
    evaluate_plant_snapshot_at_time,
    run_reference_scenario,
)


def test_r1_normal_reference_exact():
    res = run_reference_scenario("normal", seed=42)
    k = res["kpis"]
    assert k["orders"] == 80
    assert k["completed"] == 79
    assert k["unfinished"] == 1
    assert k["throughput_per_hour"] == pytest.approx(9.875, abs=0.001)
    assert k["mean_waiting_min"] == pytest.approx(0.0, abs=0.01)
    assert k["mean_wip"] == pytest.approx(1.66, abs=0.01)
    assert k["m2_downtime_min"] == 0.0


def test_r1_high_demand_reference_exact():
    res = run_reference_scenario("high_demand", seed=42)
    k = res["kpis"]
    assert k["orders"] == 120
    assert k["completed"] == 79
    assert k["unfinished"] == 41
    assert k["throughput_per_hour"] == pytest.approx(9.875, abs=0.001)
    assert k["mean_waiting_min"] == pytest.approx(78.0, abs=0.01)
    assert k["mean_wip"] == pytest.approx(21.66, abs=0.01)
    assert k["m2_downtime_min"] == 0.0


def test_r1_machine_fault_reference_exact():
    res = run_reference_scenario("machine_fault", seed=42)
    k = res["kpis"]
    assert k["orders"] == 80
    assert k["completed"] == 69
    assert k["unfinished"] == 11
    assert k["throughput_per_hour"] == pytest.approx(8.625, abs=0.001)
    assert k["mean_waiting_min"] == pytest.approx(42.61, abs=0.02)
    assert k["mean_wip"] == pytest.approx(8.39, abs=0.02)
    assert k["m2_downtime_min"] == 60.0


def test_r1_all_scenarios_summary():
    summary = run_all_reference_scenarios(seed=42)
    for sid in ("normal", "high_demand", "machine_fault"):
        assert summary["scenarios"][sid]["all_reference_checks_pass"] is True


def test_r2_repeatability_three_identical_runs():
    for sid in ("normal", "high_demand", "machine_fault"):
        rep = run_repeatability_check(sid, seed=42, runs=3)
        assert rep["identical"] is True
        assert len(rep["kpis_per_run"]) == 3


def test_r3_paired_ten_seed_policy_comparison():
    comp = run_paired_policy_comparison(seeds=list(range(101, 111)))
    assert comp["seed_count"] == 10
    assert len(comp["paired_runs"]) == 10
    assert "FIFO" in comp["policies"]
    assert "SPT_PM" in comp["policies"]
    # SPT+PM should reduce mean M2 downtime on paired seeds
    assert comp["policies"]["SPT_PM"]["summary"]["downtime_mean_min"] < comp["policies"]["FIFO"]["summary"]["downtime_mean_min"]


def test_r4_and_r8_command_validation_cases():
    v = CommandValidator(max_age_sec=30.0)
    eq = {"M1": "RUNNING", "M2": "RUNNING"}

    # 1. Valid command
    d1 = v.validate(
        command_id="CMD-VALID-1", target="SIMULATION", action="pause",
        current_state_version=5, expected_state_version=5,
        mode="REFERENCE", sim_state="RUNNING", equipment_states=eq,
        issued_at_epoch=time.time(),
    )
    assert d1.accepted is True
    assert d1.reason_code == "ACCEPTED"

    # 2. Duplicate command rejected
    d2 = v.validate(
        command_id="CMD-VALID-1", target="SIMULATION", action="pause",
        current_state_version=5, expected_state_version=5,
        mode="REFERENCE", sim_state="RUNNING", equipment_states=eq,
    )
    assert d2.accepted is False
    assert d2.reason_code == "DUPLICATE_COMMAND"

    # 3. Stale state_version rejected
    d3 = v.validate(
        command_id="CMD-STALE-1", target="SIMULATION", action="start",
        current_state_version=6, expected_state_version=4,
        mode="REFERENCE", sim_state="PAUSED", equipment_states=eq,
    )
    assert d3.accepted is False
    assert d3.reason_code == "STALE_STATE_VERSION"

    # 4. Fault-state interlock rejects resume/start
    d4 = v.validate(
        command_id="CMD-FAULT-1", target="M2", action="resume",
        current_state_version=6, expected_state_version=6,
        mode="REFERENCE", sim_state="FAULTED", equipment_states={"M1": "RUNNING", "M2": "FAULTED"},
    )
    assert d4.accepted is False
    assert d4.reason_code == "FAULT_STATE_INTERLOCK"

    # 5. R8 Physical industrial control forbidden
    d5 = v.validate(
        command_id="CMD-PHYS-1", target="M2", action="plc_force_output",
        current_state_version=6, expected_state_version=6,
        mode="REFERENCE", sim_state="RUNNING", equipment_states=eq,
        params={"physical_actuation": True},
    )
    assert d5.accepted is False
    assert d5.reason_code == "PHYSICAL_CONTROL_FORBIDDEN"

    # 6. Audit chain intact
    chain = v.verify_chain()
    assert chain["valid"] is True
    assert chain["checked"] == 5


def test_r6_worker_utilization_strict_boundary():
    # Exactly 85.0% (408/480) -> NO review flag
    at_85 = compute_worker_utilization(408.0, 480.0)
    assert at_85["utilization_pct"] == 85.0
    assert at_85["review_flag"] is False

    # 90.0% (432/480) -> REVIEW flag raised
    at_90 = compute_worker_utilization(432.0, 480.0)
    assert at_90["utilization_pct"] == 90.0
    assert at_90["review_flag"] is True

    # Zero denominator handled explicitly
    zero = compute_worker_utilization(10.0, 0.0)
    assert zero["utilization_pct"] is None
    assert zero["status"] == "UNAVAILABLE_DENOMINATOR"


def test_job_conservation_and_m2_fault_preservation():
    ref = run_reference_scenario("machine_fault", seed=42)
    for t in (0.0, 10.0, 123.0, 150.0, 184.0, 300.0, 480.0):
        snap = evaluate_plant_snapshot_at_time(ref, t)
        assert snap["conservation_ok"] is True
        if 124.0 <= t < 184.0:
            assert snap["m2_faulted"] is True
            assert snap["equipment"]["M2"]["state"] == "FAULTED"
        else:
            assert snap["m2_faulted"] is False
