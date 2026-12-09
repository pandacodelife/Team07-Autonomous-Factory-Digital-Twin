import unittest
from factory.scenarios import Scenario
from factory.simulation import run_simulation


class SeededArrivalTests(unittest.TestCase):
    def test_seed_changes_arrivals_and_repeats(self):
        def arrivals(seed):
            run = run_simulation(Scenario('jitter', seed=seed, arrival_jitter_min=3))
            return [e['time_min'] for e in run['events'] if e['event_type'] == 'job_arrived']
        self.assertEqual(arrivals(42), arrivals(42))
        self.assertNotEqual(arrivals(42), arrivals(43))
        self.assertEqual(arrivals(42), sorted(set(arrivals(42))))
        self.assertTrue(all(0 <= t < 480 for t in arrivals(42)))

    def test_invalid_bounds(self):
        for kwargs in ({'arrival_jitter_min': 6}, {'arrival_jitter_min': -1},
                       {'arrival_jitter_min': True}, {'horizon_min': 10081}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                Scenario('invalid', **kwargs)
