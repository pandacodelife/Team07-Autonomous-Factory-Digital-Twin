"""Edge cases found in review (Raed's list, checked one by one). Each one used to give a
wrong number or a crash."""
import unittest

from kpis import compute_kpis
import policies


def ev(t, kind, job, res=None):
    return {"time_min": t, "event_type": kind, "job_id": job, "resource_id": res}


JOBS = [{"id": "A", "arrival": 0, "m1": 5, "m2": 1}, {"id": "B", "arrival": 8, "m1": 2, "m2": 1}]


class KpiEdgeCaseTests(unittest.TestCase):
    def test_completion_before_arrival_is_rejected(self):
        events = [ev(10, "job_arrived", "J"), ev(5, "job_completed", "J")]
        with self.assertRaises(ValueError):
            compute_kpis(events, 20)

    def test_negative_time_is_rejected(self):
        events = [ev(-50, "queue_entered", "J", "M1"), ev(-50, "operation_started", "J", "M1"),
                  ev(10, "operation_finished", "J", "M1")]
        with self.assertRaises(ValueError):
            compute_kpis(events, 20)

    def test_no_events_still_gives_a_result(self):
        k = compute_kpis([], 480)
        self.assertEqual(k["orders"], 0)
        self.assertIsNone(k["mean_cycle_min"])


class PolicyEdgeCaseTests(unittest.TestCase):
    def test_empty_schedule_has_no_mean(self):
        self.assertEqual(policies.schedule([], "FIFO"), [])
        self.assertIsNone(policies.mean_completion([]))
        self.assertIsNone(policies.maintenance_cost([], "FIFO", "M2", 3, 3))

    def test_spt_chooses_again_after_the_maintenance_ends(self):
        ops = policies.schedule(JOBS, "SPT", {"M1": [(0, 10)]})
        m1 = [(o["job"], o["start"], o["end"]) for o in ops if o["machine"] == "M1"]
        self.assertEqual(m1, [("B", 10, 12), ("A", 12, 17)])
        self.assertEqual(policies.check_feasible(ops, JOBS, {"M1": [(0, 10)]}), [])

    def test_fifo_is_not_changed_by_the_fix(self):
        ops = policies.schedule(JOBS, "FIFO", {"M1": [(0, 10)]})
        m1 = [(o["job"], o["start"]) for o in ops if o["machine"] == "M1"]
        self.assertEqual(m1, [("A", 10), ("B", 15)])


class FeasibilityEdgeCaseTests(unittest.TestCase):
    def test_unknown_job_is_reported(self):
        problems = policies.check_feasible([{"job": "Z", "machine": "M1", "start": 0, "end": 1}], JOBS)
        self.assertTrue(any("not one of the jobs" in p for p in problems))

    def test_end_before_start_is_reported(self):
        problems = policies.check_feasible([{"job": "A", "machine": "M1", "start": 5, "end": 2}], JOBS)
        self.assertTrue(any("ends before it starts" in p for p in problems))

    def test_missing_field_is_reported(self):
        problems = policies.check_feasible([{"job": "A", "machine": "M1"}], JOBS)
        self.assertTrue(any("missing start, end" in p for p in problems))

    def test_unknown_machine_is_reported(self):
        problems = policies.check_feasible([{"job": "A", "machine": "M9", "start": 0, "end": 1}], JOBS)
        self.assertTrue(any("unknown machine" in p for p in problems))

    def test_job_without_operations_is_reported(self):
        problems = policies.check_feasible([], JOBS)
        self.assertEqual(len(problems), 2)
        self.assertTrue(all("missing its M1 or M2" in p for p in problems))


if __name__ == "__main__":
    unittest.main()