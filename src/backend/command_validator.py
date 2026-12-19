"""R4 & R8 Virtual Command Validation Gate with tamper-evident SHA-256 audit chain.

Validates every virtual command before execution:
- Command ID uniqueness (rejects duplicates)
- Target allowlist (rejects unknown targets or physical industrial control endpoints)
- Action allowlist (virtual simulation controls only; zero physical actuation paths)
- State version freshness (rejects stale and future expected versions)
- Command age (rejects expired commands older than max_age_sec)
- Fault-state interlock (rejects production start/resume/speed-increase on a faulted asset)
- Mode / connection check (rejects OIP_LIVE writes when Live Link is disconnected or stale)
"""
from __future__ import annotations

import copy
import hashlib
import json
import math
import time
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from typing import Any

from .config import SCENARIOS

ALLOWED_TARGETS = {"SIMULATION", "M1", "M2", "AGV1", "BUF1", "QC1", "DSP1", "RCV1"}
ALLOWED_ACTIONS = {
    "start",
    "pause",
    "resume",
    "stop",
    "reset",
    "step",
    "set_speed",
    "set_scenario",
    "set_mode",
    "inject_fault",
    "clear_fault",
    "ack_alarm",
}
FORBIDDEN_PHYSICAL_ACTIONS = {
    "plc_force_output",
    "write_physical_coil",
    "modbus_write",
    "opcua_write_node",
    "energize_actuator",
    "bypass_safety_interlock",
}


