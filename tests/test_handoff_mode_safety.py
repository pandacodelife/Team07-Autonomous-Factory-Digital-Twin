"""Regression checks for mode separation and native read-only operation."""
import pytest
from backend.command_validator import CommandValidator


@pytest.mark.parametrize('action', ['start', 'pause', 'resume', 'stop', 'reset', 'step', 'set_speed', 'set_scenario', 'inject_fault', 'clear_fault', 'ack_alarm'])
@pytest.mark.parametrize('mode,reason', [('OIP_LIVE', 'OIP_READ_ONLY'), ('DATASET_EXPERIMENT', 'DATASET_READ_ONLY')])
def test_nonreference_controls_never_report_execution(action, mode, reason):
    validator = CommandValidator()
    result = validator.validate(command_id='test', target='SIMULATION', action=action,
        current_state_version=1, expected_state_version=1, mode=mode,
        sim_state='RUNNING', equipment_states={}, oip_connected=True)
    assert not result.accepted
    assert result.reason_code == reason
    assert validator.verify_chain()['valid']
