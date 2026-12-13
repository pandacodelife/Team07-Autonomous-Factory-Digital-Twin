import unittest
from policies import schedule, check_feasible, completion_times, mean_completion

# Three jobs, all arriving at minute 0. Times are in minutes.
JOBS = [
    {"id": "J1", "arrival": 0, "m1": 6, "m2": 2},
    {"id": "J2", "arrival": 0, "m1": 2, "m2": 2},
    {"id": "J3", "arrival": 0, "m1": 4, "m2": 2},
]


class PolicyTests(unittest.TestCase):
    def test_fifo_order_and_times_by_hand(self):
        # FIFO order J1, J2, J3. M1: J1 0-6, J2 6-8, J3 8-12.
        # M2: J1 6-8, J2 8-10, J3 12-14. Finish times 8, 10, 14.
        ops = schedule(JOBS, "FIFO")
        self.assertEqual(completion_times(ops), {"J1": 8, "J2": 10, "J3": 14})
        self.assertAlmostEqual(mean_completion(ops), (8 + 10 + 14) / 3)

    def test_spt_order_and_times_by_hand(self):
        # SPT order J2, J3, J1. M1: J2 0-2, J3 2-6, J1 6-12.
        # M2: J2 2-4, J3 6-8, J1 12-14. Finish times 4, 8, 14.
        ops = schedule(JOBS, "SPT")
        self.assertEqual(completion_times(ops), {"J2": 4, "J3": 8, "J1": 14})
        self.assertAlmostEqual(mean_completion(ops), (4 + 8 + 14) / 3)

    def test_spt_finishes_jobs_sooner_on_average(self):
        self.assertLess(mean_completion(schedule(JOBS, "SPT")), mean_completion(schedule(JOBS, "FIFO")))

    def test_both_policies_are_feasible(self):
        for policy in ("FIFO", "SPT"):
            with self.subTest(policy=policy):
                self.assertEqual(check_feasible(schedule(JOBS, policy), JOBS), [])

    def test_late_arrival_is_not_started_early(self):
        jobs = JOBS + [{"id": "J4", "arrival": 20, "m1": 1, "m2": 1}]
        for policy in ("FIFO", "SPT"):
            with self.subTest(policy=policy):
                ops = schedule(jobs, policy)
                self.assertEqual(check_feasible(ops, jobs), [])
                j4 = next(o for o in ops if o["job"] == "J4" and o["machine"] == "M1")
                self.assertEqual(j4["start"], 20)

    def test_checker_catches_an_overlap(self):
        ops = schedule(JOBS, "FIFO")
        broken = [dict(o) for o in ops]
        for op in broken:
            if op["job"] == "J2" and op["machine"] == "M1":
                op["start"], op["end"] = 4, 6           # overlaps J1 (0-6)
        self.assertTrue(any("overlap" in p for p in check_feasible(broken, JOBS)))

    def test_ties_are_broken_by_job_id(self):
        same = [{"id": "B", "arrival": 0, "m1": 3, "m2": 1},
                {"id": "A", "arrival": 0, "m1": 3, "m2": 1}]
        for policy in ("FIFO", "SPT"):
            ops = schedule(same, policy)
            first = min((o for o in ops if o["machine"] == "M1"), key=lambda o: o["start"])
            self.assertEqual(first["job"], "A")


if __name__ == "__main__":
    unittest.main()
    