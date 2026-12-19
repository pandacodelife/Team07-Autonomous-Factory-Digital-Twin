"""Persistent audit history and database lifecycle checks."""
import json
import sqlite3

from backend.database import RuntimeDatabase
from backend.runtime import RuntimeManager


def test_duplicate_attempt_is_persisted_as_separate_rejection(tmp_path):
    rt = RuntimeManager(RuntimeDatabase(tmp_path / 'audit.db'))
    try:
        assert rt.execute_command(command_id='same', action='pause')['executed']
        retry = rt.execute_command(command_id='same', action='pause')
        assert retry['decision']['reason_code'] == 'DUPLICATE_COMMAND'
        rows = rt.db.get_commands()
        assert len(rows) == 2
        assert [row['accepted'] for row in rows] == [0, 1]
        assert json.loads(rows[0]['decision_json']) == retry['decision']
    finally:
        rt.shutdown()


def test_old_audit_schema_migrates_without_losing_history(tmp_path):
    path = tmp_path / 'legacy.db'
    with sqlite3.connect(path) as c:
        c.execute('''CREATE TABLE command_audit (id INTEGER PRIMARY KEY AUTOINCREMENT,
            command_id TEXT UNIQUE NOT NULL, run_id TEXT NOT NULL, recorded_utc TEXT NOT NULL,
            target TEXT NOT NULL, action TEXT NOT NULL, accepted INTEGER NOT NULL,
            reason_code TEXT NOT NULL, reason TEXT NOT NULL, state_version INTEGER NOT NULL,
            entry_hash TEXT NOT NULL)''')
        c.execute("INSERT INTO command_audit VALUES (1,'old','run','time','SIMULATION','pause',1,'ACCEPTED','ok',1,'hash')")
    c.close()
    db = RuntimeDatabase(path)
    try:
        assert db.get_commands()[0]['command_id'] == 'old'
        assert db.get_commands()[0]['decision_json'] is None
        assert db.stats()['commands'] == 1
    finally:
        db.close()


def test_command_replay_is_blocked_across_runtime_restart(tmp_path):
    path = tmp_path / 'restart.db'
    rt = RuntimeManager(RuntimeDatabase(path))
    try:
        assert rt.execute_command(command_id='persistent-id', action='pause')['executed']
    finally:
        rt.shutdown()
    next_rt = RuntimeManager(RuntimeDatabase(path))
    try:
        result = next_rt.execute_command(command_id='persistent-id', action='pause')
        assert not result['executed']
        assert result['decision']['reason_code'] == 'DUPLICATE_COMMAND'
        assert next_rt.db.stats()['commands'] == 2
    finally:
        next_rt.shutdown()


def test_shutdown_joins_clock_and_releases_database(tmp_path):
    path = tmp_path / 'closed.db'
    rt = RuntimeManager(RuntimeDatabase(path))
    rt.shutdown()
    rt.shutdown()
    assert not rt._bg_thread.is_alive()
    path.unlink()  # In particular, Windows cannot unlink an open SQLite file.
    assert not path.exists()


def test_default_app_has_no_import_time_runtime_and_closes_on_exit(monkeypatch, tmp_path):
    from fastapi.testclient import TestClient
    from backend import server
    path = tmp_path / 'app.db'
    monkeypatch.setattr(server, 'RuntimeManager', lambda: RuntimeManager(RuntimeDatabase(path)))
    app = server.create_app()
    assert app.state.runtime is None
    assert not path.exists()
    with TestClient(app) as client:
        assert client.get('/api/health').status_code == 200
        rt = app.state.runtime
    assert app.state.runtime is None
    assert not rt._bg_thread.is_alive()
    path.unlink()


def test_reset_and_scenario_change_close_previous_runs_and_reset_sequence(tmp_path):
    rt = RuntimeManager(RuntimeDatabase(tmp_path / 'runs.db'))
    try:
        first = rt.run_id
        assert rt.db.get_run(first)['state'] == 'RUNNING'
        rt.execute_command(action='pause')
        rt.execute_command(action='reset')
        second = rt.run_id
        assert second != first
        assert rt.db.get_run(first)['state'] == 'STOPPED'
        assert rt.db.get_run(second)['state'] == 'READY'
        assert rt.db.get_events(second)[0]['seq'] == 1
        rt.execute_command(action='set_scenario', params={'scenario_id': 'high_demand', 'seed': 7})
        third = rt.run_id
        assert third not in {first, second}
        assert rt.db.get_run(second)['ended_utc']
        assert rt.db.get_run(third)['state'] == 'RUNNING'
        assert rt.db.get_run(third)['seed'] == 7
        assert rt.db.get_events(third)[0]['seq'] == 1
    finally:
        rt.shutdown()


def test_manual_step_completion_is_persisted_and_restart_has_new_run(tmp_path):
    rt = RuntimeManager(RuntimeDatabase(tmp_path / 'completion.db'))
    try:
        rt.execute_command(action='pause')
        first = rt.run_id
        for _ in range(8):
            assert rt.execute_command(action='step', params={'minutes': 60})['executed']
        assert rt.sim_state == 'COMPLETED'
        assert rt.db.get_run(first)['state'] == 'COMPLETED'
        assert rt.db.get_run(first)['ended_utc']
        assert not rt.execute_command(action='step')['executed']
        assert rt.execute_command(action='start')['executed']
        assert rt.run_id != first
        assert rt.db.get_run(first)['state'] == 'COMPLETED'
        assert rt.db.get_history(rt.run_id) == []
    finally:
        rt.shutdown()


def test_export_snapshot_is_run_scoped(tmp_path):
    rt = RuntimeManager(RuntimeDatabase(tmp_path / 'export-snapshot.db'))
    try:
        rt.execute_command(action='reset')
        payload = rt.get_export_snapshot()
        run_id = payload['current_state']['run_id']
        assert all(event['run_id'] == run_id for event in payload['events'])
        assert rt.get_history()['run_id'] == rt.get_events()['run_id'] == run_id
        assert rt.get_command_history()['chain']['valid']
    finally:
        rt.shutdown()
