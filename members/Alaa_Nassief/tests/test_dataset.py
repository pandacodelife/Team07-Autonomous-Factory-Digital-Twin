"""The dataset file must be well formed, and its stored KPI results must be exactly what
the calculator gives for the stored inputs. A sample of scenario results is also checked."""
import json
import unittest
from pathlib import Path

from kpis import compute_kpis

DATASET = Path(__file__).resolve().parents[1] / "src" / "dataset.json"
SECTIONS = [
    "metric_definitions", "reference_inputs", "policy_definitions", "experiments",
    "kpi_results", "decisions", "validation_cases",
]
CASE_METRICS = ["orders", "completed", "unfinished", "throughput_per_hour",
                "mean_cycle_min", "mean_wait_min", "mean_wip"]
MACHINE_METRICS = ["busy_min", "utilization_percent", "utilization_of_available_percent", "downtime_min"]


class DatasetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(DATASET.read_text(encoding="utf-8"))
        cls.records = cls.data["records"]

    def assertSame(self, stored, calculated):
        if calculated is None or stored is None:
            self.assertIsNone(stored)
            self.assertIsNone(calculated)
        else:
            self.assertAlmostEqual(stored, calculated, delta=0.005)

    def test_layout(self):
        self.assertEqual(self.data["owner"], "Alaa Nassief")
        self.assertEqual(self.data["time_unit"], "minute")
        self.assertTrue(self.data["provenance"])
        self.assertEqual(sorted(self.records), sorted(SECTIONS))
        for name in SECTIONS:
            with self.subTest(section=name):
                self.assertTrue(self.records[name])

    def test_every_kpi_points_to_a_metric_definition(self):
        known = {m["metric_id"] for m in self.records["metric_definitions"]}
        for row in self.records["kpi_results"]:
            self.assertIn(row["definition_id"], known)

    def test_every_kpi_row_has_the_shared_fields(self):
        for row in self.records["kpi_results"]:
            for field in ("run_id", "metric", "value", "unit", "scope", "definition_id"):
                self.assertIn(field, row)

    def test_stored_results_are_what_the_calculator_gives(self):
        for case in self.records["reference_inputs"]:
            if "events" not in case:
                continue
            with self.subTest(case=case["input_id"]):
                k = compute_kpis(case["events"], case["horizon_min"])
                stored = {(r["metric"], r["scope"]): r["value"]
                          for r in self.records["kpi_results"] if r["run_id"] == case["input_id"]}
                for metric in CASE_METRICS:
                    self.assertSame(stored[(metric, "case")], k[metric])
                for machine in k["busy_min"]:
                    for metric in MACHINE_METRICS:
                        calculated = k[metric].get(machine, 0) if metric == "downtime_min" else k[metric][machine]
                        self.assertSame(stored[(metric, f"machine:{machine}")], calculated)
                    flag = k["utilization_percent"][machine] > 85.0
                    self.assertEqual(stored[("worker_review_required", f"worker:{machine}")], flag)

    def test_scenario_results_match_the_known_reference_numbers(self):
        stored = {(r["run_id"], r["metric"], r["scope"]): r["value"] for r in self.records["kpi_results"]}
        expected = {
            "SCEN-normal": (80, 79, 9.875, 1.66),
            "SCEN-high_demand": (120, 79, 9.875, 21.66),
            "SCEN-machine_fault": (80, 69, 8.625, 8.39),
        }
        for run_id, (orders, completed, throughput, wip) in expected.items():
            with self.subTest(run=run_id):
                self.assertEqual(stored[(run_id, "orders", "case")], orders)
                self.assertEqual(stored[(run_id, "completed", "case")], completed)
                self.assertAlmostEqual(stored[(run_id, "throughput_per_hour", "case")], throughput, delta=0.001)
                self.assertAlmostEqual(stored[(run_id, "mean_wip", "case")], wip, delta=0.01)
        self.assertEqual(stored[("SCEN-machine_fault", "downtime_min", "machine:M2")], 60)
        self.assertAlmostEqual(stored[("SCEN-machine_fault", "utilization_percent", "machine:M2")], 86.67, delta=0.01)


if __name__ == "__main__":
    unittest.main()

