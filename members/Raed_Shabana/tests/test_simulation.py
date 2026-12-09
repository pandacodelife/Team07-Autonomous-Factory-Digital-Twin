import unittest
from factory.scenarios import SCENARIOS, Scenario
from factory.simulation import run_simulation


class SimulationTests(unittest.TestCase):
    def test_assignment_reference(self):
        expected = {"normal": (80, 79, 1, 0, 1.66),
                    "high_demand": (120, 79, 41, 78, 21.66),
                    "machine_fault": (80, 69, 11, 42.61, 8.39)}
        for name, (orders, completed, unfinished, wait, wip) in expected.items():
            with self.subTest(name=name):
                s = run_simulation(SCENARIOS[name])["summary"]
                self.assertEqual((s["orders"], s["completed"], s["unfinished"]),
                                 (orders, completed, unfinished))
                self.assertAlmostEqual(s["mean_wait_min"], wait, places=2)
                self.assertAlmostEqual(s["mean_wip"], wip, places=2)

    def test_repeatability_and_events(self):
        runs = [run_simulation(SCENARIOS["machine_fault"]) for _ in range(3)]
        self.assertEqual(len({r["run_id"] for r in runs}), 3)
        def comparable(r):
            return [{k: v for k, v in e.items() if k not in ("run_id", "event_id")} for e in r["events"]]
        for r in runs:
            self.assertEqual(r["summary"], runs[0]["summary"])
            self.assertEqual(comparable(r), comparable(runs[0]))
            self.assertEqual([e["time_min"] for e in r["events"]], sorted(e["time_min"] for e in r["events"]))
            self.assertEqual(len({e["event_id"] for e in r["events"]}), len(r["events"]))

    def test_fault_pause_resume(self):
        r = run_simulation(Scenario("pause", horizon_min=20, fault_start_min=6, fault_end_min=9))
        kinds = [e["event_type"] for e in r["events"] if e["job_id"] == "J0001"]
        self.assertIn("operation_paused", kinds)
        self.assertIn("operation_resumed", kinds)
        first = next(e for e in r["events"] if e["event_type"] == "job_completed")
        self.assertEqual(first["time_min"], 13)
        self.assertEqual(r["state"]["machines"][1]["downtime_min"], 3)

    def test_no_completions_and_horizon_boundary(self):
        self.assertIsNone(run_simulation(Scenario("short", horizon_min=1))["summary"]["mean_wait_min"])
        self.assertEqual(run_simulation(Scenario("boundary", horizon_min=10))["summary"]["completed"], 1)
