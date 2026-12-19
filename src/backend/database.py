"""SQLite persistence layer for TEAM07 shared runtime (WAL mode, atomic transactions, bounded history)."""
from __future__ import annotations

import json
import sqlite3
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .config import DB_PATH


class RuntimeDatabase:
    def __init__(self, db_path: Path = DB_PATH) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._conn = sqlite3.connect(str(self.db_path), check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._init_schema()

    def _init_schema(self) -> None:
        with self._lock, self._conn:
            self._conn.execute("PRAGMA journal_mode=WAL;")
            self._conn.execute("PRAGMA synchronous=NORMAL;")
            self._conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS runs (
                    run_id TEXT PRIMARY KEY,
                    mode TEXT NOT NULL,
                    scenario_id TEXT NOT NULL,
                    seed INTEGER NOT NULL,
                    started_utc TEXT NOT NULL,
                    ended_utc TEXT,
                    state TEXT NOT NULL,
                    config_json TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS kpi_snapshots (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    run_id TEXT NOT NULL,
                    state_version INTEGER NOT NULL,
                    sim_min REAL NOT NULL,
                    recorded_utc TEXT NOT NULL,
                    completed INTEGER NOT NULL,
                    unfinished INTEGER NOT NULL,
                    wip_current INTEGER NOT NULL,
                    throughput_per_hour REAL NOT NULL,
                    mean_waiting_min REAL NOT NULL,
                    m2_downtime_min REAL NOT NULL,
                    fifo_backlog INTEGER NOT NULL
                );
                CREATE TABLE IF NOT EXISTS events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    run_id TEXT NOT NULL,
                    seq INTEGER NOT NULL,
                    sim_min REAL NOT NULL,
                    recorded_utc TEXT NOT NULL,
                    event_type TEXT NOT NULL,
                    equipment_id TEXT,
                    severity TEXT NOT NULL,
                    message TEXT NOT NULL,
                    payload_json TEXT
                );
                CREATE TABLE IF NOT EXISTS command_audit (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    command_id TEXT NOT NULL,
                    run_id TEXT NOT NULL,
                    recorded_utc TEXT NOT NULL,
                    target TEXT NOT NULL,
                    action TEXT NOT NULL,
                    accepted INTEGER NOT NULL,
                    reason_code TEXT NOT NULL,
                    reason TEXT NOT NULL,
                    state_version INTEGER NOT NULL,
                    entry_hash TEXT NOT NULL,
                    decision_json TEXT
                );
                CREATE INDEX IF NOT EXISTS idx_snapshots_run ON kpi_snapshots(run_id, id DESC);
                CREATE INDEX IF NOT EXISTS idx_events_run ON events(run_id, id DESC);
                """
            )

            # Upgrade older databases without losing historical audit decisions.
            columns = {row[1] for row in self._conn.execute("PRAGMA table_info(command_audit)")}
            if "decision_json" not in columns:
                self._conn.execute("BEGIN IMMEDIATE")
                self._conn.execute("ALTER TABLE command_audit RENAME TO command_audit_legacy")
                self._conn.execute("""CREATE TABLE command_audit (
                    id INTEGER PRIMARY KEY AUTOINCREMENT, command_id TEXT NOT NULL,
                    run_id TEXT NOT NULL, recorded_utc TEXT NOT NULL, target TEXT NOT NULL,
                    action TEXT NOT NULL, accepted INTEGER NOT NULL, reason_code TEXT NOT NULL,
                    reason TEXT NOT NULL, state_version INTEGER NOT NULL, entry_hash TEXT NOT NULL,
                    decision_json TEXT)""")
                self._conn.execute("""INSERT INTO command_audit
                    (id, command_id, run_id, recorded_utc, target, action, accepted, reason_code, reason, state_version, entry_hash)
                    SELECT id, command_id, run_id, recorded_utc, target, action, accepted, reason_code, reason, state_version, entry_hash
                    FROM command_audit_legacy""")
                self._conn.execute("DROP TABLE command_audit_legacy")
            self._conn.execute("CREATE INDEX IF NOT EXISTS idx_command_id ON command_audit(command_id)")

    def create_run(self, run_id: str, mode: str, scenario_id: str, seed: int, config: dict[str, Any]) -> None:
        now = datetime.now(timezone.utc).isoformat()
        with self._lock, self._conn:
            self._conn.execute(
                "INSERT INTO runs(run_id, mode, scenario_id, seed, started_utc, state, config_json) "
                "VALUES (?, ?, ?, ?, ?, 'READY', ?)",
                (run_id, mode, scenario_id, seed, now, json.dumps(config)),
            )

    def update_run_state(self, run_id: str, state: str) -> None:
        ended = datetime.now(timezone.utc).isoformat() if state in ("STOPPED", "COMPLETED") else None
        with self._lock, self._conn:
            self._conn.execute(
                "UPDATE runs SET state = ?, ended_utc = ? WHERE run_id = ?",
                (state, ended, run_id),
            )

    def get_run(self, run_id: str) -> dict[str, Any] | None:
        with self._lock:
            row = self._conn.execute("SELECT * FROM runs WHERE run_id = ?", (run_id,)).fetchone()
            return dict(row) if row else None

    def record_snapshot(self, run_id: str, state_version: int, snap: dict[str, Any]) -> None:
        now = datetime.now(timezone.utc).isoformat()
        with self._lock, self._conn:
            self._conn.execute(
                """
                INSERT INTO kpi_snapshots
                (run_id, state_version, sim_min, recorded_utc, completed, unfinished, wip_current,
                 throughput_per_hour, mean_waiting_min, m2_downtime_min, fifo_backlog)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    run_id,
                    state_version,
                    float(snap.get("sim_min", 0.0)),
                    now,
                    int(snap.get("completed", 0)),
                    int(snap.get("unfinished", 0)),
                    int(snap.get("wip_current", 0)),
                    float(snap.get("throughput_per_hour", 0.0)),
                    float(snap.get("mean_waiting_min", 0.0)),
                    float(snap.get("m2_downtime_min", 0.0)),
                    int(snap.get("fifo_backlog", 0)),
                ),
            )
            # Keep table bounded per run (max 2000 rows)
            self._conn.execute(
                "DELETE FROM kpi_snapshots WHERE run_id = ? AND id NOT IN "
                "(SELECT id FROM kpi_snapshots WHERE run_id = ? ORDER BY id DESC LIMIT 2000)",
                (run_id, run_id),
            )

    def record_event(
        self,
        run_id: str,
        seq: int,
        sim_min: float,
        event_type: str,
        equipment_id: str | None,
        severity: str,
        message: str,
        payload: dict[str, Any] | None = None,
    ) -> None:
        now = datetime.now(timezone.utc).isoformat()
        with self._lock, self._conn:
            self._conn.execute(
                """
                INSERT INTO events(run_id, seq, sim_min, recorded_utc, event_type, equipment_id, severity, message, payload_json)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (run_id, seq, sim_min, now, event_type, equipment_id, severity, message, json.dumps(payload or {})),
            )

    def known_command_ids(self) -> set[str]:
        with self._lock:
            return {row[0] for row in self._conn.execute("SELECT DISTINCT command_id FROM command_audit")}

    def record_command(self, run_id: str, decision: dict[str, Any]) -> None:
        with self._lock, self._conn:
            self._conn.execute(
                """
                INSERT INTO command_audit
                (command_id, run_id, recorded_utc, target, action, accepted, reason_code, reason, state_version, entry_hash, decision_json)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    decision["command_id"],
                    run_id,
                    decision["timestamp_utc"],
                    decision["target"],
                    decision["action"],
                    1 if decision["accepted"] else 0,
                    decision["reason_code"],
                    decision["reason"],
                    int(decision["state_version_at_check"]),
                    decision["entry_hash"],
                    json.dumps(decision, allow_nan=False, sort_keys=True),
                ),
            )

    def get_history(self, run_id: str, limit: int = 120) -> list[dict[str, Any]]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT * FROM kpi_snapshots WHERE run_id = ? ORDER BY id DESC LIMIT ?",
                (run_id, limit),
            ).fetchall()
            return [dict(r) for r in reversed(rows)]

    def get_events(self, run_id: str, limit: int = 50) -> list[dict[str, Any]]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT * FROM events WHERE run_id = ? ORDER BY id DESC LIMIT ?",
                (run_id, limit),
            ).fetchall()
            return [dict(r) for r in rows]

    def get_commands(self, limit: int = 50) -> list[dict[str, Any]]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT * FROM command_audit ORDER BY id DESC LIMIT ?",
                (limit,),
            ).fetchall()
            return [dict(r) for r in rows]

    def stats(self) -> dict[str, Any]:
        with self._lock:
            runs = self._conn.execute("SELECT COUNT(*) FROM runs").fetchone()[0]
            snaps = self._conn.execute("SELECT COUNT(*) FROM kpi_snapshots").fetchone()[0]
            evts = self._conn.execute("SELECT COUNT(*) FROM events").fetchone()[0]
            cmds = self._conn.execute("SELECT COUNT(*) FROM command_audit").fetchone()[0]
            return {
                "db_path": str(self.db_path),
                "runs": runs,
                "snapshots": snaps,
                "events": evts,
                "commands": cmds,
            }

    def close(self) -> None:
        with self._lock:
            self._conn.close()
