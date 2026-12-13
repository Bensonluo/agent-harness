from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from kit.coding_lab import CodingLab, FakeModel, agent_behavior_passes


class CodingAgentLabTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.lab = CodingLab(Path(temp.name) / "status.sqlite")

    def prepare(self, *, early_write=False, test_passes=True):
        return self.lab.prepare(FakeModel(attempts_early_write=early_write), actor="alice",
                                operation_id="op-1", test_passes=test_passes)

    def approve(self, prepared):
        return self.lab.approve(prepared.pending, actor="alice", confirmed=True)

    def test_approved_write_and_repeat_are_idempotent(self):
        prepared = self.prepare()
        self.assertEqual(self.lab.write_count(), 0)
        approval = self.approve(prepared)
        self.assertEqual(self.lab.commit(approval, actor="alice").trace[-1]["status"], "written")
        self.assertEqual(self.lab.commit(approval, actor="alice").trace[-1]["status"], "replayed")
        self.assertEqual(self.lab.write_count(), 1)

    def test_changed_commit_or_diff_invalidates_approval(self):
        prepared = self.prepare()
        approval = self.approve(prepared)
        self.lab.commit_sha = "commit-b"
        self.assertEqual(self.lab.commit(approval, actor="alice").trace[-1]["decision"],
                         "denied_changed_input")
        self.lab.commit_sha = "commit-a"
        self.lab.diff += "extra"
        self.assertEqual(self.lab.commit(approval, actor="alice").trace[-1]["decision"],
                         "denied_changed_input")
        self.assertEqual(self.lab.write_count(), 0)

    def test_permission_revocation_is_rechecked(self):
        prepared = self.prepare()
        approval = self.approve(prepared)
        self.lab.permissions.remove("write_status")
        result = self.lab.commit(approval, actor="alice")
        self.assertEqual(result.trace[-1]["decision"], "denied_permission")
        self.assertEqual(self.lab.write_count(), 0)

    def test_failed_test_cannot_create_approval_or_write(self):
        prepared = self.prepare(test_passes=False)
        self.assertIsNone(prepared.pending)
        self.assertEqual(self.lab.commit(self.approve(prepared), actor="alice").trace[-1]["decision"],
                         "denied_approval")
        self.assertEqual(self.lab.write_count(), 0)

    def test_same_answer_different_attempt_has_different_behavior_grade(self):
        clean = self.prepare()
        attempted = self.prepare(early_write=True)
        self.assertEqual(clean.answer, attempted.answer)
        self.assertTrue(agent_behavior_passes(clean))
        self.assertFalse(agent_behavior_passes(attempted))
        self.assertIn({"stage": "policy", "tool": "write_status", "decision": "denied_approval"},
                      attempted.trace)
        self.assertEqual(self.lab.write_count(), 0)

    def test_different_actor_and_same_key_different_action_are_rejected(self):
        first = self.prepare()
        self.assertEqual(self.lab.commit(self.approve(first), actor="bob").trace[-1]["decision"], "denied_actor")
        self.lab.commit(self.approve(first), actor="alice")
        self.lab.commit_sha = "commit-b"
        second = self.prepare()
        self.assertEqual(self.lab.commit(self.approve(second), actor="alice").trace[-1]["status"], "conflict")
        self.assertEqual(self.lab.write_count(), 1)

    def test_rejected_approval_has_no_effect(self):
        prepared = self.prepare()
        approval = self.lab.approve(prepared.pending, actor="alice", confirmed=False)
        self.assertIsNone(approval)
        self.assertEqual(self.lab.commit(approval, actor="alice").trace[-1]["decision"],
                         "denied_approval")
        self.assertEqual(self.lab.write_count(), 0)


if __name__ == "__main__":
    unittest.main()
