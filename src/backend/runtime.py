"""Single shared authoritative RuntimeManager for TEAM07 Autonomous Factory Digital Twin.

Guarantees:
- One authoritative state per operating mode: REFERENCE | OIP_LIVE | DATASET_EXPERIMENT.
- Consistent simulation state machine: READY | RUNNING | PAUSED | STOPPED | BLOCKED | FAULTED | RECOVERING | COMPLETED.
- Strict separation of simulation time, wall-clock time, and rendering frame time.
- Every state change passes through CommandValidator (R4/R8) and is recorded in SQLite.
- Disconnected OIP Live Link is NEVER silently replaced by reference or synthetic telemetry.
"""
from __future__ import annotations

import threading
import time
import uuid
from datetime import datetime, timezone
from typing import Any

from .analytics import (
    generate_operational_recommendations,
    run_all_reference_scenarios,
    run_paired_policy_comparison,
    run_repeatability_check,
)
from .command_validator import CommandValidator
from .config import SCENARIOS
from .database import RuntimeDatabase
from .datasets import run_all_dataset_experiments
from .live_link import OipLiveLinkClient
from .kpi_adapter import reference_events, reference_kpi_report
from .reference_engine import evaluate_plant_snapshot_at_time, run_reference_scenario


class RuntimeManager:
    def __init__(self, db: RuntimeDatabase | None = None) -> None:
        self._lock = threading.RLock()
        self.db = db or RuntimeDatabase()
        self.validator = CommandValidator(max_age_sec=30.0, seen_ids=self.db.known_command_ids())
        self.live_link = OipLiveLinkClient()

        self.mode: str = "REFERENCE"  # REFERENCE | OIP_LIVE | DATASET_EXPERIMENT
        self.scenario_id: str = "normal"
        self.seed: int = 42
        self.sim_state: str = "RUNNING"  # Start active so the factory visibly operates out-of-the-box
        self.speed: float = 2.0  # 2.0 virtual minutes per real second (smooth visible production flow)
        self.sim_min: float = 0.0
        self.state_version: int = 1
        self.run_id: str = f"RUN-{uuid.uuid4().hex[:8].upper()}"
        self._event_seq: int = 0
        self._last_wall_tick: float = time.monotonic()
        self._last_snapshot_sim_min: float = -1.0
        self._manual_m2_fault: bool = False
        self._acknowledged_alarms: set[str] = set()
        self._dataset_cache: dict[str, Any] | None = None
        self._dataset_lock = threading.Lock()

        self._ref_result: dict[str, Any] = run_reference_scenario(self.scenario_id, seed=self.seed)
        self._kpi_events = reference_events(self._ref_result)
        self.db.create_run(self.run_id, self.mode, self.scenario_id, self.seed, SCENARIOS[self.scenario_id])
        self.db.update_run_state(self.run_id, self.sim_state)
        self._log_event("RUN_INITIALIZED", None, "INFO", f"Initialized {self.mode} run ({self.scenario_id}, seed={self.seed}).")

        self._shutdown_lock = threading.Lock()
        self._closed = False
        self._stop_bg = threading.Event()
        self._bg_thread = threading.Thread(target=self._clock_loop, name="team07-sim-clock", daemon=True)
        self._bg_thread.start()

    def _new_run(self, *, mode: str, scenario: str, seed: int, state: str) -> None:
        """Close the previous run and reset all run-scoped state under the runtime lock."""
        if self.sim_state != "COMPLETED":
            self.db.update_run_state(self.run_id, "STOPPED")
        self.mode, self.scenario_id, self.seed = mode, scenario, seed
        self.sim_state = state
        self.sim_min = 0.0
        self._manual_m2_fault = False
        self._acknowledged_alarms.clear()
        self._event_seq = 0
        self._last_snapshot_sim_min = -1.0
        self._last_wall_tick = time.monotonic()
        self.run_id = f"RUN-{uuid.uuid4().hex[:8].upper()}"
        if mode == "REFERENCE":
            self._ref_result = run_reference_scenario(scenario, seed=seed)
            self._kpi_events = reference_events(self._ref_result)
        self.db.create_run(self.run_id, mode, scenario, seed, SCENARIOS[scenario] if mode == "REFERENCE" else {})
        self.db.update_run_state(self.run_id, state)

    def _log_event(self, event_type: str, equipment_id: str | None, severity: str, message: str, payload: dict[str, Any] | None = None) -> None:
        self._event_seq += 1
        self.db.record_event(self.run_id, self._event_seq, round(self.sim_min, 2), event_type, equipment_id, severity, message, payload)

    def _clock_loop(self) -> None:
        while not self._stop_bg.wait(0.1):
            with self._lock:
                now = time.monotonic()
                dt = min(0.5, max(0.0, now - self._last_wall_tick))
                self._last_wall_tick = now
                if self.mode == "REFERENCE" and self.sim_state == "RUNNING" and not self._manual_m2_fault:
                    horizon = float(self._ref_result["horizon_min"])
                    # Advance sim_min: speed=1.0 -> 0.5 sim min/sec (30x real-time for observable cycles)
                    delta_min = dt * self.speed * 0.5
                    self.sim_min = min(horizon, self.sim_min + delta_min)
                    if self.sim_min >= horizon - 1e-6:
                        self.sim_min = horizon
                        self.sim_state = "COMPLETED"
                        self.state_version += 1
                        self.db.update_run_state(self.run_id, "COMPLETED")
                        self._log_event("SHIFT_COMPLETED", None, "INFO", f"Shift completed at {horizon:.0f} min.")
                    # Record periodic snapshot every 2.0 sim minutes
                    if self.sim_min - self._last_snapshot_sim_min >= 2.0 or self.sim_state == "COMPLETED":
                        snap = evaluate_plant_snapshot_at_time(self._ref_result, self.sim_min)
                        self.db.record_snapshot(self.run_id, self.state_version, snap)
                        self._last_snapshot_sim_min = self.sim_min

    def shutdown(self) -> None:
        with self._shutdown_lock:
            if self._closed:
                return
            self._stop_bg.set()
            self._bg_thread.join()
            with self._lock:
                self.live_link.disconnect()
                if self.sim_state != "COMPLETED":
                    self.db.update_run_state(self.run_id, "STOPPED")
                self.db.close()
                self._closed = True

    def get_state(self) -> dict[str, Any]:
        with self._lock:
            wall_utc = datetime.now(timezone.utc).isoformat()
            oip_status = self.live_link.status()

            if self.mode == "OIP_LIVE":
                if not oip_status["connected"]:
                    return {
                        "mode": "OIP_LIVE",
                        "kpi_report": None,
                        "kpi_report_source": None,
                        "run_id": self.run_id,
                        "scenario_id": self.scenario_id,
                        "seed": self.seed,
                        "sim_state": "STOPPED",
                        "state_version": self.state_version,
                        "wall_utc": wall_utc,
                        "sim_min": None,
                        "horizon_min": 480.0,
                        "speed": self.speed,
                        "connected": False,
                        "oip_live_link": oip_status,
                        "plant": None,
                        "recommendations": [{
                            "id": "REC-OIP-OFFLINE",
                            "priority": "WARNING",
                            "title": "OIP Live Link disconnected — no live telemetry available",
                            "rationale": oip_status["last_error"] or "Start Open Industry Project on 127.0.0.1:5190 and configure TEAM07_OIP_TOKEN.",
                            "traceable_inputs": {"base_url": oip_status["base_url"], "connected": False},
                        }],
                        "physical_control_enabled": False,
                    }
                return {
                    "mode": "OIP_LIVE",
                    "kpi_report": None,
                    "kpi_report_source": None,
                    "run_id": self.run_id,
                    "scenario_id": self.scenario_id,
                    "seed": self.seed,
                    "sim_state": "MONITORING",
                    "state_version": self.state_version,
                    "wall_utc": wall_utc,
                    "sim_min": oip_status["snapshot"].get("SimTimeMin"),
                    "horizon_min": 480.0,
                    "speed": self.speed,
                    "connected": True,
                    "oip_live_link": oip_status,
                    "plant": None,  # raw tags are not a verified normalized plant snapshot
                    "recommendations": [],
                    "physical_control_enabled": False,
                }

            if self.mode == "DATASET_EXPERIMENT":
                return {
                    "mode": self.mode, "run_id": self.run_id,
                    "scenario_id": self.scenario_id, "seed": self.seed,
                    "sim_state": "READY", "state_version": self.state_version,
                    "wall_utc": wall_utc, "sim_min": None, "horizon_min": None,
                    "speed": self.speed, "connected": False, "clock_running": False,
                    "oip_live_link": oip_status, "plant": None,
                    "kpi_report": None, "kpi_report_source": None,
                    "recommendations": [], "physical_control_enabled": False,
                }

            # REFERENCE mode only
            plant = evaluate_plant_snapshot_at_time(self._ref_result, self.sim_min)
            if self._manual_m2_fault:
                plant["m2_faulted"] = True
                plant["equipment"]["M2"]["state"] = "FAULTED"
                plant["equipment"]["M2"]["phase"] = "MANUAL_FAULT_HELD"
                plant["alarms"].append({
                    "id": "ALM-M2-MANUAL-FAULT",
                    "severity": "CRITICAL",
                    "equipment_id": "M2",
                    "message": "Manual virtual M2 fault interlock active; clear fault to resume.",
                    "sim_min": round(self.sim_min, 2),
                })

            # Filter acknowledged alarms
            for a in plant["alarms"]:
                a["acknowledged"] = a["id"] in self._acknowledged_alarms

            effective_state = "FAULTED" if self._manual_m2_fault else (
                "FAULTED" if plant["m2_faulted"] and self.sim_state == "RUNNING" else self.sim_state
            )
            recs = generate_operational_recommendations(plant, self.scenario_id)
            report = reference_kpi_report(self._ref_result, self.sim_min, self.run_id,
                                          events=self._kpi_events)

            return {
                "mode": self.mode,
                "run_id": self.run_id,
                "scenario_id": self.scenario_id,
                "scenario_name": SCENARIOS[self.scenario_id]["name"],
                "seed": self.seed,
                "sim_state": effective_state,
                "clock_running": self.sim_state == "RUNNING" and not self._manual_m2_fault,
                "manual_m2_fault": self._manual_m2_fault,
                "state_version": self.state_version,
                "wall_utc": wall_utc,
                "sim_min": plant["sim_min"],
                "horizon_min": plant["horizon_min"],
                "speed": self.speed,
                "connected": True,
                "oip_live_link": oip_status,
                "plant": plant,
                "kpi_report": report,
                "kpi_report_source": "A6_REFERENCE_EVENTS",
                "shift_reference_kpis": self._ref_result["kpis"],
                "expected_reference": self._ref_result["expected_reference"],
                "recommendations": recs,
                "physical_control_enabled": False,
            }

    def execute_command(
        self,
        *,
        command_id: str | None = None,
        target: str = "SIMULATION",
        action: str,
        expected_state_version: int | None = None,
        issued_at_epoch: float | None = None,
        params: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        with self._lock:
            cid = f"CMD-{uuid.uuid4().hex[:10].upper()}" if command_id is None else command_id
            params = {} if params is None else params
            oip_status = self.live_link.status()
            plant = evaluate_plant_snapshot_at_time(self._ref_result, self.sim_min)
            eq_states = {k: v["state"] for k, v in plant["equipment"].items()}
            if self._manual_m2_fault:
                eq_states["M2"] = "FAULTED"
            effective_sim_state = "FAULTED" if self._manual_m2_fault else self.sim_state
            if self.mode != "REFERENCE":
                eq_states = {}
                effective_sim_state = "READY"

            decision = self.validator.validate(
                command_id=cid,
                target=target,
                action=action,
                current_state_version=self.state_version,
                expected_state_version=expected_state_version,
                mode=self.mode,
                sim_state=effective_sim_state,
                equipment_states=eq_states,
                oip_connected=oip_status["connected"],
                issued_at_epoch=issued_at_epoch,
                params=params,
                active_alarm_ids={alarm["id"] for alarm in plant["alarms"]} |
                    ({"ALM-M2-MANUAL-FAULT"} if self._manual_m2_fault else set()),
                manual_fault_active=self._manual_m2_fault,
            )
            dec_dict = decision.to_dict()
            self.db.record_command(self.run_id, dec_dict)

            if not decision.accepted:
                self._log_event("COMMAND_REJECTED", target, "WARNING", decision.reason, {"command_id": cid, "reason_code": decision.reason_code})
                return {"decision": dec_dict, "executed": False, "state": self.get_state()}

            # Apply validated virtual action
            act = action.strip().lower()
            if act in ("start", "resume"):
                if self.sim_state == "COMPLETED":
                    self._new_run(mode=self.mode, scenario=self.scenario_id, seed=self.seed, state="RUNNING")
                self.sim_state = "RUNNING"
                self._last_wall_tick = time.monotonic()
                self.state_version += 1
                self.db.update_run_state(self.run_id, "RUNNING")
                self._log_event("SIM_STARTED", target, "INFO", f"Simulation {act}ed at {self.sim_min:.2f} min.")
            elif act == "pause":
                self.sim_state = "PAUSED"
                self.state_version += 1
                self.db.update_run_state(self.run_id, "PAUSED")
                self._log_event("SIM_PAUSED", target, "INFO", f"Simulation paused at {self.sim_min:.2f} min.")
            elif act == "stop":
                self.sim_state = "STOPPED"
                self.state_version += 1
                self.db.update_run_state(self.run_id, "STOPPED")
                self._log_event("SIM_STOPPED", target, "INFO", f"Simulation stopped at {self.sim_min:.2f} min.")
            elif act == "reset":
                self._new_run(mode=self.mode, scenario=self.scenario_id, seed=self.seed, state="READY")
                self.state_version += 1
                self._log_event("SIM_RESET", target, "INFO", f"Simulation reset to initial state ({self.scenario_id}).")
            elif act == "step":
                step_min = float(params.get("minutes", 1.0))
                horizon = float(self._ref_result["horizon_min"])
                previous_min = self.sim_min
                self.sim_min = min(horizon, self.sim_min + step_min)
                self.state_version += 1
                if self.sim_min >= horizon - 1e-6:
                    self.sim_min = horizon
                    self.sim_state = "COMPLETED"
                    self.db.update_run_state(self.run_id, "COMPLETED")
                    self._log_event("SHIFT_COMPLETED", None, "INFO", f"Shift completed at {horizon:.0f} min.")
                snap = evaluate_plant_snapshot_at_time(self._ref_result, self.sim_min)
                self.db.record_snapshot(self.run_id, self.state_version, snap)
                self._last_snapshot_sim_min = self.sim_min
                self._log_event("SIM_STEP", target, "INFO", f"Stepped +{self.sim_min - previous_min:.1f} min to {self.sim_min:.2f} min.")
            elif act == "set_speed":
                self.speed = float(params["speed"])
                self.state_version += 1
                self._log_event("SPEED_CHANGED", target, "INFO", f"Simulation speed set to {self.speed}x.")
            elif act == "set_scenario":
                sid = str(params.get("scenario_id", "normal"))
                self._new_run(mode=self.mode, scenario=sid, seed=params.get("seed", self.seed), state="RUNNING")
                self.state_version += 1
                self._log_event("SCENARIO_CHANGED", target, "INFO", f"Switched to scenario '{sid}' (seed={self.seed}).")
            elif act == "set_mode":
                new_mode = str(params.get("mode", "REFERENCE")).upper()
                if new_mode != self.mode:
                    self._new_run(mode=new_mode, scenario=self.scenario_id, seed=self.seed, state="READY")
                    self.state_version += 1
                    self._log_event("MODE_CHANGED", target, "INFO", f"Operating mode switched to {new_mode}.")
            elif act == "inject_fault":
                self._acknowledged_alarms.discard("ALM-M2-MANUAL-FAULT")
                self._manual_m2_fault = True
                self.state_version += 1
                self._log_event("FAULT_INJECTED", "M2", "CRITICAL", "Manual virtual fault injected on M2 Assembly.")
            elif act == "clear_fault":
                self._manual_m2_fault = False
                self._last_wall_tick = time.monotonic()
                self.state_version += 1
                self._log_event("FAULT_CLEARED", "M2", "INFO", "Manual virtual fault cleared on M2 Assembly.")
            elif act == "ack_alarm":
                aid = str(params.get("alarm_id", ""))
                if aid:
                    self._acknowledged_alarms.add(aid)
                self.state_version += 1
                self._log_event("ALARM_ACK", target, "INFO", f"Acknowledged alarm {aid}.")

            return {"decision": dec_dict, "executed": True, "state": self.get_state()}

    def get_history(self, limit: int = 120) -> dict[str, Any]:
        with self._lock:
            return {"run_id": self.run_id, "history": self.db.get_history(self.run_id, limit)}

    def get_events(self, limit: int = 50) -> dict[str, Any]:
        with self._lock:
            return {"run_id": self.run_id, "events": self.db.get_events(self.run_id, limit)}

    def get_command_history(self, limit: int = 50) -> dict[str, Any]:
        with self._lock:
            return {"chain": self.validator.verify_chain(), "commands": self.validator.history(limit)}

    def get_export_snapshot(self) -> dict[str, Any]:
        with self._lock:
            return {"current_state": self.get_state(),
                    "command_audit": self.validator.history(100),
                    "events": self.db.get_events(self.run_id, 100)}

    def get_datasets(self, refresh: bool = False) -> dict[str, Any]:
        with self._dataset_lock:
            if self._dataset_cache is None or refresh:
                # Live API refreshes must not overwrite committed research artifacts.
                self._dataset_cache = run_all_dataset_experiments(output_root=self.db.db_path.parent / "dataset_cache")
            return self._dataset_cache

    def get_academic_summary(self) -> dict[str, Any]:
        return {
            "r1_scenarios": run_all_reference_scenarios(seed=self.seed),
            "r2_repeatability": run_repeatability_check("normal", seed=self.seed, runs=3),
            "r3_policy_comparison": run_paired_policy_comparison(),
            "r4_audit_chain": self.validator.verify_chain(),
            "r8_physical_control_paths": 0,
        }
