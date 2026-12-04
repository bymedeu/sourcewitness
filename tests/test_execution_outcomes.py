import tempfile
import unittest
from pathlib import Path

from sourcewitness.execution import EnforcementUnavailable, classify_exit, memory_events


class ExecutionOutcomeTests(unittest.TestCase):
    def test_descendant_oom_does_not_become_successful_parent_exit(self):
        self.assertEqual(
            classify_exit(0, False, {"oom_kill": 1}), ("failed", "cgroup-oom-kill")
        )

    def test_non_killing_memory_pressure_is_not_assumed_to_be_an_oom_death(self):
        self.assertEqual(
            classify_exit(0, False, {"max": 8, "oom": 1, "oom_kill": 0}),
            ("completed", "exited"),
        )

    def test_timeout_remains_distinct_and_event_evidence_is_separate(self):
        self.assertEqual(
            classify_exit(-9, True, {"oom_kill": 1}), ("timeout", "timeout")
        )
        self.assertEqual(classify_exit(-9, False, {}), ("failed", "signal"))
        self.assertEqual(classify_exit(2, False, {}), ("failed", "nonzero-exit"))

    def test_missing_or_malformed_accounting_is_not_fabricated(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            with self.assertRaises(EnforcementUnavailable):
                memory_events(root)
            for content in [
                "oom 0\n",
                "oom not-a-count\noom_kill 0\n",
                "oom -1\noom_kill 0\n",
            ]:
                (root / "memory.events").write_text(content)
                with (
                    self.subTest(content=content),
                    self.assertRaises(EnforcementUnavailable),
                ):
                    memory_events(root)
            (root / "memory.events").write_text("oom 0\noom_kill 2\nfuture_counter 3\n")
            self.assertEqual(memory_events(root)["oom_kill"], 2)
