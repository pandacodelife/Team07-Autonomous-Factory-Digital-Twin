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
