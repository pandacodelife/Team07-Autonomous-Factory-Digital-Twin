"""A5 integration checks on the actual HTTP gate and virtual clock."""
import time

import pytest
from fastapi.testclient import TestClient

from backend.database import RuntimeDatabase
from backend.runtime import RuntimeManager
from backend.server import create_app


@pytest.fixture
def runtime(tmp_path):
    rt = RuntimeManager(RuntimeDatabase(tmp_path / 'a5.db'))
    with rt._lock:
        rt.sim_state = 'PAUSED'
    yield rt
    rt.shutdown()


@pytest.mark.parametrize('fields,code', [
    ({'expected_state_version': 'abc'}, 'INVALID_STATE_VERSION'),
    ({'issued_at_epoch': 'abc'}, 'INVALID_ISSUE_TIME'),
    ({'expected_state_version': 999}, 'FUTURE_STATE_VERSION'),
    ({'action': 'step', 'params': {'minutes': 'abc'}}, 'INVALID_STEP_MINUTES'),
])
def test_bad_http_command_leaves_state_unchanged(runtime, fields, code):
    client = TestClient(create_app(runtime))
    before = runtime.get_state()
    response = client.post('/api/commands', json={'action': 'pause', **fields})
    assert response.status_code == 200
    result = response.json()
    assert not result['executed']
    assert result['decision']['reason_code'] == code
    assert result['state']['state_version'] == before['state_version']
    assert result['state']['sim_min'] == before['sim_min']
    assert runtime.db.get_commands(limit=1)[0]['reason_code'] == code


def test_manual_fault_holds_clock_and_blocks_step_until_clear(runtime):
    assert runtime.execute_command(action='resume')['executed']
    fault = runtime.execute_command(action='inject_fault')
    before = fault['state']['sim_min']
    assert not fault['state']['clock_running']
    time.sleep(0.35)
    assert runtime.get_state()['sim_min'] == before
    for target in ('SIMULATION', 'M1', 'M2'):
        blocked = runtime.execute_command(action='step', target=target, params={'minutes': 2})
        assert not blocked['executed']
        assert blocked['state']['sim_min'] == before
    assert runtime.execute_command(action='clear_fault')['executed']
    time.sleep(0.35)
    assert runtime.get_state()['sim_min'] > before
