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
