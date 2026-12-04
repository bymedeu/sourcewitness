import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from sourcewitness.cmake_audit import CMakeAudit
from sourcewitness.config import Config


class DummyBoundary:
    def establish(self):
        return {"backend": "unit-test-double", "hard_limit_verified": False}


class CMakeAuditTests(unittest.TestCase):
    def test_requires_execution_opt_in(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            target = root / "target"
            target.mkdir()
            with self.assertRaisesRegex(ValueError, "execution requires"):
                CMakeAudit(target, root / "out", Config(), DummyBoundary(), [])

    def test_does_not_overwrite_existing_output(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            with self.assertRaisesRegex(ValueError, "must be new"):
                CMakeAudit(
                    root, root, Config(execution="tool-assisted"), DummyBoundary(), []
                )

    def test_snapshot_failure_leaves_partial_checkpoint(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            target = root / "target"
            target.mkdir()
            (target / "CMakeLists.txt").write_text("project(large)")
            audit = CMakeAudit(
                target,
                root / "out",
                Config(execution="tool-assisted", disk_bytes=1),
                DummyBoundary(),
                [],
            )
            result = audit.run()
            self.assertEqual(result["pipeline"]["status"], "blocked")
            state = json.loads((root / "out/audit.json").read_text())
            self.assertEqual(state["status"], "partial")
            self.assertIn("budget", state["limitations"][-1])
            self.assertTrue((root / "out/audit.md").is_file())

    def test_no_root_cmake_is_explicit(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            with self.assertRaisesRegex(ValueError, "CMakeLists"):
                CMakeAudit(
                    root,
                    root.parent / "unused-audit",
                    Config(execution="tool-assisted"),
                    DummyBoundary(),
                    [],
                )

    def test_failed_configuration_is_checkpointed_without_test_claims(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            target = root / "target"
            target.mkdir()
            (target / "CMakeLists.txt").write_text("invalid cmake content")
            audit = CMakeAudit(
                target,
                root / "out",
                Config(execution="tool-assisted"),
                DummyBoundary(),
                [],
            )

            def simulated_command(argv, boundary, **kwargs):
                failed = "-S" in argv
                return {
                    "argv": argv,
                    "returncode": 1 if failed else 0,
                    "status": "failed" if failed else "completed",
                    "output": "configuration failed" if failed else "test tool version",
                    "output_truncated": False,
                    "enforcement": boundary.establish(),
                }

            with (
                patch(
                    "sourcewitness.cmake_audit.shutil.which", return_value="test-tool"
                ),
                patch(
                    "sourcewitness.cmake_audit.run_trusted",
                    side_effect=simulated_command,
                ),
            ):
                result = audit.run()
            self.assertEqual(result["pipeline"]["status"], "baseline-configure-failed")
            self.assertNotIn("test_suites", result)
            self.assertTrue(result["target_unchanged"])
            self.assertEqual(
                json.loads((root / "out/audit.json").read_text())["pipeline"]["status"],
                "baseline-configure-failed",
            )
