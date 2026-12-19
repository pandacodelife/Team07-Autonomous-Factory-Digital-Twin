"""Reference model bounds and experiment input validation."""
import pytest

from backend.reference_engine import run_reference_scenario, run_stochastic_policy_trial


@pytest.mark.parametrize('kwargs', [
    {'arrival_interval_min': 0}, {'arrival_interval_min': -1},
    {'horizon_min': float('inf')}, {'horizon_min': float('nan')},
    {'m1_proc_min': -4}, {'m2_proc_min': 0}, {'arrival_interval_min': 1e-8},
    {'fault_start_min': 10}, {'fault_start_min': 20, 'fault_end_min': 10},
])
def test_reference_rejects_invalid_or_unbounded_parameters(kwargs):
    with pytest.raises(ValueError):
        run_reference_scenario('normal', **kwargs)


@pytest.mark.parametrize('policy,horizon,interval', [
    ('bad', 480, 6), ('FIFO', float('inf'), 6), ('FIFO', 480, 0), ('SPT_PM', 480, float('nan')),
])
def test_stochastic_trial_rejects_invalid_parameters(policy, horizon, interval):
    with pytest.raises(ValueError):
        run_stochastic_policy_trial(policy, 42, horizon, interval)


def test_r3_rejects_duplicate_seed_pseudoreplication():
    from backend.analytics import run_paired_policy_comparison
    with pytest.raises(ValueError, match='distinct'):
        run_paired_policy_comparison(seeds=[42] * 10)
