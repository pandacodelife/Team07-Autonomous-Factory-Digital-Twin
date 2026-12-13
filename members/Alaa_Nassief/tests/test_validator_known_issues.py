"""Problems found in src/backend/command_validator.py during review (2026-12-13).

Each test describes the behaviour we WANT. They are marked expectedFailure because
the validator does not do this yet. When the validator is fixed, these tests will
report "unexpected success" and the marker can be removed.
"""
import unittest
from backend.command_validator import CommandValidator


def ask(validator, command_id, **changes):
    args = dict(command_id=command_id, target="M1", action="pause",
                current_state_version=5, expected_state_version=5,
                mode="REFERENCE", sim_state="RUNNING",
                equipment_states={"M1": "RUNNING", "M2": "RUNNING"})
    args.update(changes)
    return validator.validate(**args)


class KnownIssueTests(unittest.TestCase):
    @unittest.expectedFailure
    def test_audit_chain_stays_valid_after_more_than_500_commands(self):
        # The validator keeps only the last 500 entries, then verify_chain()
        # wrongly reports tampering because it restarts from "GENESIS".
        validator = CommandValidator()
        for number in range(501):
            ask(validator, f"c{number}")
        self.assertTrue(validator.verify_chain()["valid"])

    @unittest.expectedFailure
    def test_non_numeric_state_version_is_rejected_not_crashed(self):
        # Today int("abc") raises ValueError instead of returning a rejected decision.
        decision = ask(CommandValidator(), "c1", expected_state_version="abc")
        self.assertFalse(decision.accepted)

    @unittest.expectedFailure
    def test_non_numeric_issue_time_is_rejected_not_crashed(self):
        decision = ask(CommandValidator(), "c1", issued_at_epoch="abc")
        self.assertFalse(decision.accepted)


if __name__ == "__main__":
    unittest.main()
    