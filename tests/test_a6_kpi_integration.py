"""Cross-check the independent A6 calculator against the reference model."""
import pytest
from fastapi.testclient import TestClient

from backend.config import SCENARIOS
from backend.database import RuntimeDatabase
from backend.kpi_adapter import reference_events, reference_kpi_report
from backend.reference_engine import evaluate_plant_snapshot_at_time, run_reference_scenario
from backend.runtime import RuntimeManager
from backend.server import create_app


@pytest.mark.parametrize('scenario', SCENARIOS)
@pytest.mark.parametrize('elapsed', [0.5, 4, 10, 124, 150, 184, 240, 480])
def test_a6_matches_reference(scenario, elapsed):
    reference = run_reference_scenario(scenario)
    report = reference_kpi_report(reference, elapsed, 'RUN-CHECK')
    plant = evaluate_plant_snapshot_at_time(reference, elapsed)
    s = report['summary']
    assert report['schema_version'] == '1.0'
    assert report['run_id'] == 'RUN-CHECK'
    assert s['orders'] == plant['orders_released']
    assert s['completed'] == plant['completed']
    assert s['unfinished'] == plant['unfinished']
    assert s['throughput_per_hour'] == plant['throughput_per_hour']
    assert s['mean_wip'] == plant['mean_wip']
    assert (s['mean_wait_min'] or 0) == plant['mean_waiting_min']
    assert report['machines'].get('M2', {}).get('downtime_min', 0) == plant['m2_downtime_min']


def test_fault_pause_resume_and_zero_window():
    reference = run_reference_scenario('machine_fault', fault_start_min=125, fault_end_min=185)
    events = reference_events(reference)
    assert any(e['event_type'] == 'operation_paused' for e in events)
    assert any(e['event_type'] == 'operation_resumed' for e in events)
    assert reference_kpi_report(reference, 0, 'RUN-ZERO') is None
    for elapsed in (125, 150, 185, 480):
        report = reference_kpi_report(reference, elapsed, 'RUN-PREEMPT')
        plant = evaluate_plant_snapshot_at_time(reference, elapsed)
        assert report['machines']['M2']['downtime_min'] == plant['m2_downtime_min']
        assert report['summary']['completed'] == plant['completed']


def test_api_report_matches_state_and_isolates_live_mode(tmp_path):
    rt = RuntimeManager(RuntimeDatabase(tmp_path / 'a6.db'))
    with TestClient(create_app(rt)) as client:
        rt.execute_command(action='pause')
        rt.execute_command(action='step', params={'minutes': 20})
        state = client.get('/api/state').json()
        api = client.get('/api/kpi/report').json()
        assert api['available']
        assert api['report'] == state['kpi_report']
        assert api['source'] == 'A6_REFERENCE_EVENTS'
        assert api['report']['run_id'] == state['run_id']
        rt.execute_command(action='reset')
        reset = client.get('/api/kpi/report').json()
        assert reset['run_id'] != api['run_id']
        assert not reset['available']
        rt.execute_command(action='set_mode', params={'mode': 'OIP_LIVE'})
        live = client.get('/api/kpi/report').json()
        assert live['mode'] == 'OIP_LIVE'
        assert not live['available']
        assert live['report'] is None
