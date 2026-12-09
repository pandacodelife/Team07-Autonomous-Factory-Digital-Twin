import unittest
from factory.replay import snapshot
from factory.scenarios import SCENARIOS, Scenario
from factory.simulation import run_simulation


class ReplayTests(unittest.TestCase):
    def test_final_machine_state_matches_simulation(self):
        for scenario in SCENARIOS.values():
            run = run_simulation(scenario)
            state = snapshot(run, scenario.horizon_min)
            self.assertEqual(state['machines'], run['state']['machines'])
            self.assertEqual(state['wip'], run['summary']['unfinished'])
            self.assertEqual(state['completed'], run['summary']['completed'])

    def test_mid_shift_fault_and_repair(self):
        run = run_simulation(Scenario('pause', horizon_min=20, fault_start_min=6, fault_end_min=9))
        during = snapshot(run, 8)['machines'][1]
        self.assertEqual((during['status'], during['job_id'], during['busy_min'], during['downtime_min']),
                         ('fault', 'J0001', 2, 2))
        self.assertEqual(snapshot(run, 9)['machines'][1]['status'], 'busy')
        self.assertEqual(snapshot(run, 13)['completed'], 1)
        with self.assertRaises(ValueError):
            snapshot(run, 21)
