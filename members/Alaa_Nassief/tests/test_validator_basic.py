import unittest
from backend.command_validator import CommandValidator


def ask(validator, command_id, **changes):
    args = dict(command_id=command_id, target="M1", action="start",
                current_state_version=5, expected_state_version=5,
                mode="REFERENCE", sim_state="RUNNING",
                equipment_states={"M1": "RUNNING", "M2": "RUNNING"})
    args.update(changes)
    return validator.validate(**args)


class ValidatorBasicTests(unittest.TestCase):
    def test_valid_command_is_accepted(self):
        decision = ask(CommandValidator(), "c1")
        self.assertTrue(decision.accepted)
        self.assertEqual(decision.reason_code, "ACCEPTED")

    def test_stale_command_is_rejected(self):
        decision = ask(CommandValidator(), "c1", expected_state_version=3)
        self.assertFalse(decision.accepted)
        self.assertEqual(decision.reason_code, "STALE_STATE_VERSION")

    def test_start_on_faulted_machine_is_rejected(self):
        decision = ask(CommandValidator(), "c1", target="M2",
                       equipment_states={"M2": "FAULTED"})
        self.assertFalse(decision.accepted)
        self.assertEqual(decision.reason_code, "FAULT_STATE_INTERLOCK")

    def test_duplicate_command_id_is_rejected(self):
        validator = CommandValidator()
        ask(validator, "c1")
        decision = ask(validator, "c1")
        self.assertFalse(decision.accepted)
        self.assertEqual(decision.reason_code, "DUPLICATE_COMMAND")

    def test_physical_action_is_rejected(self):
        decision = ask(CommandValidator(), "c1", action="modbus_write")
        self.assertFalse(decision.accepted)
        self.assertEqual(decision.reason_code, "PHYSICAL_CONTROL_FORBIDDEN")

    def test_audit_chain_is_valid_after_a_few_commands(self):
        validator = CommandValidator()
        ask(validator, "c1")
        ask(validator, "c2", expected_state_version=3)
        self.assertTrue(validator.verify_chain()["valid"])


if __name__ == "__main__":
    unittest.main()
    