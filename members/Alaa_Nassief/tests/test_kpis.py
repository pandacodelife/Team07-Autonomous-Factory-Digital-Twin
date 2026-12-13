import unittest
from kpis import compute_kpis

CASE = """\
0 job_arrived J0001
0 queue_entered J0001 M1
0 operation_started J0001 M1
4 operation_finished J0001 M1
4 queue_entered J0001 M2
4 operation_started J0001 M2
6 job_arrived J0002
6 queue_entered J0002 M1
6 operation_started J0002 M1
10 operation_finished J0001 M2
10 operation_finished J0002 M1
10 job_completed J0001
10 queue_entered J0002 M2
10 operation_started J0002 M2
12 job_arrived J0003
12 queue_entered J0003 M1
12 operation_started J0003 M1
16 operation_finished J0002 M2
16 operation_finished J0003 M1
16 job_completed J0002
16 queue_entered J0003 M2
16 operation_started J0003 M2
18 job_arrived J0004
18 queue_entered J0004 M1
18 operation_started J0004 M1"""


def case_events():
    events = []
    for number, line in enumerate(CASE.splitlines()):
        parts = line.split()
        minute, kind, job = int(parts[0]), parts[1], parts[2]
        machine = parts[3] if len(parts) > 3 else None
        events.append({"time_min": minute, "sequence": number, "event_type": kind,
                       "job_id": job, "resource_id": machine})
    return events


class HandCalculatedCaseTests(unittest.TestCase):
    """The expected numbers below are the ones calculated by hand in notes_A1.md."""

    def setUp(self):
        self.k = compute_kpis(case_events(), 20)

    def test_job_counts(self):
        self.assertEqual((self.k["orders"], self.k["completed"], self.k["unfinished"]), (4, 2, 2))

    def test_throughput(self):
        self.assertAlmostEqual(self.k["throughput_per_hour"], 6.0)

    def test_cycle_and_waiting_time(self):
        self.assertAlmostEqual(self.k["mean_cycle_min"], 10.0)
        self.assertAlmostEqual(self.k["mean_wait_min"], 0.0)

    def test_wip(self):
        self.assertAlmostEqual(self.k["mean_wip"], 1.5)

    def test_utilization(self):
        self.assertEqual(self.k["busy_min"], {"M1": 14, "M2": 16})
        self.assertAlmostEqual(self.k["utilization_percent"]["M1"], 70.0)
        self.assertAlmostEqual(self.k["utilization_percent"]["M2"], 80.0)

    def test_utilization_of_available_time_without_faults(self):
        # No downtime, so both utilization definitions give the same answer.
        self.assertAlmostEqual(self.k["utilization_of_available_percent"]["M1"], 70.0)
        self.assertAlmostEqual(self.k["utilization_of_available_percent"]["M2"], 80.0)

    def test_no_downtime(self):
        self.assertEqual(self.k["downtime_min"], {})


class CrossCheckWithRaedSimulationTests(unittest.TestCase):
    """Raed's simulator computes its own summary; mine must agree on the machine-fault run."""

    def test_machine_fault_run(self):
        from factory.scenarios import SCENARIOS
        from factory.simulation import run_simulation
        run = run_simulation(SCENARIOS["machine_fault"])
        mine = compute_kpis(run["events"], 480)
        theirs = run["summary"]
        self.assertEqual(mine["completed"], theirs["completed"])
        self.assertAlmostEqual(mine["throughput_per_hour"], theirs["throughput_per_hour"])
        self.assertAlmostEqual(mine["mean_wait_min"], theirs["mean_wait_min"])
        self.assertAlmostEqual(mine["mean_wip"], theirs["mean_wip"])
        self.assertEqual(mine["downtime_min"], {"M2": 60})
        # M2 was busy 416 min and broken 60 min: 416/480 = 86.7%, 416/(480-60) = 99.0%.
        self.assertAlmostEqual(mine["utilization_percent"]["M2"], 416 / 480 * 100)
        self.assertAlmostEqual(mine["utilization_of_available_percent"]["M2"], 416 / 420 * 100)
        self.assertAlmostEqual(mine["utilization_of_available_percent"]["M1"], 320 / 480 * 100)


if __name__ == "__main__":
    unittest.main()
    