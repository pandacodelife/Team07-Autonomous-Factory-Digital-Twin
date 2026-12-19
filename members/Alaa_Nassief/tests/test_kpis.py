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

FAULT_CASE = """\
0 job_arrived J1
0 queue_entered J1 M1
0 operation_started J1 M1
2 job_arrived J2
2 queue_entered J2 M1
4 operation_finished J1 M1
4 queue_entered J1 M2
4 operation_started J1 M2
4 operation_started J2 M1
8 fault_started - M2
8 operation_paused J1 M2
8 operation_finished J2 M1
8 queue_entered J2 M2
12 fault_ended - M2
12 operation_resumed J1 M2
14 operation_finished J1 M2
14 job_completed J1
14 operation_started J2 M2
20 operation_finished J2 M2
20 job_completed J2"""


def parse_events(text):
    events = []
    for number, line in enumerate(text.splitlines()):
        parts = line.split()
        job = None if parts[2] == "-" else parts[2]
        machine = parts[3] if len(parts) > 3 else None
        events.append({"time_min": int(parts[0]), "sequence": number,
                       "event_type": parts[1], "job_id": job, "resource_id": machine})
    return events


class QueueAndFaultCaseTests(unittest.TestCase):
    """Second hand-calculated case: J2 waits at both machines and M2 breaks from 8 to 12.
    J2 finishes exactly at minute 20 (the end of the shift), so it counts as completed."""

    def setUp(self):
        self.k = compute_kpis(parse_events(FAULT_CASE), 20)

    def test_job_counts_and_throughput(self):
        self.assertEqual((self.k["orders"], self.k["completed"], self.k["unfinished"]), (2, 2, 0))
        self.assertAlmostEqual(self.k["throughput_per_hour"], 6.0)

    def test_cycle_time(self):
        self.assertAlmostEqual(self.k["mean_cycle_min"], 16.0)  # (14 + 18) / 2

    def test_waiting_time_counts_both_machines(self):
        self.assertAlmostEqual(self.k["mean_wait_min"], 4.0)  # J2 waits 2 + 6 = 8, (0 + 8) / 2

    def test_wip(self):
        self.assertAlmostEqual(self.k["mean_wip"], 1.6)  # (14 + 18) / 20

    def test_busy_minutes_skip_the_paused_time(self):
        self.assertEqual(self.k["busy_min"], {"M1": 8, "M2": 12})  # M2: 4 + 2 + 6

    def test_utilization(self):
        self.assertAlmostEqual(self.k["utilization_percent"]["M1"], 40.0)
        self.assertAlmostEqual(self.k["utilization_percent"]["M2"], 60.0)

    def test_downtime_and_utilization_of_available_time(self):
        self.assertEqual(self.k["downtime_min"], {"M2": 4})
        self.assertAlmostEqual(self.k["utilization_of_available_percent"]["M2"], 75.0)  # 12 / (20 - 4)

class EdgeCaseTests(unittest.TestCase):
    """Situations with little or odd data. The calculator must give clear answers, not crash."""

    def test_no_events(self):
        k = compute_kpis([], 480)
        self.assertEqual((k["orders"], k["completed"], k["unfinished"]), (0, 0, 0))
        self.assertEqual(k["throughput_per_hour"], 0.0)
        self.assertIsNone(k["mean_cycle_min"])  # nothing finished, so no average exists
        self.assertIsNone(k["mean_wait_min"])
        self.assertEqual(k["mean_wip"], 0.0)
        self.assertEqual(k["busy_min"], {})
        self.assertEqual(k["downtime_min"], {})

    def test_job_still_running_at_the_end_counts_until_the_end(self):
        events = parse_events("""\
0 job_arrived J1
0 queue_entered J1 M1
0 operation_started J1 M1""")
        k = compute_kpis(events, 10)
        self.assertEqual((k["completed"], k["unfinished"]), (0, 1))
        self.assertAlmostEqual(k["mean_wip"], 1.0)  # 10 job-minutes / 10
        self.assertEqual(k["busy_min"], {"M1": 10})
        self.assertAlmostEqual(k["utilization_percent"]["M1"], 100.0)

    def test_machine_broken_all_shift_has_no_available_time(self):
        events = parse_events("""\
0 job_arrived J1
0 queue_entered J1 M2
0 operation_started J1 M2
0 fault_started - M2
0 operation_paused J1 M2""")
        k = compute_kpis(events, 10)
        self.assertEqual(k["downtime_min"], {"M2": 10})
        self.assertAlmostEqual(k["utilization_percent"]["M2"], 0.0)
        self.assertIsNone(k["utilization_of_available_percent"]["M2"])  # 10 - 10 = 0, can't divide
    
    def test_shift_length_of_zero_or_less_is_rejected(self):
        for bad_length in (0, -5):
            with self.assertRaises(ValueError):
                compute_kpis([], bad_length)    

