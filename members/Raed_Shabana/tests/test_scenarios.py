import unittest
from factory.scenarios import Scenario, SCENARIOS


class ScenarioTests(unittest.TestCase):
    def test_reference_inputs(self):
        self.assertEqual(SCENARIOS["normal"].horizon_min, 480)
        self.assertEqual(SCENARIOS["high_demand"].arrival_interval_min, 4)
        self.assertEqual(SCENARIOS["machine_fault"].fault_end_min, 184)

    def test_invalid_inputs(self):
        for inputs in ({"m1_min": 0}, {"arrival_interval_min": -1},
                       {"fault_start_min": 20}, {"fault_start_min": 40, "fault_end_min": 20},
                       {"horizon_min": True}, {"seed": 1.5}):
            with self.subTest(inputs=inputs), self.assertRaises(ValueError):
                Scenario("test", **inputs)
