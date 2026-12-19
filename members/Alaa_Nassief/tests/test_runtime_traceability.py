"""A6: every command decision must be traceable to the run and the state it was checked against."""
import tempfile
import time
import unittest
from pathlib import Path

from backend.database import RuntimeDatabase
from backend.runtime import RuntimeManager


class TraceabilityTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(tmp.cleanup)
        self.manager = RuntimeManager(db=RuntimeDatabase(Path(tmp.name) / "test.db"))
        self.addCleanup(self.manager.shutdown)
        self.freeze_clock()

    def freeze_clock(self):
        with self.manager._lock:
            self.manager.sim_state = "PAUSED"

    def send(self, action, **kwargs):
        return self.manager.execute_command(action=action, issued_at_epoch=time.time(), **kwargs)

    def test_rejected_command_row_names_the_run_and_the_state_version(self):
        version = self.manager.state_version
        result = self.send("pause", expected_state_version=version - 1)
        row = self.manager.db.get_commands(limit=1)[0]
        self.assertEqual(row["command_id"], result["decision"]["command_id"])
        self.assertEqual(row["accepted"], 0)
        self.assertEqual(row["run_id"], self.manager.run_id)
        self.assertEqual(row["state_version"], version)

    def test_accepted_command_row_names_the_run_and_the_state_version(self):
        self.addCleanup(self.freeze_clock)
        version = self.manager.state_version
        result = self.send("resume", expected_state_version=version)
        self.assertTrue(result["decision"]["accepted"])
        row = self.manager.db.get_commands(limit=1)[0]
        self.assertEqual(row["accepted"], 1)
        self.assertEqual(row["run_id"], self.manager.run_id)
        self.assertEqual(row["state_version"], version)  # the version it was checked against


if __name__ == "__main__":
    unittest.main()
    