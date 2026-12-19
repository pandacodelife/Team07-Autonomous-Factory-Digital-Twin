import json
import unittest

from kpi_interface import SCHEMA_VERSION, kpi_report
from test_kpis import FAULT_CASE, parse_events


class KpiReportTests(unittest.TestCase):
    def setUp(self):
        self.report = kpi_report(parse_events(FAULT_CASE), 20, run_id="RUN-TEST")

    def test_report_is_json_ready(self):
        self.assertEqual(json.loads(json.dumps(self.report)), self.report)

    def test_report_identifies_the_run_and_has_a_fixed_layout(self):
        self.assertEqual(self.report["schema_version"], SCHEMA_VERSION)
        self.assertEqual(self.report["run_id"], "RUN-TEST")
        self.assertEqual(self.report["horizon_min"], 20)
        self.assertEqual(
            sorted(self.report),
            ["horizon_min", "jobs", "machines", "run_id", "schema_version", "summary", "workers"],
        )

    def test_numbers_match_the_hand_calculated_case(self):
        s = self.report["summary"]
        self.assertEqual((s["orders"], s["completed"], s["unfinished"]), (2, 2, 0))
        self.assertEqual(s["throughput_per_hour"], 6.0)
        self.assertEqual(s["mean_cycle_min"], 16.0)
        self.assertEqual(s["mean_wait_min"], 4.0)
        self.assertEqual(s["mean_wip"], 1.6)
        m2 = self.report["machines"]["M2"]
        self.assertEqual(m2["busy_min"], 12)
        self.assertEqual(m2["utilization_percent"], 60.0)
        self.assertEqual(m2["utilization_of_available_percent"], 75.0)
        self.assertEqual(m2["downtime_min"], 4)
        self.assertFalse(self.report["workers"]["M2"]["review_required"])
        self.assertEqual(self.report["jobs"]["J2"]["wait_min"], 8)


if __name__ == "__main__":
    unittest.main()
    