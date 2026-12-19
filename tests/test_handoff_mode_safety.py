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


def test_mode_switch_creates_independent_run_and_hides_reference_metrics(tmp_path):
    from backend.runtime import RuntimeManager
    from backend.database import RuntimeDatabase
    rt = RuntimeManager(RuntimeDatabase(tmp_path / 'modes.db'))
    try:
        first = rt.get_state()
        assert rt.execute_command(action='pause')['executed']
        assert rt.execute_command(action='step', params={'minutes': 20})['executed']
        ds = rt.execute_command(action='set_mode', params={'mode': 'DATASET_EXPERIMENT'})['state']
        assert ds['run_id'] != first['run_id']
        assert ds['plant'] is ds['kpi_report'] is ds['sim_min'] is None
        assert rt.db.get_history(ds['run_id']) == []
        live = rt.execute_command(action='set_mode', params={'mode': 'OIP_LIVE'})['state']
        assert live['run_id'] != ds['run_id']
        ref = rt.execute_command(action='set_mode', params={'mode': 'REFERENCE'})['state']
        assert ref['run_id'] not in {first['run_id'], ds['run_id'], live['run_id']}
        assert ref['sim_min'] == 0 and ref['sim_state'] == 'READY'
    finally:
        rt.shutdown()
