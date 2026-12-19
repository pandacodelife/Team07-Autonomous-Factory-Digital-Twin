"""Regression coverage for the command gate issues identified in A5."""
import time

import pytest

from backend.command_validator import CommandValidator


def ask(validator, command_id='test', **changes):
    args = dict(command_id=command_id, target='SIMULATION', action='pause',
                current_state_version=5, expected_state_version=5,
                mode='REFERENCE', sim_state='RUNNING', equipment_states={})
    args.update(changes)
    return validator.validate(**args)


def test_rolling_audit_chain_and_reset():
    v = CommandValidator()
    for i in range(1201):
        assert ask(v, str(i)).accepted
    assert v.verify_chain()['valid']
    assert v.verify_chain()['checked'] == 500
    assert not ask(v, '0').accepted
    assert v.verify_chain()['valid']
    v._history[-1].entry_hash = 'tampered'
    assert not v.verify_chain()['valid']
    v.reset_audit()
    assert v.verify_chain()['valid']
    assert ask(v, '0').accepted


@pytest.mark.parametrize('value', ['abc', 1.5, True, -1, [], {}])
def test_invalid_version_is_audited(value):
    v = CommandValidator()
    result = ask(v, expected_state_version=value)
    assert not result.accepted
    assert result.reason_code == 'INVALID_STATE_VERSION'
    assert v.verify_chain()['valid']


@pytest.mark.parametrize('value,reason', [(4, 'STALE_STATE_VERSION'), (6, 'FUTURE_STATE_VERSION')])
def test_version_must_match_current(value, reason):
    assert ask(CommandValidator(), expected_state_version=value).reason_code == reason


@pytest.mark.parametrize('value', ['abc', True, [], float('nan'), float('inf'), -float('inf')])
def test_invalid_timestamp_is_audited(value):
    v = CommandValidator()
    assert ask(v, issued_at_epoch=value).reason_code == 'INVALID_ISSUE_TIME'
    assert v.verify_chain()['valid']


def test_expired_and_current_timestamp():
    assert ask(CommandValidator(), issued_at_epoch=time.time()-60).reason_code == 'EXPIRED_COMMAND'
    assert ask(CommandValidator(), issued_at_epoch=time.time()).accepted


@pytest.mark.parametrize('value', ['abc', True, None, 0, -1, 61, float('nan'), float('inf')])
def test_invalid_step_is_rejected(value):
    result = ask(CommandValidator(), action='step', params={'minutes': value})
    assert not result.accepted
    assert result.reason_code == 'INVALID_STEP_MINUTES'
