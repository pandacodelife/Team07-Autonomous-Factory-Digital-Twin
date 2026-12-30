"""Eymen's validation cases (E3, E4, E5) run through my calculator on Raed's simulation events.
The expected numbers come from Eymen's workbook (E4_E5_Validation.xlsx) and the E3 spec."""
import unittest
from dataclasses import replace

from kpis import compute_kpis
from factory.scenarios import SCENARIOS
from factory.simulation import run_simulation


def run(scenario):
    return compute_kpis(run_simulation(scenario)["events"], scenario.horizon_min)


def ev(t, kind, job, res=None):
    return {"time_min": t, "event_type": kind, "job_id": job, "resource_id": res}


class Case2Tests(unittest.TestCase):
    """60-minute shift, arrivals every 5 min, M1 4, M2 6, M2 outage from 18 to 24 (E3 example B)."""

    @classmethod
    def setUpClass(cls):
        case2 = replace(SCENARIOS["normal"], scenario_id="case2", horizon_min=60,
                        arrival_interval_min=5, fault_start_min=18, fault_end_min=24)
        cls.k = run(case2)

    def test_counts_and_flow(self):
        k = self.k
        self.assertEqual((k["orders"], k["completed"], k["unfinished"]), (12, 8, 4))
        self.assertAlmostEqual(k["throughput_per_hour"], 8.0, places=3)
        self.assertAlmostEqual(k["mean_cycle_min"], 18.0, places=2)
        self.assertAlmostEqual(k["mean_wait_min"], 7.25, places=2)
        self.assertAlmostEqual(k["mean_wip"], 3.2333, places=3)

    def test_machines(self):
        k = self.k
        self.assertEqual((k["busy_min"]["M1"], k["busy_min"]["M2"]), (48, 50))
        self.assertEqual(k["downtime_min"]["M2"], 6)
        self.assertAlmostEqual(k["utilization_percent"]["M2"], 83.33, places=2)
        self.assertAlmostEqual(k["utilization_of_available_percent"]["M2"], 92.59, places=2)
        self.assertAlmostEqual(k["utilization_percent"]["M1"], 80.0, places=2)

    def test_no_worker_flag(self):
        self.assertFalse(any(w["review_required"] for w in self.k["worker_summary"].values()))
        self.assertAlmostEqual(self.k["qc_worker"]["utilization_percent"], 26.67, places=2)


class SensitivityTests(unittest.TestCase):
    """E5 section 3, single-server cases, checked in the team simulation."""

    def check(self, scenario, completed, unfinished, wait, wip, cycle=None):
        k = run(scenario)
        self.assertEqual((k["completed"], k["unfinished"]), (completed, unfinished))
        self.assertAlmostEqual(k["mean_wait_min"], wait, places=2)
        self.assertAlmostEqual(k["mean_wip"], wip, places=2)
        if cycle is not None:
            self.assertAlmostEqual(k["mean_cycle_min"], cycle, places=2)

    def test_high_demand_m2_5(self):
        self.check(replace(SCENARIOS["high_demand"], m2_min=5), 95, 25, 47.0, 13.79, 56.0)

    def test_normal_m2_5(self):
        self.check(replace(SCENARIOS["normal"], m2_min=5), 79, 1, 0.0, 1.49, 9.0)

    def test_fault_m2_5(self):
        self.check(replace(SCENARIOS["machine_fault"], m2_min=5), 79, 1, 23.15, 5.30, 32.15)

    def test_interval_5(self):
        self.check(replace(SCENARIOS["normal"], arrival_interval_min=5), 79, 17, 39.0, 9.66, 49.0)


class QcWorkerTests(unittest.TestCase):
    """E3: W3 use = 2 x completed / 480 (Table 26: 32.92, 32.92, 28.75)."""

    def test_three_scenarios(self):
        for name, expected in (("normal", 32.92), ("high_demand", 32.92), ("machine_fault", 28.75)):
            with self.subTest(scenario=name):
                qc = run(SCENARIOS[name])["qc_worker"]
                self.assertAlmostEqual(qc["utilization_percent"], expected, places=2)
                self.assertFalse(qc["review_required"])

    def test_flag_is_strictly_above_85(self):
        events = [ev(0, "job_arrived", "J"), ev(1, "job_completed", "J")]
        qc = compute_kpis(events, 2)["qc_worker"]     # 2 busy min over 2 min = 100 %
        self.assertTrue(qc["review_required"])


class ArrivalRuleTests(unittest.TestCase):
    """A job arriving exactly at the check time counts as an order, like the team engine
    (orders_released). In a full 480-minute shift nothing arrives at 480, so E3's rule
    (arrival < H) gives the same numbers."""

    def test_arrival_exactly_at_the_check_time_is_an_order(self):
        k = compute_kpis([ev(0, "job_arrived", "J1"), ev(60, "job_arrived", "J2")], 60)
        self.assertEqual(k["orders"], 2)

    def test_arrival_after_the_check_time_is_not_an_order(self):
        k = compute_kpis([ev(0, "job_arrived", "J1"), ev(61, "job_arrived", "J2")], 60)
        self.assertEqual(k["orders"], 1)

    def test_full_shift_has_no_arrival_at_the_end(self):
        for name in ("normal", "high_demand", "machine_fault"):
            with self.subTest(scenario=name):
                events = run_simulation(SCENARIOS[name])["events"]
                arrivals = [e["time_min"] for e in events if e["event_type"] == "job_arrived"]
                self.assertTrue(all(a < 480 for a in arrivals))


if __name__ == "__main__":
    unittest.main()