@dataclass
class CommandDecision:
    command_id: str
    target: str
    action: str
    accepted: bool
    reason_code: str
    reason: str
    state_version_at_check: int
    expected_state_version: int | None
    mode: str
    timestamp_utc: str
    prev_hash: str
    entry_hash: str
    params: dict[str, Any]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class CommandValidator:
    def __init__(self, max_age_sec: float = 30.0, *, seen_ids: set[str] | None = None) -> None:
        self.max_age_sec = max_age_sec
        self._seen_ids: set[str] = set(seen_ids or ())
        self._audit_head: str = "GENESIS"
        self._audit_anchor: str = "GENESIS"
        self._history: list[CommandDecision] = []

    def reset_audit(self) -> None:
        self._seen_ids.clear()
        self._audit_head = "GENESIS"
        self._audit_anchor = "GENESIS"
        self._history.clear()

    def _record(
        self,
        command_id: str,
        target: str,
        action: str,
        accepted: bool,
        reason_code: str,
        reason: str,
        state_version: int,
        expected_version: int | None,
        mode: str,
        params: dict[str, Any],
    ) -> CommandDecision:
        # Rejected malformed JSON must still have a serializable audit record.
        try:
            json.dumps(params, allow_nan=False)
        except (TypeError, ValueError, OverflowError, RecursionError):
            params = {"invalid_params": True}
        ts = datetime.now(timezone.utc).isoformat()
        payload = {
            "command_id": command_id,
            "target": target,
            "action": action,
            "accepted": accepted,
            "reason_code": reason_code,
            "reason": reason,
            "params": params,
            "state_version": state_version,
            "expected_version": expected_version,
            "mode": mode,
            "timestamp_utc": ts,
            "prev_hash": self._audit_head,
        }
        entry_hash = hashlib.sha256(
            json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
        ).hexdigest()
        decision = CommandDecision(
            command_id=command_id,
            target=target,
            action=action,
            accepted=accepted,
            reason_code=reason_code,
            reason=reason,
            state_version_at_check=state_version,
            expected_state_version=expected_version,
            mode=mode,
            timestamp_utc=ts,
            prev_hash=self._audit_head,
            entry_hash=entry_hash,
            params=copy.deepcopy(params),
        )
        self._audit_head = entry_hash
        self._history.append(decision)
        if len(self._history) > 500:
            self._audit_anchor = self._history[-501].entry_hash
            self._history = self._history[-500:]
        return copy.deepcopy(decision)

    def validate(
        self,
        *,
        command_id: str,
        target: str,
        action: str,
        current_state_version: int,
        expected_state_version: int | None,
        mode: str,
        sim_state: str,
        equipment_states: dict[str, str],
        oip_connected: bool = False,
        issued_at_epoch: float | None = None,
        params: dict[str, Any] | None = None,
        active_alarm_ids: set[str] | None = None,
        manual_fault_active: bool | None = None,
    ) -> CommandDecision:
        invalid_params = params is not None and not isinstance(params, dict)
        params = {"invalid_params": True} if invalid_params else dict(params or {})
        cid = str(command_id or "").strip()
        tgt = str(target or "").strip().upper()
        act = str(action or "").strip().lower()

        invalid_version = expected_state_version is not None and (
            type(expected_state_version) is not int or expected_state_version < 0
        )
        if invalid_version:
            expected_state_version = None

        if not cid or len(cid) > 64:
            return self._record(
                cid or "MISSING", tgt, act, False, "INVALID_COMMAND_ID",
                "Command ID is required and must be <= 64 characters.",
                current_state_version, expected_state_version, mode, params,
            )

        if cid in self._seen_ids:
            return self._record(
                cid, tgt, act, False, "DUPLICATE_COMMAND",
                f"Duplicate command_id '{cid}' rejected to prevent replay.",
                current_state_version, expected_state_version, mode, params,
            )

        if invalid_params:
            self._seen_ids.add(cid)
            return self._record(cid, tgt, act, False, "INVALID_PARAMS",
                "Command parameters must be a JSON object.",
                current_state_version, expected_state_version, mode, params)

        if act in FORBIDDEN_PHYSICAL_ACTIONS or params.get("physical_actuation") is True:
            self._seen_ids.add(cid)
            return self._record(
                cid, tgt, act, False, "PHYSICAL_CONTROL_FORBIDDEN",
                f"Action '{act}' violates R8 virtual-only boundary (zero physical industrial control paths).",
                current_state_version, expected_state_version, mode, params,
            )

        if tgt not in ALLOWED_TARGETS:
            self._seen_ids.add(cid)
            return self._record(
                cid, tgt, act, False, "UNKNOWN_TARGET",
                f"Target '{tgt}' is not in the virtual asset allowlist.",
                current_state_version, expected_state_version, mode, params,
            )

        if act not in ALLOWED_ACTIONS:
            self._seen_ids.add(cid)
            return self._record(
                cid, tgt, act, False, "DISALLOWED_ACTION",
                f"Action '{act}' is not in the permitted virtual action allowlist.",
                current_state_version, expected_state_version, mode, params,
            )

        if invalid_version:
            self._seen_ids.add(cid)
            return self._record(
                cid, tgt, act, False, "INVALID_STATE_VERSION",
                "Expected state version must be a non-negative integer.",
                current_state_version, expected_state_version, mode, params,
            )

        if issued_at_epoch is not None:
            try:
                if isinstance(issued_at_epoch, bool):
                    raise ValueError
                issued_at_epoch = float(issued_at_epoch)
                if not math.isfinite(issued_at_epoch):
                    raise ValueError
            except (TypeError, ValueError, OverflowError):
                self._seen_ids.add(cid)
                return self._record(
                    cid, tgt, act, False, "INVALID_ISSUE_TIME",
                    "Issue time must be a finite numeric epoch timestamp.",
                    current_state_version, expected_state_version, mode, params,
                )
            age = time.time() - issued_at_epoch
            if age < -5.0:
                self._seen_ids.add(cid)
                return self._record(
                    cid, tgt, act, False, "FUTURE_ISSUE_TIME",
                    "Issue time is more than 5 seconds ahead of the server clock.",
                    current_state_version, expected_state_version, mode, params,
                )
            if age > self.max_age_sec:
                self._seen_ids.add(cid)
                return self._record(
                    cid, tgt, act, False, "EXPIRED_COMMAND",
                    f"Command age {age:.1f}s exceeds {self.max_age_sec:.0f}s freshness window.",
                    current_state_version, expected_state_version, mode, params,
                )

        if expected_state_version is not None and expected_state_version < current_state_version:
            self._seen_ids.add(cid)
            return self._record(
                cid, tgt, act, False, "STALE_STATE_VERSION",
                f"Stale command: expected state_version={expected_state_version} < current={current_state_version}.",
                current_state_version, expected_state_version, mode, params,
            )

        if expected_state_version is not None and expected_state_version > current_state_version:
            self._seen_ids.add(cid)
            return self._record(
                cid, tgt, act, False, "FUTURE_STATE_VERSION",
                f"Future command: expected state_version={expected_state_version} > current={current_state_version}.",
                current_state_version, expected_state_version, mode, params,
            )

        # Fault-state interlock: block start/resume/set_speed on a faulted target or when system is FAULTED
        target_state = equipment_states.get(tgt, "")
        is_faulted = (target_state == "FAULTED") or (sim_state == "FAULTED")
        if is_faulted and act in {"start", "resume", "set_speed", "step"}:
            self._seen_ids.add(cid)
            return self._record(
                cid, tgt, act, False, "FAULT_STATE_INTERLOCK",
                f"Action '{act}' rejected while '{tgt}' is FAULTED. Clear/recover fault before resuming.",
                current_state_version, expected_state_version, mode, params,
            )

        # Live Link guard: never accept live OIP actuation when disconnected
        if mode == "OIP_LIVE" and act not in {"set_mode", "set_scenario"} and not oip_connected:
            self._seen_ids.add(cid)
            return self._record(
                cid, tgt, act, False, "OIP_DISCONNECTED",
                "OIP Live Link is disconnected; virtual command blocked rather than fabricating live execution.",
                current_state_version, expected_state_version, mode, params,
            )

        # Native command dispatch/acknowledgement has not been commissioned.
        # Do not report reference-side changes as successful native execution.
        if mode == "OIP_LIVE" and act != "set_mode":
            self._seen_ids.add(cid)
            return self._record(
                cid, tgt, act, False, "OIP_READ_ONLY",
                "Native OIP commands are disabled pending verified dispatch and acknowledgement; use native controls.",
                current_state_version, expected_state_version, mode, params,
            )
        if mode == "DATASET_EXPERIMENT" and act != "set_mode":
            self._seen_ids.add(cid)
            return self._record(
                cid, tgt, act, False, "DATASET_READ_ONLY",
                "Dataset experiments are offline research; switch to REFERENCE for simulation controls.",
                current_state_version, expected_state_version, mode, params,
            )

        if sim_state == "COMPLETED" and act in {"step", "pause", "stop", "inject_fault"}:
            self._seen_ids.add(cid)
            return self._record(cid, tgt, act, False, "SHIFT_COMPLETED",
                "Start or reset a new run before modifying the completed shift.",
                current_state_version, expected_state_version, mode, params)

        # Only M2 has a modeled manual fault. SIMULATION is its legacy alias.
        if act in {"inject_fault", "clear_fault"} and tgt not in {"M2", "SIMULATION"}:
            self._seen_ids.add(cid)
            return self._record(cid, tgt, act, False, "UNSUPPORTED_FAULT_TARGET",
                "Manual faults are supported only for M2.",
                current_state_version, expected_state_version, mode, params)

        if act == "clear_fault" and manual_fault_active is False:
            self._seen_ids.add(cid)
            return self._record(cid, tgt, act, False, "NO_MANUAL_FAULT",
                "No manually injected M2 fault is active; scheduled faults recover at their configured time.",
                current_state_version, expected_state_version, mode, params)
        if act == "ack_alarm":
            alarm_id = params.get("alarm_id")
            if not isinstance(alarm_id, str) or not alarm_id or (active_alarm_ids is not None and alarm_id not in active_alarm_ids):
                self._seen_ids.add(cid)
                return self._record(cid, tgt, act, False, "UNKNOWN_ALARM",
                    "Alarm acknowledgement requires an active alarm ID.",
                    current_state_version, expected_state_version, mode, params)

        # Parameter sanity checks: reject before the runtime mutates state.
        if act == "set_scenario":
            sid = params.get("scenario_id", "normal")
            if not isinstance(sid, str) or sid not in SCENARIOS:
                self._seen_ids.add(cid)
                return self._record(cid, tgt, act, False, "INVALID_SCENARIO",
                    "Scenario ID must identify a configured reference scenario.",
                    current_state_version, expected_state_version, mode, params)
            if "seed" in params and (type(params["seed"]) is not int or not -(2**63) <= params["seed"] < 2**63):
                self._seen_ids.add(cid)
                return self._record(cid, tgt, act, False, "INVALID_SEED",
                    "Seed must be a signed 64-bit integer.",
                    current_state_version, expected_state_version, mode, params)
        if act == "set_mode":
            new_mode = params.get("mode", "REFERENCE")
            if not isinstance(new_mode, str) or new_mode.upper() not in {"REFERENCE", "OIP_LIVE", "DATASET_EXPERIMENT"}:
                self._seen_ids.add(cid)
                return self._record(cid, tgt, act, False, "INVALID_MODE",
                    "Mode must be REFERENCE, OIP_LIVE or DATASET_EXPERIMENT.",
                    current_state_version, expected_state_version, mode, params)

        if act == "step":
            minutes = params.get("minutes", 1.0)
            if type(minutes) not in (int, float) or not (0.1 <= minutes <= 60.0):
                self._seen_ids.add(cid)
                return self._record(
                    cid, tgt, act, False, "INVALID_STEP_MINUTES",
                    "Step duration must be a number between 0.1 and 60 minutes.",
                    current_state_version, expected_state_version, mode, params,
                )
        if act == "set_speed":
            spd = params.get("speed")
            if type(spd) not in (int, float) or not (0.25 <= spd <= 60.0):
                self._seen_ids.add(cid)
                return self._record(
                    cid, tgt, act, False, "INVALID_SPEED",
                    "Speed multiplier must be between 0.25x and 60.0x.",
                    current_state_version, expected_state_version, mode, params,
                )

        try:
            json.dumps(params, allow_nan=False)
        except (TypeError, ValueError, OverflowError, RecursionError):
            self._seen_ids.add(cid)
            return self._record(cid, tgt, act, False, "INVALID_PARAMS",
                "Command parameters must be finite JSON values.",
                current_state_version, expected_state_version, mode, params)
        self._seen_ids.add(cid)
        return self._record(
            cid, tgt, act, True, "ACCEPTED",
            f"Virtual command '{act}' on '{tgt}' validated and accepted.",
            current_state_version, expected_state_version, mode, params,
        )

    def verify_chain(self) -> dict[str, Any]:
        prev = self._audit_anchor
        for idx, dec in enumerate(self._history):
            payload = {
                "command_id": dec.command_id,
                "target": dec.target,
                "action": dec.action,
                "accepted": dec.accepted,
                "reason_code": dec.reason_code,
                "reason": dec.reason,
                "params": dec.params,
                "state_version": dec.state_version_at_check,
                "expected_version": dec.expected_state_version,
                "mode": dec.mode,
                "timestamp_utc": dec.timestamp_utc,
                "prev_hash": prev,
            }
            expected = hashlib.sha256(
                json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
            ).hexdigest()
            if dec.prev_hash != prev or dec.entry_hash != expected:
                return {"valid": False, "checked": idx + 1, "head": self._audit_head}
            prev = dec.entry_hash
        return {"valid": prev == self._audit_head, "checked": len(self._history), "head": self._audit_head}

    def history(self, limit: int = 50) -> list[dict[str, Any]]:
        return [d.to_dict() for d in reversed(self._history[-limit:])] if limit > 0 else []
