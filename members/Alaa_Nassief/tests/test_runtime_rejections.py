"""A5: rejected commands must leave the shared runtime state unchanged.

The clock is paused first so nothing changes on its own during a test.
Each test uses its own temporary database, so no files are left in the repo.
"""
import tempfile
import time
import unittest
from pathlib import Path

from backend.database import RuntimeDatabase
from backend.runtime import RuntimeManager


class RejectedCommandTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(tmp.cleanup)
        self.manager = RuntimeManager(db=RuntimeDatabase(Path(tmp.name) / "test.db"))
        self.addCleanup(self.manager.shutdown)
        self.freeze_clock()

    def freeze_clock(self):
        with self.manager._lock:
            self.manager.sim_state = "PAUSED"

    def snapshot(self):
        m = self.manager
        with m._lock:
            return {
                "state_version": m.state_version, "sim_state": m.sim_state, "sim_min": m.sim_min,
                "mode": m.mode, "scenario_id": m.scenario_id, "seed": m.seed, "speed": m.speed,
                "run_id": m.run_id, "manual_fault": m._manual_m2_fault,
            }

    def send(self, action, **kwargs):
        kwargs.setdefault("expected_state_version", self.manager.state_version)
        return self.manager.execute_command(action=action, issued_at_epoch=time.time(), **kwargs)

    def test_stale_commands_are_rejected_and_change_nothing(self):
        stale = self.manager.state_version - 1
        cases = [
            ("set_scenario", {"scenario_id": "high_demand"}),
            ("reset", {}),
            ("inject_fault", {}),
            ("resume", {}),
        ]
        for action, params in cases:
            with self.subTest(action=action):
                before = self.snapshot()
                result = self.send(action, expected_state_version=stale, params=params)
                self.assertFalse(result["decision"]["accepted"])
                self.assertFalse(result["executed"])
                self.assertEqual(self.snapshot(), before)

    def test_physical_action_is_rejected_and_changes_nothing(self):
        before = self.snapshot()
        result = self.send("modbus_write")
        self.assertFalse(result["decision"]["accepted"])
        self.assertFalse(result["executed"])
        self.assertEqual(self.snapshot(), before)

    def test_rejected_command_is_recorded_in_the_audit_table(self):
        result = self.send("pause", expected_state_version=self.manager.state_version - 1)
        latest = self.manager.db.get_commands(limit=1)[0]
        self.assertEqual(latest["command_id"], result["decision"]["command_id"])
        self.assertEqual(latest["accepted"], 0)

    def test_valid_command_does_change_the_state(self):
        # Control test: proves the before/after comparison can notice a real change.
        before = self.snapshot()
        result = self.send("resume")
        self.assertTrue(result["decision"]["accepted"])
        self.assertEqual(self.manager.state_version, before["state_version"] + 1)
        self.assertEqual(self.manager.sim_state, "RUNNING")
        self.freeze_clock()

    # Known problem: the clock loop ignores the manual M2 fault, so sim time keeps moving.
    @unittest.expectedFailure
    def test_clock_stops_while_manual_fault_is_active(self):
        self.addCleanup(self.freeze_clock)
        self.send("resume")
        result = self.send("inject_fault")
        self.assertTrue(result["decision"]["accepted"])
        before = self.manager.sim_min
        time.sleep(0.5)
        self.assertEqual(self.manager.sim_min, before)

    # Known problem: a non-numeric "minutes" crashes runtime.py (ValueError) instead of a rejection.
    @unittest.expectedFailure
    def test_non_numeric_step_minutes_is_rejected_not_crashed(self):
        before = self.snapshot()
        try:
            result = self.send("step", params={"minutes": "abc"})
        except Exception as error:
            self.fail(f"runtime crashed with {type(error).__name__}: {error}")
        self.assertFalse(result["executed"])
        self.assertEqual(self.snapshot(), before)

    # This one passes: the validator already rejects bad speed values ("fast", 0, -3).
    def test_bad_speed_is_rejected_not_crashed(self):
        for speed in ("fast", 0, -3):
            with self.subTest(speed=speed):
                before = self.snapshot()
                try:
                    result = self.send("set_speed", params={"speed": speed})
                except Exception as error:
                    self.fail(f"runtime crashed with {type(error).__name__}: {error}")
                self.assertFalse(result["executed"])
                self.assertEqual(self.snapshot(), before)


if __name__ == "__main__":
    unittest.main()