class SummaryTests(unittest.TestCase):
    """Job and worker summaries, checked against the hand-calculated queue-and-fault case."""

    def test_job_summary_of_the_queue_and_fault_case(self):
        jobs = compute_kpis(parse_events(FAULT_CASE), 20)["job_summary"]
        self.assertEqual(jobs["J1"], {"arrival_min": 0, "finish_min": 14, "cycle_min": 14,
                                      "wait_min": 0, "status": "completed"})
        self.assertEqual(jobs["J2"], {"arrival_min": 2, "finish_min": 20, "cycle_min": 18,
                                      "wait_min": 8, "status": "completed"})

    def test_unfinished_job_has_no_finish_or_cycle_time(self):
        events = parse_events("""\
0 job_arrived J1
0 queue_entered J1 M1
0 operation_started J1 M1""")
        job = compute_kpis(events, 10)["job_summary"]["J1"]
        self.assertEqual(job, {"arrival_min": 0, "finish_min": None, "cycle_min": None,
                               "wait_min": 0, "status": "unfinished"})

    def test_worker_summary_of_the_queue_and_fault_case(self):
        workers = compute_kpis(parse_events(FAULT_CASE), 20)["worker_summary"]
        self.assertEqual(workers["M1"]["busy_min"], 8)
        self.assertAlmostEqual(workers["M2"]["utilization_percent"], 60.0)
        self.assertFalse(workers["M2"]["review_required"])

    def test_worker_review_flag_is_strictly_above_85_percent(self):
        def worker(finish_min):
            events = parse_events(f"""\
0 job_arrived J1
0 queue_entered J1 M1
0 operation_started J1 M1
{finish_min} operation_finished J1 M1""")
            return compute_kpis(events, 20)["worker_summary"]["M1"]

        self.assertFalse(worker(17)["review_required"])  # exactly 85.0%: not flagged
        self.assertTrue(worker(18)["review_required"])   # 90%: flagged


class BadDataTests(unittest.TestCase):
    """Impossible event orders give a clear ValueError; events after the shift are ignored."""

    def test_start_without_queue_entry_is_a_clear_error(self):
        events = parse_events("""\
0 job_arrived J1
0 operation_started J1 M1""")
        with self.assertRaises(ValueError):
            compute_kpis(events, 10)

    def test_finish_without_start_is_a_clear_error(self):
        events = parse_events("""\
0 job_arrived J1
5 operation_finished J1 M1""")
        with self.assertRaises(ValueError):
            compute_kpis(events, 10)

    def test_fault_end_without_fault_start_is_a_clear_error(self):
        events = parse_events("5 fault_ended - M2")
        with self.assertRaises(ValueError):
            compute_kpis(events, 10)

    def test_events_after_the_end_of_the_shift_are_ignored(self):
        events = parse_events("""\
0 job_arrived J1
0 queue_entered J1 M1
0 operation_started J1 M1
8 operation_finished J1 M1
8 job_completed J1""")
        k = compute_kpis(events, 5)  # the shift ends at minute 5, the job would finish at 8
        self.assertEqual((k["completed"], k["unfinished"]), (0, 1))
        self.assertEqual(k["busy_min"], {"M1": 5})
        self.assertAlmostEqual(k["utilization_percent"]["M1"], 100.0)
        self.assertAlmostEqual(k["mean_wip"], 1.0)

class RepeatabilityTests(unittest.TestCase):
    def test_same_input_gives_the_same_result_and_input_is_not_changed(self):
        events = parse_events(FAULT_CASE)
        copy_before = [dict(e) for e in events]
        first_result = compute_kpis(events, 20)
        second_result = compute_kpis(events, 20)
        self.assertEqual(first_result, second_result)
        self.assertEqual(events, copy_before)

class DashboardNumbersMatchTests(unittest.TestCase):
    """A6: my calculator, fed with Raed's simulation events, must give the same numbers
    as the reference engine that the dashboard shows, for all three scenarios."""

    def test_all_three_scenarios(self):
        from importlib import import_module

        scenarios = import_module("factory.scenarios")
        simulation = import_module("factory.simulation")
        reference_engine = import_module("backend.reference_engine")

        for name in ("normal", "high_demand", "machine_fault"):
            with self.subTest(scenario=name):
                mine = compute_kpis(simulation.run_simulation(scenarios.SCENARIOS[name])["events"], 480)
                shown = reference_engine.run_reference_scenario(name)["kpis"]
                self.assertEqual(mine["orders"], shown["orders"])
                self.assertEqual(mine["completed"], shown["completed"])
                self.assertEqual(mine["unfinished"], shown["unfinished"])
                self.assertAlmostEqual(mine["throughput_per_hour"], shown["throughput_per_hour"], delta=0.001)
                self.assertAlmostEqual(mine["mean_wait_min"], shown["mean_waiting_min"], delta=0.01)
                self.assertAlmostEqual(mine["mean_wip"], shown["mean_wip"], delta=0.01)
                self.assertAlmostEqual(mine["utilization_percent"]["M1"], shown["m1_utilization_pct"], delta=0.01)
                self.assertAlmostEqual(mine["utilization_percent"]["M2"], shown["m2_utilization_pct"], delta=0.01)
                self.assertAlmostEqual(mine["downtime_min"].get("M2", 0), shown["m2_downtime_min"], delta=0.01)


class FaultOnlyMachineTests(unittest.TestCase):
    def test_machine_with_only_a_fault_is_still_reported(self):
        k = compute_kpis(parse_events("""\
0 fault_started - M2
3 fault_ended - M2"""), 10)
        self.assertEqual(k["busy_min"], {"M2": 0})
        self.assertEqual(k["downtime_min"], {"M2": 3})
        self.assertAlmostEqual(k["utilization_percent"]["M2"], 0.0)
        self.assertAlmostEqual(k["utilization_of_available_percent"]["M2"], 0.0)


if __name__ == "__main__":
    unittest.main()
