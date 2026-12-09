import unittest
from dataclasses import replace
from factory.scenarios import SCENARIOS
from factory.simulation import run_simulation
from factory.replay import snapshot
from factory.workers import worker_usage


class WorkerTests(unittest.TestCase):
    def test_review_threshold(self):
        for busy, expected in ((408, False), (409, True), (432, True), (0, False)):
            worker = worker_usage([{'machine_id': 'M1', 'busy_min': busy}], 480)[0]
            self.assertEqual(worker['review_required'], expected)
            self.assertAlmostEqual(worker['utilization_percent'], busy / 480 * 100)

    def test_optional_workers_replay_and_fault(self):
        scenario = replace(SCENARIOS['machine_fault'], dedicated_workers=True)
        run = run_simulation(scenario)
        workers = run['state']['workers']
        self.assertEqual(len(workers), 2)
        self.assertEqual(workers, snapshot(run, 480)['workers'])
        self.assertEqual(snapshot(run, 0)['workers'][0]['utilization_percent'], 0)
        self.assertEqual(snapshot(run, 150)['workers'][1]['busy_min'], snapshot(run, 124)['workers'][1]['busy_min'])
        self.assertEqual(run['summary'], run_simulation(SCENARIOS['machine_fault'])['summary'])
        self.assertEqual(run_simulation(SCENARIOS['normal'])['state']['workers'], [])
