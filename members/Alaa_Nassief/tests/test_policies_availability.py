import unittest

from policies import (
    POLICIES,
    check_feasible,
    completion_times,
    earliest_start,
    maintenance_cost,
    mean_completion,
    schedule,
    with_maintenance,
)

# Two equal jobs, both arrive at 0. M1 takes 2 minutes, M2 takes 3 minutes.
# Without any unavailable period: M1 J1 0-2, J2 2-4. M2 J1 2-5, J2 5-8. Mean completion 6.5.
JOBS = [
    {"id": "J1", "arrival": 0, "m1": 2, "m2": 3},
    {"id": "J2", "arrival": 0, "m1": 2, "m2": 3},
]


def times_on(operations, machine):
    return {o["job"]: (o["start"], o["end"]) for o in operations if o["machine"] == machine}


class AvailabilityTests(unittest.TestCase):
    def test_without_unavailable_periods_nothing_changes(self):
        base = schedule(JOBS, "FIFO")
        self.assertEqual(schedule(JOBS, "FIFO", {}), base)
        self.assertEqual(completion_times(base), {"J1": 5, "J2": 8})
        self.assertAlmostEqual(mean_completion(base), 6.5)

    def test_m2_fault_delays_whole_operations(self):
        fault = {"M2": [(3, 6)]}
        ops = schedule(JOBS, "FIFO", fault)
        self.assertEqual(times_on(ops, "M2"), {"J1": (6, 9), "J2": (9, 12)})
        self.assertAlmostEqual(mean_completion(ops), 10.5)
        self.assertEqual(check_feasible(ops, JOBS, fault), [])

    def test_m1_unavailable_period_delays_the_first_start(self):
        ops = schedule(JOBS, "FIFO", {"M1": [(1, 3)]})
        self.assertEqual(times_on(ops, "M1"), {"J1": (3, 5), "J2": (5, 7)})
        self.assertEqual(times_on(ops, "M2"), {"J1": (5, 8), "J2": (8, 11)})

    def test_operation_ending_exactly_when_the_period_starts_is_allowed(self):
        ops = schedule(JOBS, "FIFO", {"M2": [(5, 7)]})
        self.assertEqual(times_on(ops, "M2"), {"J1": (2, 5), "J2": (7, 10)})

    def test_both_policies_stay_feasible_with_unavailable_periods(self):
        unavailable = {"M1": [(1, 3)], "M2": [(6, 9)]}
        for policy in POLICIES:
            with self.subTest(policy=policy):
                ops = schedule(JOBS, policy, unavailable)
                self.assertEqual(check_feasible(ops, JOBS, unavailable), [])

    def test_checker_catches_work_inside_an_unavailable_period(self):
        ops = schedule(JOBS, "FIFO")  # planned without knowing about the fault
        problems = check_feasible(ops, JOBS, {"M2": [(3, 6)]})
        self.assertEqual(len(problems), 2)
        self.assertTrue(all("unavailable" in p for p in problems))

    def test_earliest_start_helper(self):
        self.assertEqual(earliest_start([(3, 6)], 2, 3), 6)
        self.assertEqual(earliest_start([(3, 6)], 0, 3), 0)            # ends exactly at 3
        self.assertEqual(earliest_start([(3, 6), (6, 8)], 2, 3), 8)    # two periods in a row
        self.assertEqual(earliest_start([(5, 5)], 3, 4), 3)            # an empty period is ignored


class MaintenanceTests(unittest.TestCase):
    def test_with_maintenance_does_not_change_the_original(self):
        original = {"M2": [(1, 2)]}
        updated = with_maintenance(original, "M2", 10, 5)
        self.assertEqual(original, {"M2": [(1, 2)]})
        self.assertEqual(updated, {"M2": [(1, 2), (10, 15)]})

    def test_planned_maintenance_costs_completion_time(self):
        # Mean completion goes from 6.5 to 10.5.
        self.assertAlmostEqual(maintenance_cost(JOBS, "FIFO", "M2", 3, 3), 4.0)

    def test_maintenance_after_the_work_costs_nothing(self):
        self.assertAlmostEqual(maintenance_cost(JOBS, "FIFO", "M2", 20, 5), 0.0)


if __name__ == "__main__":
    unittest.main()
    