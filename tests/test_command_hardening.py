"""Regression tests for shared command validation and runtime invariants."""
import time

import pytest

from backend.command_validator import CommandValidator


def validate(validator, **overrides):
    args = dict(command_id='cmd', target='SIMULATION', action='pause',
                current_state_version=1, expected_state_version=1,
                mode='REFERENCE', sim_state='PAUSED', equipment_states={})
    args.update(overrides)
    return validator.validate(**args)


def test_future_issue_time_rejected_but_small_clock_skew_allowed():
    v = CommandValidator()
    assert validate(v, issued_at_epoch=time.time()+60).reason_code == 'FUTURE_ISSUE_TIME'
    assert validate(v, command_id='near', issued_at_epoch=time.time()+1).accepted
    assert v.verify_chain()['valid']


def test_audit_hash_covers_parameters_and_reason_and_copies_inputs():
    v = CommandValidator()
    params = {'metadata': {'value': 1}}
    decision = validate(v, params=params)
    params['metadata']['value'] = 2
    decision.params['metadata']['value'] = 3
    assert v.history()[0]['params']['metadata']['value'] == 1
    assert v.verify_chain()['valid']
    v._history[0].params['metadata']['value'] = 4
    assert not v.verify_chain()['valid']
    v._history[0].params['metadata']['value'] = 1
    v._history[0].reason = 'modified'
    assert not v.verify_chain()['valid']
    assert v.history(0) == []


@pytest.mark.parametrize('action,params,code', [
    ('set_scenario', {'scenario_id': 'unknown'}, 'INVALID_SCENARIO'),
    ('set_scenario', {'scenario_id': []}, 'INVALID_SCENARIO'),
    ('set_scenario', {'seed': 'abc'}, 'INVALID_SEED'),
    ('set_scenario', {'seed': True}, 'INVALID_SEED'),
    ('set_scenario', {'seed': 2**100}, 'INVALID_SEED'),
    ('set_mode', {'mode': 'unknown'}, 'INVALID_MODE'),
    ('set_mode', {'mode': []}, 'INVALID_MODE'),
    ('set_speed', {'speed': 10**500}, 'INVALID_SPEED'),
])
def test_bad_configuration_rejected_before_state_mutation(tmp_path, action, params, code):
    from backend.runtime import RuntimeManager
    from backend.database import RuntimeDatabase
    rt = RuntimeManager(RuntimeDatabase(tmp_path / 'config.db'))
    try:
        rt.execute_command(action='pause')
        before = rt.get_state()
        result = rt.execute_command(action=action, params=params)
        assert not result['executed']
        assert result['decision']['reason_code'] == code
        for field in ('mode', 'scenario_id', 'seed', 'run_id', 'state_version', 'sim_min'):
            assert result['state'][field] == before[field]
    finally:
        rt.shutdown()


@pytest.mark.parametrize('target', ['M1', 'AGV1', 'BUF1', 'QC1'])
def test_fault_target_does_not_silently_change_m2(target):
    v = CommandValidator()
    assert validate(v, target=target, action='inject_fault').reason_code == 'UNSUPPORTED_FAULT_TARGET'
    assert validate(v, command_id='clear', target=target, action='clear_fault').reason_code == 'UNSUPPORTED_FAULT_TARGET'


def test_nonfinite_parameters_reject_without_breaking_json_response():
    import json
    v = CommandValidator()
    decision = validate(v, action='step', params={'minutes': float('nan')})
    assert decision.reason_code == 'INVALID_STEP_MINUTES'
    json.dumps(decision.to_dict(), allow_nan=False)
    other = validate(v, command_id='other', params={'nested': [float('inf')]})
    assert other.reason_code == 'INVALID_PARAMS'
    assert v.verify_chain()['valid']


def test_http_malformed_parameter_objects_and_blank_ids_are_audited(tmp_path):
    from fastapi.testclient import TestClient
    from backend.runtime import RuntimeManager
    from backend.database import RuntimeDatabase
    from backend.server import create_app
    rt = RuntimeManager(RuntimeDatabase(tmp_path / 'malformed.db'))
    with TestClient(create_app(rt)) as client:
        for body, code in [({'action': 'pause', 'params': ['bad']}, 'INVALID_PARAMS'),
                           ({'action': 'pause', 'command_id': ''}, 'INVALID_COMMAND_ID')]:
            response = client.post('/api/commands', json=body)
            assert response.status_code == 200
            assert response.json()['decision']['reason_code'] == code
            assert rt.db.get_commands(1)[0]['reason_code'] == code


def test_alarm_acknowledgement_requires_active_alarm_and_manual_fault_identity(tmp_path):
    from backend.runtime import RuntimeManager
    from backend.database import RuntimeDatabase
    rt = RuntimeManager(RuntimeDatabase(tmp_path / 'alarm.db'))
    try:
        rt.execute_command(action='pause')
        assert rt.execute_command(action='clear_fault')['decision']['reason_code'] == 'NO_MANUAL_FAULT'
        assert rt.execute_command(action='ack_alarm', params={'alarm_id': 'fake'})['decision']['reason_code'] == 'UNKNOWN_ALARM'
        assert rt.execute_command(action='inject_fault')['state']['manual_m2_fault']
        assert rt.execute_command(action='ack_alarm', params={'alarm_id': 'ALM-M2-MANUAL-FAULT'})['executed']
        rt.execute_command(action='clear_fault')
        result = rt.execute_command(action='inject_fault')['state']
        assert not next(a for a in result['plant']['alarms'] if a['id'] == 'ALM-M2-MANUAL-FAULT')['acknowledged']
    finally:
        rt.shutdown()
